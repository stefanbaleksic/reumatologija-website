#!/usr/bin/env python3
"""Надзор објављеног сајта (покреће .github/workflows/nadzor.yml, може и ручно).

  python3 alati/nadzor.py --dostupnost     да ли сајт ради: главне адресе враћају 200, време одговора,
                                           HTTPS сертификат (упозорење ако истиче за мање од 21 дан)
  python3 alati/nadzor.py --linkovi        + сви линкови са свих страница из sitemap.xml (унутрашњи, PDF-ови,
                                           спољни сајтови), једном по адреси
  python3 alati/nadzor.py --poseta         + посећеност за последњих 7 дана из Cloudflare Web Analytics
                                           (тајна CF_ANALITIKA_API_TOKEN, променљиве CLOUDFLARE_ACCOUNT_ID и CF_ANALITIKA_SITE_TAG)
  --izvestaj FAJL                          Markdown извештај у фајл (за issue на GitHub-у)

Адреса сајта: променљива SAJT_ADRESA (подразумевано https://reumatologija.stefanbaleksic.com).
Само стандардна Python библиотека. Излазни код 1 ако сајт не ради или има неисправних линкова.
"""
import argparse
import concurrent.futures as cf
import datetime
import html.parser
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ADRESA = os.environ.get("SAJT_ADRESA", "https://reumatologija.stefanbaleksic.com").rstrip("/")
UA = "Mozilla/5.0 (compatible; reumatologija-nadzor/1.0; +https://github.com/stefanbaleksic/reumatologija-website)"
# главне адресе: свака мора да врати 200 и (за HTML) назив Института
GLAVNE = ["/", "/prijem-i-zakazivanje", "/kontakt", "/lekari", "/vesti", "/pretraga", "/lat/", "/en",
          "/sitemap.xml", "/pretraga.json", "/vesti.xml", "/llms.txt"]
POTPIS = "Институт за реуматологију"
SPORO_S = 3.0             # одговор спорији од овога је упозорење
SERTIFIKAT_DANA = 21
# сајтови који аутоматске провере редовно одбијају (403/429) иако линк ради: само „проверити ручно”
NEISPRAVNO = {404, 410}
# линкови за претплату на календар (Google, Outlook) траже пријаву, па се не проверавају
PRESKOCI = ("https://calendar.google.com/calendar/r?", "https://outlook.live.com/", "https://outlook.office.com/")


def zahtev(url, metod="GET", timeout=20, citaj=True):
    """(status, telo|None, sekunde, konacna_adresa, greska|None)"""
    poc = time.monotonic()
    req = urllib.request.Request(url, method=metod, headers={"User-Agent": UA, "Accept": "*/*",
                                                              "Accept-Language": "sr,en;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            telo = r.read() if citaj else None
            return r.status, telo, time.monotonic() - poc, r.geturl(), None
    except urllib.error.HTTPError as e:
        return e.code, None, time.monotonic() - poc, url, None
    except Exception as e:   # DNS, TLS, timeout, прекинута веза
        return 0, None, time.monotonic() - poc, url, f"{type(e).__name__}: {e}"[:160]


def sertifikat_dana(host):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=15) as s, ctx.wrap_socket(s, server_hostname=host) as t:
        kraj = ssl.cert_time_to_seconds(t.getpeercert()["notAfter"])
    return int((kraj - time.time()) // 86400)


# ------------------------------------------------------------------ доступност
def dostupnost():
    greske, upozorenja, redovi = [], [], []
    for put in GLAVNE:
        url = ADRESA + put
        status, telo, sek, _, gr = zahtev(url)
        if status != 200 and status != 0:   # један поновни покушај (пролазни проблем мреже)
            time.sleep(5)
            status, telo, sek, _, gr = zahtev(url)
        stanje = "у реду"
        if status != 200:
            stanje = f"ГРЕШКА {status or gr}"
            greske.append(f"`{put}`: {status or gr}")
        elif put.endswith("/") or "." not in put.rsplit("/", 1)[-1]:
            if POTPIS not in (telo or b"").decode("utf-8", "replace"):
                stanje = "ГРЕШКА: страница нема назив Института"
                greske.append(f"`{put}`: одговор не изгледа као сајт Института")
        if status == 200 and sek > SPORO_S:
            upozorenja.append(f"`{put}`: споро ({sek:.1f} s)")
        redovi.append((put, status or "-", f"{sek:.2f} s", stanje))
    host = urllib.parse.urlparse(ADRESA).hostname
    if not ADRESA.startswith("https://"):   # локална проба (wrangler dev)
        return {"greske": greske, "upozorenja": upozorenja, "redovi": redovi, "sertifikat": "HTTPS се не проверава"}
    try:
        dana = sertifikat_dana(host)
        sert = f"HTTPS сертификат важи још {dana} дана"
        if dana < SERTIFIKAT_DANA:
            upozorenja.append(sert + " (Cloudflare га обично обнови сам; проверити ако се не промени)")
    except Exception as e:
        sert = f"HTTPS сертификат није могао да се провери: {e}"
        greske.append(sert)
    return {"greske": greske, "upozorenja": upozorenja, "redovi": redovi, "sertifikat": sert}


# ------------------------------------------------------------------ линкови
class Linkovi(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.adrese = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.adrese.append(a["href"])
        elif tag in ("img", "source", "script") and a.get("src"):
            self.adrese.append(a["src"])
        elif tag == "link" and a.get("href") and a.get("rel") in ("stylesheet", "icon", "manifest", "preload"):
            self.adrese.append(a["href"])


def stranice_iz_sitemap():
    status, telo, *_ = zahtev(ADRESA + "/sitemap.xml")
    if status != 200:
        raise SystemExit(f"sitemap.xml није доступан ({status})")
    adrese = re.findall(r"<loc>([^<]+)</loc>", telo.decode("utf-8"))
    # латиничне странице имају исте линкове као ћириличне: проверава се само почетна на латиници
    return [a for a in adrese if "/lat/" not in a] + [ADRESA + "/lat/"]


def proveri_adresu(url):
    spoljna = urllib.parse.urlparse(url).hostname != urllib.parse.urlparse(ADRESA).hostname
    status, _, _, _, gr = zahtev(url, "HEAD", timeout=20, citaj=False)
    if status in (0, 403, 405, 429, 500, 501, 502, 503) or status in NEISPRAVNO and spoljna:
        time.sleep(1)   # многи сервери не подржавају HEAD или одбијају први захтев
        status, _, _, _, gr = zahtev(url, "GET", timeout=25, citaj=False)
    return url, status, gr, spoljna


def linkovi(niti=12):
    strane = stranice_iz_sitemap()
    gde = {}   # adresa -> странице на којима се налази

    def ucitaj(s):
        status, telo, *_ = zahtev(s)
        return s, status, telo

    nedostupne = []
    with cf.ThreadPoolExecutor(niti) as ex:
        for s, status, telo in ex.map(ucitaj, strane):
            if status != 200:
                nedostupne.append((s, status))
                continue
            p = Linkovi()
            p.feed(telo.decode("utf-8", "replace"))
            for h in p.adrese:
                h = h.strip()
                if h.startswith(("mailto:", "tel:", "javascript:", "data:", "#")) or not h:
                    continue
                u = urllib.parse.urljoin(s, h).split("#")[0]
                if not u.startswith(("http://", "https://")) or u.startswith(PRESKOCI):
                    continue
                gde.setdefault(u, set()).add(urllib.parse.urlparse(s).path or "/")

    neispravni, rucno = [], []
    with cf.ThreadPoolExecutor(niti) as ex:
        for url, status, gr, spoljna in ex.map(proveri_adresu, sorted(gde)):
            if 200 <= status < 400:
                continue
            red = (url, status or gr, sorted(gde[url])[:5], len(gde[url]))
            # унутрашњи линк који не ради је увек грешка; спољни 404/410 и непостојећи домен такође
            if not spoljna or status in NEISPRAVNO or (gr and ("Name or service" in gr or "getaddrinfo" in gr
                                                              or "CERTIFICATE" in gr)):
                neispravni.append(red)
            else:
                rucno.append(red)
    return {"strana": len(strane), "adresa": len(gde), "nedostupne": nedostupne,
            "neispravni": neispravni, "rucno": rucno}


# ------------------------------------------------------------------ посета (Cloudflare Web Analytics, GraphQL)
def poseta(dana=7):
    token = os.environ.get("CF_ANALITIKA_API_TOKEN", "").strip()
    nalog = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    sajt = os.environ.get("CF_ANALITIKA_SITE_TAG", "").strip()
    if not (token and nalog and sajt):
        return None
    do = datetime.date.today()
    od = do - datetime.timedelta(days=dana)
    f = "filter:{siteTag:$s, date_geq:$od, date_leq:$do}"
    q = ("query($a:String!,$s:String!,$od:Date!,$do:Date!){viewer{accounts(filter:{accountTag:$a}){"
         f"ukupno: rumPageloadEventsAdaptiveGroups(limit:1, {f}){{count sum{{visits}}}} "
         f"strane: rumPageloadEventsAdaptiveGroups(limit:15, orderBy:[sum_visits_DESC], {f}){{count sum{{visits}} dimensions{{requestPath}}}} "
         f"izvori: rumPageloadEventsAdaptiveGroups(limit:8, orderBy:[sum_visits_DESC], {f}){{sum{{visits}} dimensions{{refererHost}}}} "
         f"uredjaji: rumPageloadEventsAdaptiveGroups(limit:5, orderBy:[sum_visits_DESC], {f}){{sum{{visits}} dimensions{{deviceType}}}} "
         f"zemlje: rumPageloadEventsAdaptiveGroups(limit:5, orderBy:[sum_visits_DESC], {f}){{sum{{visits}} dimensions{{countryName}}}} "
         "}}}")
    tela = json.dumps({"query": q, "variables": {"a": nalog, "s": sajt, "od": od.isoformat(), "do": do.isoformat()}}).encode()
    req = urllib.request.Request("https://api.cloudflare.com/client/v4/graphql", data=tela, method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            odg = json.load(r)
    except Exception as e:
        return {"greska": str(e)[:200]}
    if odg.get("errors"):
        return {"greska": "; ".join(x.get("message", "") for x in odg["errors"])[:300]}
    n = odg["data"]["viewer"]["accounts"][0]
    ZEMLJE = {"RS": "Србија", "BA": "БиХ", "ME": "Црна Гора", "HR": "Хрватска", "DE": "Немачка", "AT": "Аустрија", "US": "САД", "MK": "Северна Македонија"}
    return {"od": od, "do": do, "posete": n["ukupno"][0]["sum"]["visits"] if n["ukupno"] else 0,
            "pregledi": n["ukupno"][0]["count"] if n["ukupno"] else 0,
            "strane": [(x["dimensions"]["requestPath"], x["sum"]["visits"], x["count"]) for x in n["strane"]],
            "izvori": [(x["dimensions"]["refererHost"] or "директно / обележивач", x["sum"]["visits"]) for x in n["izvori"]],
            "uredjaji": [(x["dimensions"]["deviceType"], x["sum"]["visits"]) for x in n["uredjaji"]],
            "zemlje": [(ZEMLJE.get(x["dimensions"]["countryName"], x["dimensions"]["countryName"]), x["sum"]["visits"]) for x in n["zemlje"]]}


# ------------------------------------------------------------------ извештај
def kod(s):
    return "`" + str(s).replace("`", "'") + "`"


def izvestaj(d, l, p):
    danas = datetime.date.today().strftime("%-d. %-m. %Y.")
    r = [f"Сајт: {ADRESA} · {danas}", ""]
    r.append("## Доступност")
    if d["greske"]:
        r.append("**Сајт има проблем:** " + "; ".join(d["greske"]))
    else:
        r.append("Све главне адресе раде. " + d["sertifikat"] + ".")
    for u in d["upozorenja"]:
        r.append(f"- ⚠️ {u}")
    r += ["", "<details><summary>Главне адресе</summary>", "", "| Адреса | Статус | Време | Стање |", "|---|---|---|---|"]
    r += [f"| {kod(a)} | {s} | {t} | {st} |" for a, s, t, st in d["redovi"]]
    r += ["", "</details>", ""]
    if l:
        r.append("## Линкови")
        r.append(f"Проверено {l['adresa']} различитих адреса на {l['strana']} страница.")
        for s, st in l["nedostupne"]:
            r.append(f"- ❌ страница из sitemap.xml не ради: {kod(s)} ({st})")
        if l["neispravni"]:
            r += ["", f"**Неисправни линкови ({len(l['neispravni'])})**, треба их поправити у CMS-у:", "",
                  "| Линк | Статус | На страницама |", "|---|---|---|"]
            for u, s, gde, n in l["neispravni"]:
                vise = f" и још {n - len(gde)}" if n > len(gde) else ""
                r.append(f"| {u} | {s} | {', '.join(gde)}{vise} |")
        else:
            r.append("Нема неисправних линкова. ✅")
        if l["rucno"]:
            r += ["", f"<details><summary>Проверити ручно ({len(l['rucno'])}): спољни сајтови су одбили аутоматску проверу "
                  "(често раде у прегледачу)</summary>", "", "| Линк | Статус | На страницама |", "|---|---|---|"]
            r += [f"| {u} | {s} | {', '.join(gde)} |" for u, s, gde, n in l["rucno"]]
            r += ["", "</details>"]
        r.append("")
    if p:
        r.append("## Посећеност (последњих 7 дана)")
        if "greska" in p:
            r.append(f"Подаци из Cloudflare-а нису стигли: {p['greska']}")
        else:
            r.append(f"{p['posete']} посета, {p['pregledi']} прегледа страница "
                     f"({p['od'].strftime('%-d. %-m.')} – {p['do'].strftime('%-d. %-m. %Y.')}). "
                     "Бројање без колачића; посетиоци са укљученим „Не прати ме” се не броје.")
            r += ["", "| Страница | Посете | Прегледи |", "|---|---|---|"]
            r += [f"| {kod(a)} | {v} | {c} |" for a, v, c in p["strane"]]
            r += ["", "**Одакле долазе:** " + ", ".join(f"{a} ({v})" for a, v in p["izvori"]),
                  "", "**Уређаји:** " + ", ".join(f"{a} ({v})" for a, v in p["uredjaji"]),
                  "", "**Државе:** " + ", ".join(f"{a} ({v})" for a, v in p["zemlje"]), ""]
    elif p is None and l is not None:
        r += ["## Посећеност", "Није подешено (видети NADZOR.md).", ""]
    return "\n".join(r) + "\n"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--dostupnost", action="store_true")
    a.add_argument("--linkovi", action="store_true")
    a.add_argument("--poseta", action="store_true")
    a.add_argument("--izvestaj")
    a.add_argument("--json")
    arg = a.parse_args()
    d = dostupnost()
    l = linkovi() if arg.linkovi else None
    p = poseta() if arg.poseta else None
    tekst = izvestaj(d, l, p)
    print(tekst)
    if arg.izvestaj:
        with open(arg.izvestaj, "w", encoding="utf-8") as f:
            f.write(tekst)
    stanje = {"radi": not d["greske"], "greske": d["greske"],
              "neispravni": len(l["neispravni"]) + len(l["nedostupne"]) if l else 0}
    if arg.json:
        with open(arg.json, "w", encoding="utf-8") as f:
            json.dump(stanje, f, ensure_ascii=False)
    sys.exit(0 if stanje["radi"] and not stanje["neispravni"] else 1)


if __name__ == "__main__":
    main()
