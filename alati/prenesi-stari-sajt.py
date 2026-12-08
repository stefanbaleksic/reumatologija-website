#!/usr/bin/env python3
"""Пренос докумената са старог сајта (reumatologija.org.rs) на нови, да би стари могао да се угаси.

1. Архивске странице старог сајта (дневни финансијски извештаји, јавне набавке, огласи, кадровски
   подаци, Acta) претвара у странице новог сајта: src/podaci/stranice/arhiva-*.json, са списком докумената.
   Подстранице (нпр. „2019. година“) прати један ниво дубље. Постојећа arhiva-*.json се не мењају (--sve: поново).
2. Преузима све документе са старог сајта на које воде странице у src/podaci (PDF, Word, Excel...)
   у static/dokumenti/arhiva/ и мења линкове у JSON фајловима на нове.
3. Линкове ка архивским страницама старог сајта мења у линкове ка новим страницама.

Стари сајт није доступан из сваке мреже; скрипта се покреће у GitHub Actions (.github/workflows/dokumenti.yml).
Само стандардна библиотека Python-а."""
import concurrent.futures
import glob
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PODACI = os.path.join(KOREN, "src", "podaci")
STRANICE = os.path.join(PODACI, "stranice")
CILJ = os.path.join(KOREN, "static", "dokumenti", "arhiva")
STARI = "https://www.reumatologija.org.rs"
DOMEN = re.compile(r"https?://(?:www\.)?reumatologija\.org\.rs", re.I)
FAJL = re.compile(r"\.(pdf|docx?|xlsx?|xlsm|xlt|pptx?|zip|rar|jpe?g|png|gif|odt|ods)$", re.I)
NAJVISE = 24 * 1024 * 1024   # Cloudflare прима фајлове до 25 MB

# стара адреса → (нова страница, наслов, наднаслов, увод)
ARHIVE = {
    "/dnevni_finasijski_zvestaj/": ("arhiva-dnevni-finansijski-izvestaji", "Дневни финансијски извештаји (архива)",
                                    "Јавност рада", "Дневни извештаји о стању подрачуна Института, објављивани од маја 2021. до фебруара 2022."),
    "/otvoreni-postupak/": ("arhiva-otvoreni-postupak", "Отворени поступак (архива)", "Јавне набавке",
                            "Јавне набавке у отвореном поступку из ранијих година: позиви, конкурсна документација, одлуке и обавештења."),
    "/преговарачки-поступак-без-објављива/": ("arhiva-pregovaracki-postupak", "Преговарачки поступак без објављивања (архива)",
                                              "Јавне набавке", "Јавне набавке у преговарачком поступку без објављивања позива, из ранијих година."),
    "/javne-nabavke-male-vrednosti/": ("arhiva-nabavke-male-vrednosti", "Јавне набавке мале вредности (архива)", "Јавне набавке",
                                       "Јавне набавке мале вредности од 2015. до 2020. године."),
    "/централизоване-јавне-набавке/": ("arhiva-centralizovane-nabavke", "Централизоване јавне набавке (архива)", "Јавне набавке",
                                       "Централизоване јавне набавке из ранијих година."),
    "/оглас-за-посао/": ("arhiva-oglasi", "Огласи за посао (архива)", "Јавност рада",
                         "Огласи за посао и одлуке о избору кандидата из ранијих година."),
    "/кадровски-подаци/": ("arhiva-kadrovski-podaci", "Кадровски подаци (архива)", "Јавност рада",
                           "Извештаји о кадровима и запошљавању Института из ранијих година."),
    "/acta-rheum-beograd/": ("arhiva-acta", "Acta Rheumatologica Belgradensia (архива)", "Наука",
                             "Ранији бројеви часописа Acta Rheumatologica Belgradensia, који издаје Институт."),
}

CIR = "абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ"
LAT = ["a", "b", "v", "g", "d", "dj", "e", "z", "z", "i", "j", "k", "l", "lj", "m", "n", "nj", "o", "p", "r", "s", "t", "c",
       "u", "f", "h", "c", "c", "dz", "s"]
LAT = LAT + [x.capitalize() for x in LAT]


def preuzmi(url, pokusaja=3):
    for i in range(pokusaja):
        try:
            zahtev = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prenos dokumenata na novi sajt)"})
            with urllib.request.urlopen(zahtev, timeout=90) as r:
                return r.read()
        except Exception as g:
            if i == pokusaja - 1:
                raise
            if getattr(g, "code", 0) == 404:
                raise
            print("  поново:", url, g, flush=True)
            time.sleep(3 * (i + 1))


def apsolutna(href):
    href = html.unescape(href.strip())
    if href.startswith("//"):
        href = "https:" + href
    elif href.startswith("/"):
        href = STARI + href
    href = DOMEN.sub(STARI, href)
    # ћирилица и квачице у адреси: urllib прима само ASCII
    d = urllib.parse.urlsplit(href)
    return urllib.parse.urlunsplit((d.scheme, d.netloc, urllib.parse.quote(d.path, safe="/%:@!$&'()*+,;=-._~"),
                                    urllib.parse.quote(d.query, safe="=&%/"), ""))


class Sadrzaj(HTMLParser):
    """Наслови и линкови из главног дела странице (WordPress: .entry-content, иначе .aux-main)."""

    def __init__(self, klasa):
        super().__init__(convert_charrefs=True)
        self.klasa, self.dubina, self.stavke = klasa, 0, []
        self.naslov = self.link = None
        self.tekst = ""
        self.blok = ""     # текст родитељског ставке/пасуса (кад је текст линка „преузми“)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.dubina == 0:
            if self.klasa in (a.get("class") or "").split():
                self.dubina = 1
            return
        if tag not in ("br", "img", "hr", "input", "meta", "link", "source", "wbr"):
            self.dubina += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.naslov = ""
        elif tag == "a" and a.get("href"):
            self.link, self.tekst = apsolutna(a["href"]), ""
        elif tag in ("li", "p", "tr"):
            self.blok = ""

    def handle_endtag(self, tag):
        if self.dubina == 0:
            return
        self.dubina -= 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.naslov is not None:
            t = " ".join(self.naslov.split())
            if t:
                self.stavke.append(("H", t, None))
            self.naslov = None
        elif tag == "a" and self.link:
            self.stavke.append(("A", " ".join(self.tekst.split()), self.link, " ".join(self.blok.split())))
            self.link = None

    def handle_data(self, d):
        if self.dubina == 0:
            return
        if self.naslov is not None:
            self.naslov += d
        if self.link:
            self.tekst += d
        self.blok += d


def procitaj(url):
    h = preuzmi(url).decode("utf-8", "replace")
    naslov = re.search(r"<title>(.*?)</title>", h, re.S)
    naslov = html.unescape(naslov.group(1)).split("–")[0].strip() if naslov else ""
    for klasa in ("entry-content", "aux-main"):
        p = Sadrzaj(klasa)
        p.feed(h)
        if p.stavke:
            return naslov, p.stavke
    return naslov, []


def je_fajl(u):
    put = urllib.parse.urlparse(u).path
    return bool(FAJL.search(put)) or "/wp-content/uploads/" in put or put.startswith("/podaci/")


def naziv_dokumenta(tekst, blok, url):
    t = tekst.strip()
    if len(t) < 4 or re.fullmatch(r"(?i)(преузми|preuzmi|овде|ovde|линк|link|pdf|doc|xls|документ)", t):
        t = blok.replace(tekst, " ").strip(" -–:\u00a0")[:160] or urllib.parse.unquote(url.rsplit("/", 1)[-1])
    return t[:200]


def stranica_arhive(stara, slug, naslov, nadnaslov, uvod):
    print("Архива:", stara)
    _, stavke = procitaj(STARI + urllib.parse.quote(stara))
    grupe, tekuca, vidjeno = [], None, set()

    def dodaj(_, naslov_grupe=None):
        nonlocal tekuca
        if naslov_grupe is not None or tekuca is None:
            tekuca = [naslov_grupe or "", []]
            grupe.append(tekuca)
        return tekuca

    podstranice = []
    for s in stavke:
        if s[0] == "H":
            dodaj(None, s[1])
        elif je_fajl(s[2]):
            if s[2] not in vidjeno:
                vidjeno.add(s[2])
                dodaj(None)[1].append({"naziv": naziv_dokumenta(s[1], s[3], s[2]), "link": s[2]})
        elif DOMEN.match(s[2]) and urllib.parse.unquote(urllib.parse.urlparse(s[2]).path).rstrip("/") not in ("", stara.rstrip("/")):
            podstranice.append((s[1], s[2]))
    # подстранице (нпр. по годинама) један ниво дубље
    for ime, url in podstranice[:60]:
        try:
            nas, pod = procitaj(url)
        except Exception as g:
            print("  ! подстраница", url, g)
            continue
        fajlovi = [{"naziv": naziv_dokumenta(s[1], s[3], s[2]), "link": s[2]} for s in pod
                   if s[0] == "A" and je_fajl(s[2]) and s[2] not in vidjeno and not vidjeno.add(s[2])]
        if fajlovi:
            grupe.append([ime or nas, fajlovi])
    grupe = [g for g in grupe if g[1]]
    if not grupe:
        print("  ! нема докумената на", stara)
        return None
    # без наслова на старој страници: групе по години из назива или путање
    if len(grupe) == 1 and not grupe[0][0]:
        po_godini = {}
        for f in grupe[0][1]:
            m = re.search(r"(20\d\d|19\d\d)", f["naziv"]) or re.search(r"/(20\d\d)/", f["link"])
            po_godini.setdefault(m.group(1) if m else "Остало", []).append(f)
        grupe = [[g, po_godini[g]] for g in sorted(po_godini, reverse=True)]
    blokovi = [{"_block": "napomena", "tekst": "Архива пренета са старог сајта Института. Документи су у изворном облику."}]
    sadrzaj = []
    for i, (ime, fajlovi) in enumerate(grupe, 1):
        ime = ime or "Документи"
        sid = f"g{i}"
        blokovi.append({"_block": "naslov", "tekst": ime, "nivo": "2", "id": sid, "u_sadrzaju": ime})
        blokovi.append({"_block": "fajlovi", "stavke": fajlovi})
        sadrzaj.append(ime)
    s = {"naslov": naslov, "nadnaslov": nadnaslov, "putanja": "Јавност рада", "putanja_link": "finansije.html"
         if "финанс" in naslov.lower() else ("javne-nabavke.html" if nadnaslov == "Јавне набавке" else
                                            ("nauka.html" if nadnaslov == "Наука" else "oglasi.html")),
         "uvod": uvod, "opis": uvod, "slika": "", "oznake": [], "blokovi": blokovi,
         "bocno": [{"_block": "sadrzaj", "naslov": "На овој страници"}] if len(sadrzaj) > 1 else []}
    with open(os.path.join(STRANICE, slug + ".json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"  {slug}: {sum(len(g[1]) for g in grupe)} докумената у {len(grupe)} група")
    return slug


def lokalna_putanja(url):
    put = urllib.parse.unquote(urllib.parse.urlparse(url).path).lstrip("/")
    put = re.sub(r"^wp-content/uploads/", "", put)
    put = "".join(LAT[CIR.index(c)] if c in CIR else c for c in put)
    put = re.sub(r"[^A-Za-z0-9._/-]+", "-", put)
    return "dokumenti/arhiva/" + put


def main():
    sve = "--sve" in sys.argv
    zamene = {}
    for stara, (slug, naslov, nad, uvod) in ARHIVE.items():
        if sve or not os.path.exists(os.path.join(STRANICE, slug + ".json")):
            try:
                stranica_arhive(stara, slug, naslov, nad, uvod)
            except Exception as g:
                print("  ! архива", stara, g)
        if os.path.exists(os.path.join(STRANICE, slug + ".json")):
            for oblik in (stara, urllib.parse.quote(stara).lower(), urllib.parse.quote(stara)):
                for pre in ("https://www.", "http://www.", "https://", "http://"):
                    zamene[pre + "reumatologija.org.rs" + oblik] = slug + ".html"

    jsoni = glob.glob(os.path.join(PODACI, "**", "*.json"), recursive=True)
    linkovi = set()
    for p in jsoni:
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for u in re.findall(r'https?://(?:www\.)?reumatologija\.org\.rs/[^"\s<>\\]+', t):
            if je_fajl(u):
                linkovi.add(u)
        # цела вредност поља "link" (и са размаком у имену фајла, нпр. "Phoenix Pharma.11.08.2020.PDF")
        for u in re.findall(r'"link": "(https?://(?:www\.)?reumatologija\.org\.rs/[^"]+)"', t):
            if je_fajl(u):
                linkovi.add(u)
    print(f"Документи за пренос: {len(linkovi)}")
    ukupno, greske = 0, []

    def jedan(u):
        lok = lokalna_putanja(u)
        cilj = os.path.join(KOREN, "static", lok)
        if not os.path.exists(cilj):
            try:
                podaci = preuzmi(apsolutna(u))
            except Exception as g:
                return u, None, str(g)
            if len(podaci) > NAJVISE:
                return u, None, f"превелик ({len(podaci) // 1024 // 1024} MB)"
            os.makedirs(os.path.dirname(cilj), exist_ok=True)
            with open(cilj, "wb") as f:
                f.write(podaci)
        return u, lok, None

    # више преузимања одједном: стари сајт споро одговара (око 2 s по захтеву)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for i, (u, lok, g) in enumerate(ex.map(jedan, sorted(linkovi)), 1):
            if g:
                greske.append((u, g))
            else:
                ukupno += os.path.getsize(os.path.join(KOREN, "static", lok))
                zamene[u] = lok
            if i % 50 == 0:
                print(f"  {i}/{len(linkovi)}", flush=True)
    for p in jsoni:
        with open(p, encoding="utf-8") as f:
            t = f.read()
        n = t
        for stara in sorted(zamene, key=len, reverse=True):
            n = n.replace(stara, zamene[stara])
        if n != t:
            with open(p, "w", encoding="utf-8") as f:
                f.write(n)
    print(f"Пренето: {len(linkovi) - len(greske)} докумената, {ukupno / 1024 / 1024:.1f} MB")
    for u, g in greske:
        print("  ! није пренето:", u, g)


if __name__ == "__main__":
    main()
