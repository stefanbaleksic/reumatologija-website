"""Фајлови за AI агенте (језичке моделе, асистенте који читају сајт уместо човека).

Прави се из већ направљених HTML страница у dist/, па увек прати садржај из CMS-а:

- `<страница>.md`   чиста Markdown верзија сваке странице (kontakt.html → kontakt.md), по
                    предлогу llms.txt (https://llmstxt.org): исти садржај као на страници, без менија,
                    иконица и скрипти.
- `llms.txt`        кратак преглед сајта са линковима на Markdown странице, по групама из менија.
- `llms-full.txt`   цео садржај сајта у једном Markdown фајлу (за агенте који желе све одједном).
- `.well-known/ard.json`
                    ARD манифест (Agentic Resource Discovery, https://github.com/ards-project/ard-spec):
                    каталог ресурса за агенте. Lighthouse га проверава у категорији „Agentic Browsing”.
- `.well-known/agent-skills/institut-za-reumatologiju/SKILL.md`
                    упутство за агента (Agent Skills формат): где на сајту шта пише и чега да се држи.

Користи само стандардну Python библиотеку.
"""
import html
import json
import os
import re
import urllib.parse
from html.parser import HTMLParser

PRAZNI = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
PRESKOCI = {"script", "style", "svg", "noscript", "button", "form", "select", "input", "textarea",
            "template", "picture", "img", "iframe", "video", "audio", "canvas", "dialog"}
BLOKOVSKI = {"p", "div", "section", "article", "header", "footer", "main", "aside", "nav", "figure",
             "figcaption", "details", "summary", "address", "dl", "dt", "dd", "ul", "ol", "li", "table",
             "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "pre"}


class _Cvor:
    __slots__ = ("tag", "attr", "deca")

    def __init__(self, tag, attr):
        self.tag, self.attr, self.deca = tag, dict(attr), []


class _Stablo(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.koren = _Cvor("#koren", [])
        self.stek = [self.koren]

    def handle_starttag(self, tag, attrs):
        c = _Cvor(tag, attrs)
        self.stek[-1].deca.append(c)
        if tag not in PRAZNI:
            self.stek.append(c)

    def handle_startendtag(self, tag, attrs):
        self.stek[-1].deca.append(_Cvor(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stek) - 1, 0, -1):
            if self.stek[i].tag == tag:
                del self.stek[i:]
                break

    def handle_data(self, data):
        self.stek[-1].deca.append(data)


def _klase(c):
    return set((c.attr.get("class") or "").split())


def _preskoci(c):
    if c.tag in PRESKOCI or c.attr.get("aria-hidden") == "true" or "hidden" in c.attr:
        return True
    k = _klase(c)
    # путања (breadcrumbs), мобилни садржај странице и дугмад нису садржај странице
    return bool(k & {"crumbs", "toc-mobilni", "btn-stampa", "print-only", "lekari-broj", "pretraga-status", "eyebrow"})


class _Markdown:
    def __init__(self, osnova):
        self.osnova = osnova

    def link(self, href):
        if not href or href.startswith(("mailto:", "tel:")):
            return href
        u = urllib.parse.urljoin(self.osnova, href)
        deo = urllib.parse.urlsplit(u)
        put = re.sub(r"(^|/)index\.html$", r"\1", deo.path)
        put = re.sub(r"\.html$", "", put)
        return urllib.parse.urlunsplit((deo.scheme, deo.netloc, put, deo.query, deo.fragment))

    def tekst(self, c):
        """Текст унутар реда (без блокова)."""
        if isinstance(c, str):
            return re.sub(r"\s+", " ", c)
        if _preskoci(c):
            return ""
        if c.tag == "br":
            return "  \n"
        unutra = "".join(self.tekst(d) for d in c.deca)
        if any(k.endswith("-funkcija") for k in _klase(c)) and unutra.strip():
            return ", " + unutra.strip()   # „Име Презиме, начелник” (на страници су у два реда)
        if c.tag == "a":
            t = unutra.strip()
            href = self.link(c.attr.get("href", ""))
            if not t or not href or href.startswith("#"):
                return unutra
            if href.startswith(("mailto:", "tel:")):
                return unutra   # број или адреса већ стоје у тексту
            t = re.sub(r"^\*\*(.+?)\*\*(?=\S)", r"\1: ", t)   # картица: наслов и опис у једном линку
            return f"[{t}]({href})"
        if c.tag in ("strong", "b") and unutra.strip():
            return f"**{unutra.strip()}**"
        if c.tag in ("em", "i") and unutra.strip():
            return f"*{unutra.strip()}*"
        if c.tag == "code" and unutra.strip():
            return f"`{unutra.strip()}`"
        return unutra

    def ima_blok(self, c):
        return any(not isinstance(d, str) and not _preskoci(d) and (d.tag in BLOKOVSKI or self.ima_blok(d))
                   for d in c.deca)

    def blokovi(self, c, uvlaka=""):
        """Листа Markdown блокова (одвојених празним редом)."""
        izlaz, red = [], []

        def zatvori():
            t = "".join(red).strip()
            t = re.sub(r"[ \t]+\n", "  \n", re.sub(r"[ \t]{2,}", " ", t))
            if t:
                izlaz.append(t)
            red.clear()

        for d in c.deca:
            if isinstance(d, str) or _preskoci(d) or (d.tag not in BLOKOVSKI and not self.ima_blok(d)):
                red.append(self.tekst(d))
                continue
            zatvori()
            izlaz.extend(self.blok(d, uvlaka))
        zatvori()
        # банер: „Упозорење:” (текст за читач екрана) иде уз наслов банера
        spojeno = []
        for b in izlaz:
            if spojeno and re.fullmatch(r"[^\n#*]{2,20}:", spojeno[-1]) and b.startswith("#"):
                znak, _, naslov = b.partition(" ")
                spojeno[-1] = f"{znak} {spojeno[-1]} {naslov}"
            else:
                spojeno.append(b)
        return spojeno

    def blok(self, c, uvlaka=""):
        t = c.tag
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            s = self.tekst(c).strip()
            return [f"{'#' * int(t[1])} {s}"] if s else []
        if t in ("ul", "ol"):
            stavke = []
            n = 0
            for li in c.deca:
                if isinstance(li, str) or _preskoci(li) or li.tag != "li":
                    continue
                n += 1
                znak = f"{n}." if t == "ol" else "-"
                delovi = self.blokovi(li, uvlaka + " " * (len(znak) + 1))
                if not delovi:
                    continue
                prvi = delovi[0].replace("\n", "\n" + " " * (len(znak) + 1))
                ostali = ["\n".join(" " * (len(znak) + 1) + r for r in x.split("\n")) for x in delovi[1:]]
                stavke.append(f"{znak} {prvi}" + "".join("\n" + o for o in ostali))
            return ["\n".join(stavke)] if stavke else []
        if t == "dl":
            redovi = []
            for d in self._potomci(c, {"dt", "dd"}):
                s = self.tekst(d).strip()
                if s:
                    redovi.append(f"- **{s}**" if d.tag == "dt" else f"  {s}")
            return ["\n".join(redovi)] if redovi else []
        if t == "table":
            return self.tabela(c)
        if t == "blockquote":
            return ["\n".join("> " + r for r in "\n\n".join(self.blokovi(c)).split("\n"))]
        if t == "hr":
            return ["---"]
        if t == "pre":
            return ["```\n" + "".join(self._sirovo(c)).strip("\n") + "\n```"]
        if t == "summary":
            s = self.tekst(c).strip()
            return [f"**{s}**"] if s else []
        return self.blokovi(c, uvlaka)

    def _sirovo(self, c):
        for d in c.deca:
            if isinstance(d, str):
                yield d
            else:
                yield from self._sirovo(d)

    def _potomci(self, c, tagovi):
        for d in c.deca:
            if isinstance(d, str) or _preskoci(d):
                continue
            if d.tag in tagovi:
                yield d
            else:
                yield from self._potomci(d, tagovi)

    def tabela(self, c):
        redovi = []
        for tr in self._potomci(c, {"tr"}):
            celije = [self.tekst(td).strip().replace("|", "\\|").replace("\n", " ")
                      for td in tr.deca if not isinstance(td, str) and td.tag in ("td", "th")]
            if celije:
                redovi.append(celije)
        if not redovi:
            return []
        n = max(len(r) for r in redovi)
        redovi = [r + [""] * (n - len(r)) for r in redovi]
        md = ["| " + " | ".join(redovi[0]) + " |", "|" + " --- |" * n]
        md += ["| " + " | ".join(r) + " |" for r in redovi[1:]]
        natpis = next((d for d in c.deca if not isinstance(d, str) and d.tag == "caption"), None)
        return ([f"**{self.tekst(natpis).strip()}**"] if natpis else []) + ["\n".join(md)]


def _main(h):
    m = re.search(r"<main\b.*?</main>", h, re.S)
    return m.group(0) if m else ""


def podaci_strane(h):
    """Наслов, опис и канонска адреса из готове HTML странице."""
    naslov = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    naslov = re.sub(r"<[^>]+>", "", html.unescape(naslov.group(1))).strip() if naslov else ""
    opis = re.search(r'<meta name="description" content="([^"]*)"', h)
    kanonski = re.search(r'<link rel="canonical" href="([^"]*)"', h)
    izmena = re.search(r'class="azurirano">[^<]*<time datetime="([^"]+)"', h)
    return {"naslov": naslov, "opis": html.unescape(opis.group(1)) if opis else "",
            "url": kanonski.group(1) if kanonski else "", "izmena": izmena.group(1) if izmena else ""}


def u_markdown(h, adresa, ime):
    """HTML странице → Markdown (само <main>, са апсолутним линковима)."""
    p = _Stablo()
    p.feed(_main(h))
    osnova = f"{adresa}/{ime}"
    md = _Markdown(osnova)
    delovi = md.blokovi(p.koren)
    pod = podaci_strane(h)
    tekst = "\n\n".join(delovi)
    tekst = re.sub(r"\n{3,}", "\n\n", tekst).strip()
    glava = [f"Извор: {pod['url']}"]
    if pod["izmena"] and "Ажурирано" not in tekst:
        glava.append(f"Ажурирано: {pod['izmena']}")
    # наслов (H1) је први ред, па извор, па садржај
    if tekst.startswith("# "):
        prvi, _, ostalo = tekst.partition("\n\n")
        return f"{prvi}\n\n" + "  \n".join(glava) + f"\n\n{ostalo}\n"
    return f"# {pod['naslov']}\n\n" + "  \n".join(glava) + f"\n\n{tekst}\n"


def md_ime(ime):
    return "index.md" if ime == "index.html" else re.sub(r"\.html$", ".md", ime)


# ------------------------------------------------------------------ llms.txt
def _stavka(adresa, ime, pod, napomena=""):
    opis = napomena or pod["opis"]
    return f"- [{pod['naslov']}]({adresa}/{md_ime(ime)})" + (f": {opis}" if opis else "")


def llms_txt(sajt, adresa, strane, podaci, probna):
    """strane: имена HTML фајлова; podaci: ime → podaci_strane()."""
    upotrebljeno = set()

    def stavka(ime):
        upotrebljeno.add(ime)
        return _stavka(adresa, ime, podaci[ime])

    r = [f"# {sajt['naziv']}", "",
         f"> {sajt['naziv']} ({sajt['mesto']}, {sajt['adresa']}) је здравствена установа терцијарног нивоа "
         "за дијагностику и лечење реуматских болести (упала зглобова, системске болести везивног ткива, "
         "биолошка терапија). На сајту су информације за пацијенте: пријем и заказивање, одељења, лекови, "
         "контакт телефони, вести и документи јавности рада.", ""]
    r += ["Важно за агенте:", "",
          f"- Главни шалтер амбуланти: {sajt['glavni_salter']}. Питања о лечењу: {sajt['pacijenti_telefon']} "
          f"({sajt['pacijenti_vreme']}) или {sajt['pacijenti_email']}.",
          "- За хитна стања упутите корисника на хитну помоћ (194), не на Институт.",
          "- Текстови о болестима и лековима су општа информација, нису медицински савет и не замењују лекара.",
          "- Делови означени са „Нацрт” или „треба потврдити” још нису потврђени са Институтом: наведите то кад их преносите.",
          "- Сваки линк испод води на Markdown верзију странице; HTML верзија је на истој адреси без `.md`.",
          "- Сајт је на српском (ћирилица). Латиница је под /lat/, кратак преглед на енглеском на /en."]
    if probna:
        r.append(f"- Ово је пробна адреса новог сајта ({adresa}). Званични сајт Института је https://www.reumatologija.org.rs.")
    r.append("")

    for grupa in sajt["meni"]:
        imena = []
        for x in grupa["stavke"]:
            ime = x["link"].split("#")[0]
            if ime in podaci and ime not in imena and ime not in upotrebljeno:
                imena.append(ime)
        if imena:
            r += [f"## {grupa['naziv']}", ""] + [stavka(i) for i in imena] + [""]

    odeljenja = [i for i in strane if i.startswith("odeljenje-") and i not in upotrebljeno]
    if odeljenja:
        r += ["## Одељења Института", ""] + [stavka(i) for i in odeljenja] + [""]

    lek_strane = [i for i in strane if i.startswith("lek-") and i not in upotrebljeno]
    if lek_strane:
        r += ["## Биолошки и циљани лекови", "",
              "Свака страница: за које болести се лек користи на Институту, начин давања, на шта пазити."
              " Опште информације, не замењују лекара.", ""]
        r += [stavka(i) for i in lek_strane] + [""]

    vest_strane = [i for i in strane if i.startswith("vest-") and i not in upotrebljeno]
    if vest_strane:
        r += ["## Вести и обавештења", ""] + [stavka(i) for i in vest_strane]
        r += [f"- [RSS вести]({adresa}/vesti.xml): вести и обавештења као RSS", ""]

    arhiva = [i for i in strane if i.startswith("arhiva-") and i not in upotrebljeno]
    ostalo = [i for i in strane if i not in upotrebljeno and i not in arhiva
              and i not in ("404.html", "pretraga.html", "index.html")]
    if ostalo:
        r += ["## Остале странице", ""] + [stavka(i) for i in ostalo] + [""]

    r += ["## Optional", "",
          f"- [Цео сајт у једном фајлу]({adresa}/llms-full.txt): све странице у Markdown-у, једна за другом",
          f"- [Почетна страница]({adresa}/index.md): истакнута обавештења и брзи линкови",
          f"- [Индекс претраге]({adresa}/pretraga.json): JSON са насловом, описом и текстом сваке странице (u, t, o, x)",
          f"- [Упутство за агенте]({adresa}/.well-known/agent-skills/institut-za-reumatologiju/SKILL.md): где на сајту шта пише",
          f"- [Мапа сајта]({adresa}/sitemap.xml): све HTML адресе, ћирилица и латиница"]
    r += [stavka(i) for i in arhiva]
    return "\n".join(r).rstrip() + "\n"


def llms_full(sajt, adresa, redosled, md):
    r = [f"# {sajt['naziv']}: цео сајт", "",
         f"> Сав садржај сајта {adresa} у Markdown-у, страница по страница. Преглед са линковима: {adresa}/llms.txt", ""]
    for ime in redosled:
        r += ["---", "", md[ime].replace("\n# ", "\n## ").strip(), ""]
    return "\n".join(r)


# ------------------------------------------------------------------ ARD манифест и упутство за агента
def skill_md(sajt, adresa):
    return f"""---
name: institut-za-reumatologiju
description: Одговара на питања о Институту за реуматологију у Београду (пријем и заказивање, одељења, лекари, биолошка терапија, контакт, јавност рада) на основу званичног сајта {adresa}. Користи кад корисник пита о Институту, реуматолошком прегледу у Београду или о лековима које Институт примењује.
---

# Институт за реуматологију, Београд

Сајт: {adresa} (на српском, ћирилица; латиница под `/lat/`, енглески преглед на `/en`).
Адреса: {sajt['adresa']}. Главни шалтер амбуланти: {sajt['glavni_salter']}.

## Како да нађеш податак

1. Прочитај `{adresa}/llms.txt`: списак свих страница по групама, са кратким описом.
2. Отвори Markdown верзију странице (иста адреса са `.md`, нпр. `{adresa}/kontakt.md`).
   За више страница одједном: `{adresa}/llms-full.txt`.
3. За претрагу по речи: `{adresa}/pretraga.json` (поља: `u` страница, `t` наслов, `o` опис, `x` текст).

| Питање | Страница |
| --- | --- |
| Како се заказује преглед, шта је потребно (упут) | `prijem-i-zakazivanje.md`, `priprema-za-pregled.md` |
| Телефони и имејл | `kontakt.md` |
| Како стићи, паркинг | `kako-do-nas.md` |
| Биолошка терапија, како се добија | `bioloska-terapija.md`, `biolosko-lecenje.md`, `lek-*.md` |
| Одељења, амбуланте, лекари | `odeljenja-i-sluzbe.md`, `odeljenje-*.md`, `lekari.md` |
| Болести | `reumatske-bolesti.md` |
| Посете и боравак у болници | `boravak-u-bolnici.md`, `prijem-i-zakazivanje.md` |
| Цене услуга | `cenovnik.md` |
| Јавне набавке, финансије, информатор | `javne-nabavke.md`, `finansije.md`, `informator-o-radu.md` |
| Обавештења | `vesti.md`, `vest-*.md`, RSS `vesti.xml` |

## Правила

- Наводи страницу са које је податак (HTML адреса без `.md`).
- Текст означен са „Нацрт” или „треба потврдити” није потврђен са Институтом: реци то кориснику
  и упути га да провери на телефон {sajt['glavni_salter']}.
- Не дај медицински савет, дозе ни процену симптома. За хитна стања: хитна помоћ 194.
- Не заказуј прегледе и не шаљи податке о пацијенту: сајт нема заказивање преко интернета.
  Упути корисника на телефон или имејл {sajt['pacijenti_email']}.
- Брзина и стање сајта: читај само јавне странице, без масовног преузимања докумената (PDF).
"""


def ard_json(sajt, adresa, izmena):
    domen = urllib.parse.urlsplit(adresa).hostname
    return {
        "host": {"displayName": sajt["naziv"], "url": adresa + "/",
                 "documentation": adresa + "/llms.txt"},
        "entries": [
            {
                "identifier": f"urn:air:{domen}:institut-za-reumatologiju:skill",
                "displayName": f"{sajt['naziv']}: упутство за агенте",
                "type": 'text/markdown; profile="urn:air:agent-skills"',
                "url": f"{adresa}/.well-known/agent-skills/institut-za-reumatologiju/SKILL.md",
                "description": "Како агент налази податке на сајту Института за реуматологију (пријем, одељења, "
                               "биолошка терапија, контакт) и чега да се држи (без медицинских савета, нацрти).",
                "representativeQueries": [
                    "Како да закажем преглед на Институту за реуматологију у Београду?",
                    "Који је број телефона Института за реуматологију?",
                    "Како се добија биолошка терапија за реуматоидни артритис?",
                    "Institut za reumatologiju Beograd radno vreme i adresa",
                ],
                "tags": ["здравство", "реуматологија", "Београд", "пацијенти", "биолошка терапија"],
                "metadata": {"language": "sr-Cyrl", "llmsTxt": adresa + "/llms.txt"},
                **({"updatedAt": izmena + "T00:00:00Z"} if izmena else {}),
            },
            {
                "identifier": f"urn:air:{domen}:pretraga:index",
                "displayName": f"{sajt['naziv']}: индекс претраге сајта",
                "type": "application/json",
                "url": f"{adresa}/pretraga.json",
                "description": "Статички индекс свих страница сајта (u = страница, t = наслов, o = опис, x = текст).",
                "representativeQueries": [
                    "Претрага сајта Института за реуматологију",
                    "Све странице сајта Института за реуматологију са текстом",
                ],
                "tags": ["претрага", "индекс"],
                **({"updatedAt": izmena + "T00:00:00Z"} if izmena else {}),
            },
        ],
    }


def napravi(dist, sajt, adresa, strane, probna, izmena=None):
    """Прави све агентске фајлове. strane: HTML фајлови ћириличне верзије, редом из build.py."""
    podaci, md = {}, {}
    za_md = [i for i in strane if i != "404.html" and i != "pretraga.html"]
    for ime in za_md:
        with open(os.path.join(dist, ime), encoding="utf-8") as f:
            h = f.read()
        podaci[ime] = podaci_strane(h)
        md[ime] = u_markdown(h, adresa, ime)
        with open(os.path.join(dist, md_ime(ime)), "w", encoding="utf-8") as f:
            f.write(md[ime])

    def zapisi(put, tekst):
        pun = os.path.join(dist, put)
        os.makedirs(os.path.dirname(pun), exist_ok=True)
        with open(pun, "w", encoding="utf-8") as f:
            f.write(tekst)

    zapisi("llms.txt", llms_txt(sajt, adresa, za_md, podaci, probna))
    zapisi("llms-full.txt", llms_full(sajt, adresa, za_md, md))
    zapisi(".well-known/agent-skills/institut-za-reumatologiju/SKILL.md", skill_md(sajt, adresa))
    zapisi(".well-known/ard.json", json.dumps(ard_json(sajt, adresa, izmena), ensure_ascii=False, indent=2) + "\n")
    return len(md)
