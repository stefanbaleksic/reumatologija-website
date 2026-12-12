#!/usr/bin/env python3
"""Прави сајт Института за реуматологију у фолдер dist/.

Садржај је у src/podaci/ (JSON фајлови које уређује Pages CMS), изглед у static/css/style.css.
Покретање: python3 build.py   (потребан је само Python 3, без додатних библиотека)
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

from ilustracije import IKONE as ILUSTRACIJE, ikona as ikona_odeljenja
import prikaz
import agenti
import kalendar
import recnik
import pregled

KOREN = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(KOREN, "src")
PODACI = os.path.join(SRC, "podaci")
STATIC = os.path.join(KOREN, "static")
DIST = os.path.join(KOREN, "dist")

# Адреса сајта (за sitemap.xml и канонске линкове). Мења се кад сајт добије прави домен.
ADRESA = os.environ.get("SAJT_ADRESA", "https://reumatologija.stefanbaleksic.com").rstrip("/")
NACRT = os.environ.get("NACRT") == "1"   # пробна адреса: без индексирања
# Google индексира само прави домен Института. Пробне адресе (reumatologija.stefanbaleksic.com, нацрт)
# добијају noindex, да се не би у претрази појавиле поред правог сајта.
PRAVI_DOMEN = "reumatologija.org.rs"
INDEKSIRAJ = not NACRT and (urllib.parse.urlparse(ADRESA).hostname or "").removeprefix("www.") == PRAVI_DOMEN
# Мерење посета: Cloudflare Web Analytics, без колачића (токен сајта из Cloudflare-а, променљива CF_ANALITIKA_TOKEN
# у GitHub-у). Без токена, на нацрту и у прегледу PR-а нема бројања и CSP остаје 'self'. Упутство: NADZOR.md.
ANALITIKA = "" if NACRT else os.environ.get("CF_ANALITIKA_TOKEN", "").strip()
if ANALITIKA and not re.fullmatch(r"[0-9a-f]{32}", ANALITIKA):
    sys.exit("CF_ANALITIKA_TOKEN није исправан токен (32 хексадецимална знака из Cloudflare Web Analytics)")
# Истакнуто обавештење без поља „Важи до” скида се са почетне после оволико дана (остаје на страници Вести)
ISTAKNUTO_DANA = 180

MESECI = ["јануар", "фебруар", "март", "април", "мај", "јун", "јул", "август",
          "септембар", "октобар", "новембар", "децембар"]


def ucitaj(*putanja):
    with open(os.path.join(PODACI, *putanja), encoding="utf-8") as f:
        return json.load(f)


def e(tekst):
    """Обичан текст у HTML (без ознака)."""
    return html.escape(str(tekst or ""), quote=True)


def bogat(tekst):
    """Текст из CMS-а у коме су дозвољене основне ознаке (<strong>, <a>, <p>...)."""
    return ors_link(auto_linkovi(str(tekst or "")))


MEJL_RE = re.compile(r"(?<![\w.@+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w@-])")
# 011/3600-931, 011 3600 931, 064 852 2826, +381 11 3600 931 (без бројева у датумима, ценама и сл.)
TELEFON_RE = re.compile(r"(?<![\w/.,+-])(?:\+381[ /]?\d{2}|0\d{1,2})[/ ]?\d{3,4}[- ]?\d{3,4}(?:[- ]\d{2,4})?(?![\w/-])")


def auto_linkovi(t):
    """Имејл адресе и телефони у тексту постају линкови (mailto:/tel:), осим ако су већ у <a> или у атрибуту."""
    if "@" not in t and not re.search(r"\d", t):
        return t
    delovi = re.split(r"(<[^>]*>)", t)
    u_linku = 0
    for i, d in enumerate(delovi):
        if i % 2:
            if re.match(r"<a[\s>]", d, re.I):
                u_linku += 1
            elif re.match(r"</a\s*>", d, re.I):
                u_linku = max(0, u_linku - 1)
            continue
        if u_linku or not d:
            continue
        d = MEJL_RE.sub(lambda m: f'<a href="mailto:{m.group()}">{m.group()}</a>', d)
        d = re.sub(r"(<a [^>]*>.*?</a>)|" + TELEFON_RE.pattern,
                   lambda m: m.group(1) or _tel_link(m.group()), d)
        delovi[i] = d
    return "".join(delovi)


def _tel_link(broj):
    href = tel_href(broj)
    return f'<a href="{href}"><span class="nobr">{broj}</span></a>' if href else broj


def ors_link(t):
    """Линк „ors:bolest-lupus.html“ води на сајт удружења ORS; адреса сајта је у sajt.json (ors_adresa)."""
    return t.replace('href="ors:', 'href="' + SAJT.get("ors_adresa", "https://www.ors.rs").rstrip("/") + "/") if "ors:" in t else t


def datum_tekst(iso):
    if not iso:
        return ""
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}. {MESECI[d.month - 1]} {d.year}."


def datum_en(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%-d %B %Y")


def tel_href(broj):
    """011/3600-931 -> tel:+381113600931 (само први број ако их има више)."""
    prvi = re.split(r"[·,]| до ", broj)[0]
    cifre = re.sub(r"\D", "", prvi)
    if not cifre or len(cifre) < 6:
        return ""
    if cifre.startswith("0"):
        cifre = "381" + cifre[1:]
    return "tel:+" + cifre


# ------------------------------------------------------------------ иконе и логотип
IKONE = {}
with open(os.path.join(SRC, "ikone.txt"), encoding="utf-8") as f:
    for red in f.read().split("\n"):
        if red.strip():
            ime, vb, telo = red.split("|", 2)
            IKONE[ime] = (vb, telo)

with open(os.path.join(STATIC, "img", "logo.svg"), encoding="utf-8") as f:
    _logo = f.read()
LOGO_SIMBOL = re.sub(r"<title[^>]*>.*?</title>", "", _logo.split(">", 1)[1].rsplit("</svg>", 1)[0])
LOGO_SIMBOL = LOGO_SIMBOL.replace('fill="#000"', 'class="logo-ink"')


def ikona(ime, klasa="icon"):
    return f'<svg class="{klasa}" aria-hidden="true" focusable="false"><use href="#i-{ime}"/></svg>'


def svg_defs():
    simboli = "".join(f'<symbol id="{ime}" viewBox="{vb}">{telo}</symbol>' for ime, (vb, telo) in IKONE.items())
    return ('<svg class="svg-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>'
            f'<symbol id="logo" viewBox="0 0 1064 1121">{LOGO_SIMBOL}</symbol>{simboli}</defs></svg>')


# ------------------------------------------------------------------ фотографије (Unsplash)
SLIKE = {s["ime"]: s for s in ucitaj("slike.json")}


def fotografija(ime, klasa="page-head-media"):
    s = SLIKE.get(ime)
    if not s:
        return ""
    fajl = f"img/foto/{ime}.jpg"
    izvor = f"https://unsplash.com/photos/{s['unsplash_id']}"
    potpis = (f'<figcaption>Фото: <a href="{izvor}"><span lang="en">{e(s["autor"])}</span>, '
              f'<span lang="en">Unsplash</span></a></figcaption>')
    if not os.path.exists(os.path.join(STATIC, fajl)):
        # фотографија још није преузета (alati/preuzmi-slike.py): место остаје у боји логотипа
        print(f"  ! нема фотографије {fajl}, покрените alati/preuzmi-slike.py", file=sys.stderr)
        return f'<div class="{klasa} foto-nema" aria-hidden="true"></div>'
    sirina, visina = s.get("sirina", 1200), s.get("visina", 800)
    varijante = [(f"img/foto/{ime}-640.jpg", 640), (fajl, sirina)]
    slika = slika_picture(fajl, varijante, "(max-width: 960px) 100vw, 45vw", s["alt"], sirina, visina)
    return f'<figure class="{klasa}">{slika}{potpis}</figure>'


def slika_picture(fajl, varijante, sizes, alt, sirina, visina, prioritet=True):
    """<picture>: AVIF, па WebP, па JPEG (ако постоје, види alati/optimizuj-slike.py).
    varijante: [(путања.jpg, ширина)]; фотографије у заглављу страница су највећи елемент (LCP),
    па се учитавају одмах (fetchpriority=high), а остале лењо (loading=lazy)."""
    postoji = [(f, w) for f, w in varijante if os.path.exists(os.path.join(STATIC, f))] or [(fajl, sirina)]
    izvori = ""
    for ext, tip in ((".avif", "image/avif"), (".webp", "image/webp")):
        delovi = [(f[:-4] + ext, w) for f, w in postoji if os.path.exists(os.path.join(STATIC, f[:-4] + ext))]
        if len(delovi) == len(postoji):
            izvori += f'<source type="{tip}" srcset="{", ".join(f"{f} {w}w" for f, w in delovi)}" sizes="{sizes}">'
    srcset = f' srcset="{", ".join(f"{f} {w}w" for f, w in postoji)}" sizes="{sizes}"' if len(postoji) > 1 else ""
    ucitavanje = ' fetchpriority="high"' if prioritet else ' loading="lazy"'
    return (f'<picture>{izvori}<img src="{fajl}"{srcset} alt="{e(alt)}" width="{sirina}" height="{visina}"'
            f' decoding="async"{ucitavanje}></picture>')


# ------------------------------------------------------------------ заглавље и подножје
SAJT = ucitaj("sajt.json")
RECNIK = recnik.ucitaj(PODACI)


# Верзија CSS/JS у адреси (?v=...), да прегледач после измене не користи стари фајл из кеша
def _verzija(put):
    with open(os.path.join(KOREN, "static", put), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:10]


def _sajt_css():
    """fontovi.css + style.css + linkovi.css + prikaz.css + dodaci.css у један смањен фајл (један захтев мање који блокира приказ)."""
    t = ""
    for ime in ("fontovi.css", "style.css", "linkovi.css", "prikaz.css", "dodaci.css"):
        with open(os.path.join(STATIC, "css", ime), encoding="utf-8") as f:
            t += f.read() + "\n"
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*([{};])\s*", r"\1", t)
    t = re.sub(r"([:,])\s+", r"\1", t)
    return t.replace(";}", "}").strip() + "\n"


SAJT_CSS = _sajt_css()
VERZIJA = {p: _verzija(p) for p in ("js/site.js",)}
VERZIJA["css/sajt.css"] = hashlib.sha1(SAJT_CSS.encode()).hexdigest()[:10]


def link_attr(link):
    if link.startswith("ors:"):
        link = SAJT.get("ors_adresa", "https://www.ors.rs").rstrip("/") + "/" + link[4:]
    spoljni = link.startswith("http")
    return f'href="{e(link)}"' + (' rel="noopener"' if spoljni else "")


def zaglavlje(aktivno, putanja_fajla="index.html"):
    s = SAJT
    stavke = []
    for i, grupa in enumerate(s["meni"]):
        pod = "".join(f'<li><a {link_attr(x["link"])}'
                      + (' aria-current="page"' if x["link"].split("#")[0] == aktivno and "#" not in x["link"] else "")
                      + f'>{e(x["naziv"])}</a></li>' for x in grupa["stavke"])
        tekuca = any(x["link"].split("#")[0] == aktivno for x in grupa["stavke"])
        stavke.append(
            f'<li class="nav-item"><button class="nav-link{" je-tekuca" if tekuca else ""}" type="button" '
            f'aria-expanded="false" aria-controls="dd-{i}">{e(grupa["naziv"])}{ikona("chevron-down")}</button>'
            f'<ul class="dropdown" id="dd-{i}">{pod}</ul></li>')
    tel = s["glavni_salter"]
    en = putanja_fajla == "en.html"
    return f'''<a class="skip" href="#sadrzaj">Пређи на садржај</a>
<aside class="utility" aria-label="Брзи контакт"><div class="wrap">
  <ul>
    <li class="u-tel">{ikona("phone")}<span class="u-oznaka">Главни шалтер</span> <a class="mono" href="{tel_href(tel)}"><span class="sr-only u-sr">Главни шалтер </span>{e(tel)}</a></li>
    <li class="u-mail">{ikona("mail")}<a href="mailto:{e(s["pacijenti_email"])}">{e(s["pacijenti_email"])}</a></li>
    <li class="u-trazi"><a href="pretraga.html">{ikona("search")}<span class="u-tekst">Претрага</span></a></li>
    <li><a class="pismo-link" data-notr href="lat/{e(putanja_fajla)}" lang="sr-Latn" hreflang="sr-Latn">Latinica</a></li>
    <li><a href="en.html" lang="en" hreflang="en">English</a></li>
    <li class="u-prikaz">{prikaz.dugme(en, kratko=True, klasa="prikaz-dugme-traka")}{prikaz.izlaz_citanja(en)}</li>
  </ul>
  <p class="utility-adresa">{ikona("location")}{e(s["adresa"])}</p>
</div></aside>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html">
    <svg viewBox="0 0 1064 1121" aria-hidden="true" focusable="false"><use href="#logo"/></svg>
    <span class="brand-name"><strong>{e(s["naziv"])}</strong> <span>{e(s["mesto"])}</span></span><span class="sr-only">, почетна страница</span>
  </a>
  <button class="btn btn-default nav-toggle" type="button" aria-controls="glavna-navigacija" aria-expanded="false">{ikona("menu")}<span>Мени</span></button>
  <nav class="nav" id="glavna-navigacija" aria-label="Главна навигација"><ul>{"".join(stavke)}</ul></nav>
  <a class="btn btn-confirm nav-cta" {link_attr(s["istaknuto_dugme"]["link"])}>{e(s["istaknuto_dugme"]["tekst"])}</a>
</div></header>'''


def podnozje(en=False):
    s = SAJT
    kolone = "".join(
        f'<nav aria-labelledby="f-{i}"><details class="f-grupa" open><summary><h2 id="f-{i}">{e(k["naslov"])}</h2>{ikona("chevron-down")}</summary><ul>'
        + "".join(f'<li><a {link_attr(x["link"])}>{e(x["naziv"])}</a></li>' for x in k["stavke"])
        + "</ul></details></nav>" for i, k in enumerate(s["podnozje"]))
    godina = datetime.date.today().year
    return f'''<footer class="site-footer"><div class="wrap">
  <div>
    <a class="brand" href="index.html">
      <svg viewBox="0 0 1064 1121" aria-hidden="true" focusable="false"><use href="#logo"/></svg>
      <span class="brand-name"><strong>{e(s["naziv"])}</strong> <span>{e(s["mesto"])}</span></span><span class="sr-only">, почетна страница</span>
    </a>
    <address>
      <span>{e(s["adresa"])}</span>
      <span>Главни шалтер: <a class="mono" href="{tel_href(s["glavni_salter"])}">{e(s["glavni_salter"])}</a></span>
      <a href="mailto:{e(s["pacijenti_email"])}">{e(s["pacijenti_email"])}</a>
    </address>
    {prikaz.dugme(en, klasa="btn btn-default prikaz-dugme-podnozje")}
  </div>
  {kolone}
</div>
<div class="footer-bottom"><div class="wrap">
  <span>© {godina} {e(s["naziv"])}</span>
  <a href="#vrh">Назад на врх</a>
</div></div>
</footer>'''


def donja_traka(en=False):
    """Телефон: два велика дугмета при дну екрана (позив главном шалтеру и пријем и заказивање)."""
    s = SAJT
    tel, dugme = s["glavni_salter"], s["istaknuto_dugme"]
    poziv, oznaka = ("Call", "Call the main desk") if en else ("Позовите", "Позовите главни шалтер")
    jezik = ' lang="sr-Cyrl"' if en else ""
    return (f'<nav class="donja-traka" aria-label="{"Quick actions" if en else "Брзе радње"}">'
            f'<a class="btn btn-default" href="{tel_href(tel)}" aria-label="{oznaka}, {e(tel)}">{ikona("phone")}{poziv}</a>'
            f'<a class="btn btn-confirm" {link_attr(dugme["link"])}{jezik}>{e(dugme["tekst"])}</a></nav>')


def cista_adresa(putanja_fajla, pismo=""):
    """Јавна адреса странице без .html (Cloudflare преусмерава kontakt.html на /kontakt)."""
    put = "" if putanja_fajla == "index.html" else re.sub(r"\.html$", "", putanja_fajla)
    return f"{ADRESA}/{pismo}{put}"


def ld_json(podaci):
    """schema.org подаци за претраживаче (JSON-LD; не извршава се, па га CSP не блокира)."""
    t = json.dumps(podaci, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{t}</script>'


def organizacija_ld():
    s = SAJT
    ulica, _, mesto = s["adresa"].partition(",")
    posta, _, grad = mesto.strip().partition(" ")
    return {
        "@type": ["Hospital", "MedicalOrganization"], "@id": ADRESA + "/#institut",
        "name": s["naziv"], "alternateName": "Institute of Rheumatology Belgrade",
        "url": ADRESA + "/", "logo": ADRESA + "/img/logo.svg", "image": ADRESA + "/img/zgrada-instituta-1240.jpg",
        "telephone": "+381 " + s["glavni_salter"].lstrip("0").replace("/", " "), "email": s.get("pacijenti_email"),
        "address": {"@type": "PostalAddress", "streetAddress": ulica.strip(), "postalCode": posta,
                    "addressLocality": grad or s.get("mesto"), "addressCountry": "RS"},
        "medicalSpecialty": "Rheumatologic", "isAcceptingNewPatients": True,
        "sameAs": ["https://www.reumatologija.org.rs/"],
    }


# ------------------------------------------------------------------ документи, датум измене, штампа
def velicina_tekst(bajtova):
    if bajtova >= 1024 * 1024:
        return f"{bajtova / 1024 / 1024:.1f} MB".replace(".", ",")
    return f"{max(1, round(bajtova / 1024))} KB"


def dok_podaci(link):
    """Врста и величина локалног документа (dokumenti/...), нпр. ("PDF", "2,4 MB"). За спољне линкове само врста."""
    put = urllib.parse.unquote(link.split("#")[0].split("?")[0]).lstrip("/")
    ext = put.rsplit(".", 1)[-1].upper() if "." in put[-6:] else ""
    ext = {"DOCX": "Word", "DOC": "Word", "XLSX": "Excel", "XLS": "Excel", "XLSM": "Excel", "PPTX": "PowerPoint", "PPT": "PowerPoint"}.get(ext, ext)
    put = put.removeprefix("static/")
    fajl = os.path.join(STATIC, put)
    vel = velicina_tekst(os.path.getsize(fajl)) if put.startswith("dokumenti/") and os.path.isfile(fajl) else ""
    return ext, vel


_PDF_IZVESTAJ = None
MIME = {"pdf": "application/pdf", "doc": "application/msword", "xls": "application/vnd.ms-excel",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def dok_dodatno(link):
    """Шта још треба рећи о документу пре отварања (WCAG 2.4.4, 3.1.2), из alati/pdf-izvestaj.json
    (alati/pdf-pristupacnost.py): напомене за текст линка и атрибути type/hreflang."""
    global _PDF_IZVESTAJ
    if _PDF_IZVESTAJ is None:
        try:
            with open(os.path.join(KOREN, "alati", "pdf-izvestaj.json"), encoding="utf-8") as f:
                _PDF_IZVESTAJ = json.load(f).get("dokumenti", {})
        except (OSError, json.JSONDecodeError):
            _PDF_IZVESTAJ = {}
    put = urllib.parse.unquote(link.split("#")[0].split("?")[0]).lstrip("/").removeprefix("static/")
    ext = put.rsplit(".", 1)[-1].lower()
    attr = f' type="{MIME[ext]}"' if ext in MIME and put.startswith("dokumenti/") else ""
    napomene = []
    d = _PDF_IZVESTAJ.get(put) or {}
    jezik = d.get("jezik") or d.get("jezik_teksta")
    if jezik:
        attr += f' hreflang="{e(jezik)}"'
        if jezik.startswith("en"):
            napomene.append("на енглеском")
    if d.get("skeniran"):
        napomene.append("скениран, без текста")
    return napomene, attr


DOK_LINK = re.compile(r'<a\b([^>]*?)\shref="((?:/?static/)?dokumenti/[^"]+)"([^>]*)>(.*?)</a>', re.S)


def dokumenti_info(h):
    """Уз сваки линк ка документу у тексту страница: врста и величина фајла, нпр. „(PDF, 2,4 MB)” (WCAG 2.4.4).
    Линкови из блока „Документи” већ имају ознаку (data-dok) и прескачу се."""
    def zameni(m):
        pre, link, posle, tekst = m.groups()
        if "data-dok" in pre + posle or re.search(r"\d\s*[KM]B\b", tekst):
            return m.group(0)   # блок „Документи” или величина већ пише у тексту
        ext, vel = dok_podaci(link)
        if not ext:
            return m.group(0)
        napomene, attr = dok_dodatno(link)
        info = ", ".join(x for x in (ext, vel, *napomene) if x)
        return f'<a{pre} href="{link}"{attr}{posle}>{tekst}<span class="dok-info"> ({info})</span></a>'
    return DOK_LINK.sub(zameni, h)


_IZMENE = {}


def datum_izmene(putanja):
    """Датум последње измене фајла у Git-у (свака измена у CMS-у је commit). Без Git историје: None."""
    if putanja not in _IZMENE:
        try:
            r = subprocess.run(["git", "log", "-1", "--format=%cs", "--", putanja], cwd=KOREN,
                               capture_output=True, text=True, timeout=20)
            _IZMENE[putanja] = r.stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            _IZMENE[putanja] = None
    return _IZMENE[putanja]


def stampa_zaglavlje(adresa):
    """Види се само при штампи: назив, адреса и телефони Института изнад садржаја, адреса странице испод."""
    s = SAJT
    return (f'<div class="stampa-zaglavlje"><strong>{e(s["naziv"])}</strong>'
            f'<span>{e(s["adresa"])} · Главни шалтер {e(s["glavni_salter"])} · {e(s["pacijenti_email"])}</span>'
            f'<span>{e(adresa)}</span></div>')


def strana(naslov, opis, sadrzaj, aktivno, putanja_fajla, slika=None, putanja=None, ld_dodatno=None):
    # речник: прво појављивање медицинског појма постаје линк са објашњењем (recnik.py)
    sadrzaj, pojmovi = recnik.oznaci(sadrzaj, RECNIK, putanja_fajla)
    pun_naslov = naslov if aktivno == "index.html" else f"{naslov} · {SAJT['naziv']}"
    robots = "" if INDEKSIRAJ else '<meta name="robots" content="noindex">\n'
    kanonski = cista_adresa(putanja_fajla)
    # hreflang: ћирилица, латиница (lat/) и енглески (само почетна ↔ en)
    if putanja_fajla == "404.html":
        alt = ""
    elif putanja_fajla == "en.html":
        alt = (f'<link rel="alternate" hreflang="en" href="{kanonski}">'
               f'<link rel="alternate" hreflang="sr-Cyrl" href="{ADRESA}/">'
               f'<link rel="alternate" hreflang="sr-Latn" href="{ADRESA}/lat/">')
    else:
        alt = (f'<link rel="alternate" hreflang="sr-Cyrl" href="{kanonski}">'
               f'<link rel="alternate" hreflang="sr-Latn" href="{cista_adresa(putanja_fajla, "lat/")}">'
               f'<link rel="alternate" hreflang="x-default" href="{kanonski}">'
               + (f'<link rel="alternate" hreflang="en" href="{ADRESA}/en">' if putanja_fajla == "index.html" else ""))
    alt = f"<!--alt-->{alt}<!--/alt-->" if alt else ""
    og_slika = ADRESA + "/" + (slika or "img/zgrada-instituta-1240.jpg")
    ld = [organizacija_ld()] if putanja_fajla == "index.html" else [
        {"@type": "WebPage", "name": naslov, "url": kanonski, "inLanguage": "en" if putanja_fajla == "en.html" else "sr-Cyrl",
         "isPartOf": {"@type": "WebSite", "name": SAJT["naziv"], "url": ADRESA + "/"},
         "publisher": {"@id": ADRESA + "/#institut"},
         "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
             for i, (n, u) in enumerate([("Почетна", ADRESA + "/")] + (putanja or []) + [(naslov, kanonski)])]}}]
    ld += ld_dodatno or []
    # Markdown верзија странице и llms.txt за AI агенте (agenti.py, предлог https://llmstxt.org)
    agent_linkovi = "" if putanja_fajla in ("404.html", "pretraga.html", "pregled-nacrta.html") else (
        f'<link rel="alternate" type="text/markdown" href="/{agenti.md_ime(putanja_fajla)}">'
        '<link rel="describedby" type="text/plain" href="/llms.txt">\n')
    ld_tekst = "" if putanja_fajla == "404.html" else ld_json({"@context": "https://schema.org", "@graph": ld})
    return f'''<!doctype html>
<html lang="sr-Cyrl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(pun_naslov)}</title>
<meta name="description" content="{e(opis)}">
{robots}<link rel="canonical" href="{e(kanonski)}">
{alt}
<meta property="og:title" content="{e(naslov)}">
<meta property="og:description" content="{e(opis)}">
<meta property="og:type" content="{"article" if putanja_fajla.startswith("vest-") else "website"}">
<meta property="og:url" content="{e(kanonski)}">
<meta property="og:site_name" content="{e(SAJT["naziv"])}">
<meta property="og:locale" content="{"en_US" if putanja_fajla == "en.html" else "sr_RS"}">
<meta property="og:image" content="{e(og_slika)}">
<meta name="twitter:card" content="summary_large_image">
{ld_tekst}
<meta name="theme-color" content="#B5010C">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="img/logo.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="img/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
{agent_linkovi}<link rel="alternate" type="application/rss+xml" title="{e(SAJT["naziv"])}: вести и обавештења" href="/vesti.xml">
<link rel="preload" href="fonts/inter-cyrillic-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/jetbrains-mono-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/sajt.css?v={VERZIJA["css/sajt.css"]}">
{f'<meta name="analitika" content="{ANALITIKA}">' if ANALITIKA else ""}
<script>{prikaz.GLAVA_SKRIPTA}</script>
</head>
<body>
<div id="vrh"></div>
{stampa_zaglavlje(kanonski)}
{svg_defs()}{prikaz.SVG_FILTERI}
{zaglavlje(aktivno, putanja_fajla)}
{dokumenti_info(sadrzaj)}
{donja_traka(putanja_fajla == "en.html")}
{podnozje(putanja_fajla == "en.html")}
{prikaz.prozor(putanja_fajla == "en.html", SAJT["pacijenti_email"])}
{prikaz.citac(putanja_fajla == "en.html")}{recnik.sabloni(RECNIK, pojmovi)}
<script src="js/site.js?v={VERZIJA["js/site.js"]}" defer></script>
</body>
</html>
'''


# ------------------------------------------------------------------ блокови страница
def blok_naslov(b, _):
    nivo = "3" if str(b.get("nivo")) == "3" else "2"
    idattr = f' id="{e(b["id"])}"' if b.get("id") else ""
    slika = ikona_odeljenja(b.get("ikona") or "", "odeljenje-ikona naslov-ikona")
    klasa = f"blok-naslov nivo-{nivo}" + (" s-ikonom" if slika else "")
    return f'<h{nivo} class="{klasa}"{idattr}>{slika}{e(b["tekst"])}</h{nivo}>'


def blok_tekst(b, _):
    return f'<div class="body prose">{bogat(b.get("sadrzaj"))}</div>'


def blok_ukratko(b, ctx):
    """Стари блок „Укратко“ (сиви оквир). Сивих банера више нема: приказује се као плави инфо банер."""
    return blok_upozorenje({"vrsta": "info", "naslov": b.get("naslov"), "tekst": b.get("tekst")}, ctx)


def blok_napomena(b, _):
    return f'<p class="signature">{bogat(b.get("tekst"))}</p>'


# ------------------------------------------------------------------ банери (Pajamas GlAlert)
# ПРАВИЛО ЗА ЦЕО САЈТ: постоје само четири типа банера, сваки са својом иконицом и истом величином слова.
#   info       плаво   (информација)                         иконица info
#   upozorenje жуто    (упозорење)                           иконица warning
#   hitno      црвено  (грешка, хитно, критично)             иконица error
#   uspeh      зелено  (успешно, најава, ново обавештење)    иконица check-circle
# Сивих банера нема. Сви банери на сајту праве се функцијом baner(); CMS поље „Тип“ нуди само ова четири.
TIPOVI_BANERA = {
    "info": ("alert-info", "info", "Информација"),
    "upozorenje": ("alert-warning", "warning", "Упозорење"),
    "hitno": ("alert-danger", "error", "Хитно"),
    "uspeh": ("alert-success", "check-circle", "Обавештење"),
}


def baner(tip, naslov="", telo="", nivo=3, tag="div"):
    """Један банер. `telo` је већ готов HTML (пасуси, мета подаци, линк)."""
    klasa, ik, uloga = TIPOVI_BANERA.get(tip) or TIPOVI_BANERA["info"]
    h = f'<h{nivo} class="alert-naslov">{e(naslov)}</h{nivo}>' if naslov else ""
    return (f'<{tag} class="alert {klasa}">{ikona(ik, "icon alert-icon")}<div class="alert-telo">'
            f'<span class="sr-only">{uloga}: </span>{h}{telo}</div></{tag}>')


def blok_upozorenje(b, _):
    return baner(b.get("vrsta"), b.get("naslov"), f'<p>{bogat(b.get("tekst"))}</p>')


def blok_provera(b, _):
    return '<ul class="checklist">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b.get("stavke", [])) + "</ul>"


def blok_lista(b, _):
    uvod = f'<p class="body">{bogat(b["uvod"])}</p>' if b.get("uvod") else ""
    klasa = "legal" if b.get("sitna") else "lista"
    return uvod + f'<ul class="{klasa}">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b.get("stavke", [])) + "</ul>"


def blok_koraci(b, _):
    vrem = b.get("vremenska")
    ikone = not vrem and any(x.get("ikona") for x in b.get("stavke", []))

    def znak(i, x):
        if vrem:
            return f'<span class="godina" aria-hidden="false">{e(x["naslov"])}</span>'
        if ikone:  # иконица корака, редни број као значка у углу
            return (f'<span class="korak-ikona" aria-hidden="true">{ikona_odeljenja(x.get("ikona") or "")}'
                    f'<span class="step mono">{i}</span></span>')
        return f'<span class="step mono" aria-hidden="true">{i}</span>'
    stavke = "".join(
        f'<li>{znak(i, x)}<div>'
        + ("" if vrem else f'<h3>{e(x["naslov"])}</h3>')
        + f'<p>{bogat(x.get("tekst"))}</p></div></li>'
        for i, x in enumerate(b.get("stavke", []), 1))
    return f'<ol class="{"timeline" if vrem else "koraci"}{" koraci-ikone" if ikone else ""}">{stavke}</ol>'


def blok_kartice(b, _):
    num = b.get("numerisane")
    stavke = []
    for i, x in enumerate(b.get("stavke", []), 1):
        znak = f'<span class="step mono" aria-hidden="true">{i}</span>' if num else ""
        slika = ikona_odeljenja(x.get("ikona") or "")
        if znak and slika:  # број као значка у углу иконице, као код корака
            znak, slika = "", f'<span class="korak-ikona" aria-hidden="true">{slika}<span class="step mono">{i}</span></span>'
        unutra = f'{znak}{slika}<span><strong>{e(x["naslov"])}</strong><small>{e(x.get("opis"))}</small></span>'
        if x.get("link"):
            stavke.append(f'<li><a {link_attr(x["link"])}>{unutra}</a></li>')
        else:
            stavke.append(f'<li><div class="kartica">{unutra}</div></li>')
    ikone = any(x.get("ikona") for x in b.get("stavke", []))
    klase = "who" + (" who-tri" if len(stavke) % 3 == 0 or (ikone and len(stavke) > 6) else "") + (" who-ikone" if ikone else "")
    return f'<ul class="{klase}">' + "".join(stavke) + "</ul>"


def nobr(tekst):
    """Кратки бројеви у тексту поред телефона (нпр. „3600-842”) се не преламају."""
    return re.sub(r"(\d+(?:[-/]\d+)+)", r'<span class="nobr">\1</span>', e(tekst))


def broj_html(broj):
    """Телефон као линк (ако личи на број), у моно фонту."""
    delovi = re.split(r"(\s·\s)", broj)
    out = []
    for d in delovi:
        if d.strip() == "·":
            out.append(d)
            continue
        m = re.search(r"(0\d{1,3}[/ ]?\d{3,4}[- ]?\d{2,4}(?:[- ]\d{2,4})?|06\d[ /]?\d{2,3}[ -]\d{2,3}[ -]\d{2,4})", d)
        if m and not re.search(r"\d:\d", d):
            pre, br, posle = d[:m.start()], m.group(1), d[m.end():]
            out.append(f'{nobr(pre)}<a class="mono" href="{tel_href(br)}">{e(br)}</a>{nobr(posle)}')
        else:
            out.append(f'<span class="mono">{e(d)}</span>')
    return "".join(out)


def blok_telefoni(b, _):
    naslov = f'<h3 class="blok-naslov nivo-3">{e(b["naslov"])}</h3>' if b.get("naslov") else ""
    redovi = "".join(f'<div class="dir-red"><dt>{e(x["naziv"])}</dt><dd class="num">{broj_html(x["broj"])}</dd></div>'
                     for x in b.get("stavke", []))
    return f'{naslov}<dl class="directory">{redovi}</dl>'


def osoba_html(tekst, avatar=True):
    """Име особе крупније (као на страници Наши лекари), функција после зареза испод, уз аватар док нема фотографија."""
    ime, _, funkcija = tekst.partition(", ")
    unutra = (f'<span class="osoba-ime">{e(ime)}</span>'
              + (f'<span class="osoba-funkcija">{e(funkcija)}</span>' if funkcija else ""))
    if not avatar:
        return e(tekst)
    return f'<span class="osoba">{ikona_odeljenja("lekar", "lekar-slika")}<span class="osoba-tekst">{unutra}</span></span>'


def blok_sluzbe(b, ctx):
    en = (ctx or {}).get("jezik") == "en"
    oz = ("Head", "Nurse in charge", "Phone", "Email") if en else ("Руководи", "Одговорна сестра или техничар", "Телефон", "Имејл")
    avatar = not b.get("bez_avatara")
    kart = []
    for x in b.get("stavke", []):
        red = [f'<div class="sluzba-glava">{ikona_odeljenja(x.get("ikona") or "")}<h3>{e(x["naziv"])}</h3></div>']
        dl = []
        if x.get("rukovodilac"):
            dl.append(f'<div><dt>{oz[0]}</dt><dd>{osoba_html(x["rukovodilac"], avatar)}</dd></div>')
        if x.get("sestra"):
            dl.append(f'<div><dt>{oz[1]}</dt><dd>{osoba_html(x["sestra"], avatar)}</dd></div>')
        if x.get("telefoni"):
            dl.append(f'<div><dt>{oz[2]}</dt><dd class="kontakt-red">{ikona("phone")}<span>{broj_html(x["telefoni"])}</span></dd></div>')
        if x.get("email"):
            dl.append(f'<div><dt>{oz[3]}</dt><dd class="kontakt-red">{ikona("mail")}<a href="mailto:{e(x["email"])}">{e(x["email"])}</a></dd></div>')
        if dl:
            red.append('<dl>' + "".join(dl) + '</dl>')
        if x.get("napomena"):
            red.append(f'<p>{bogat(x["napomena"])}</p>')
        kart.append('<li class="sluzba">' + "".join(red) + "</li>")
    return '<ul class="sluzbe">' + "".join(kart) + "</ul>"


def blok_brojke(b, _):
    return '<dl class="brojke">' + "".join(
        f'<div><dt>{e(x["opis"])}</dt><dd>{e(x["broj"])}</dd></div>' for x in b.get("stavke", [])) + "</dl>"


def blok_fajlovi(b, _):
    stavke = []
    for x in b.get("stavke", []):
        ext, vel = dok_podaci(x["link"])
        ext = ext or "ДОКУМЕНТ"
        napomene, attr = dok_dodatno(x["link"])
        info = ", ".join(y for y in (ext, vel, *napomene) if y)
        dat = f'<small>{e(x["opis"])}</small>' if x.get("opis") else ""
        stavke.append(f'<li class="doc">{ikona("doc")}<div><a {link_attr(x["link"])}{attr} data-dok>{e(x["naziv"])}'
                      f'<span class="sr-only"> ({info})</span></a>{dat}</div>'
                      f'<span class="doc-info" aria-hidden="true"><span class="badge badge-neutral">{e(ext)}</span>'
                      + (f'<span class="doc-vel">{e(vel)}</span>' if vel else "") + '</span></li>')
    return '<ul class="docs">' + "".join(stavke) + "</ul>"


def znak_slucaja(b):
    """Редни број случаја; са иконицом број иде као значка у углу (као код корака)."""
    if b.get("ikona") in ILUSTRACIJE:
        return (f'<span class="korak-ikona" aria-hidden="true">{ikona_odeljenja(b["ikona"])}'
                f'<span class="step mono">{e(b.get("broj"))}</span></span>')
    return f'<span class="step mono" aria-hidden="true">{e(b.get("broj"))}</span>'


def blok_slucaj(b, ctx):
    upoz = ""
    if b.get("upozorenje_naslov"):
        upoz = blok_upozorenje({"vrsta": b.get("upozorenje_vrsta") or "upozorenje", "naslov": b["upozorenje_naslov"], "tekst": b.get("upozorenje_tekst")}, ctx)
    return (f'<section class="sub-block case" id="{e(b["id"])}" aria-labelledby="h-{e(b["id"])}">'
            f'<div class="case-head{" case-head-ikona" if b.get("ikona") in ILUSTRACIJE else ""}">{znak_slucaja(b)}'
            f'<h2 id="h-{e(b["id"])}">{e(b["naslov"])}</h2></div>'
            f'<div class="body prose">{bogat(b.get("uvod"))}</div>{upoz}'
            + (f'<div class="body prose">{bogat(b["pre_stavki"])}</div>' if b.get("pre_stavki") else "")
            + blok_provera(b, ctx) + "</section>")


def blok_pitanja(b, _):
    """Питања и одговори: сваки одговор се отвара кликом (<details>), ради и без JavaScript-а."""
    stavke = "".join(
        f'<details class="pitanje"><summary>{e(x["pitanje"])}</summary><div class="prose">{bogat(x.get("odgovor"))}</div></details>'
        for x in b.get("stavke", []))
    return f'<div class="pitanja">{stavke}</div>'


def blok_baner(b, _):
    """Банер на дну странице: логотип (нпр. ORS), наднаслов, наслов, кратак текст и дугме ка спољном сајту."""
    i = e(b.get("id") or "baner")
    nad = f'<p class="eyebrow">{e(b["nadnaslov"])}</p>' if b.get("nadnaslov") else ""
    spoljni = (b.get("link") or "").startswith(("http", "ors:"))
    dugme = (f'<a class="btn btn-confirm" {link_attr(b["link"])}>{e(b.get("dugme_tekst") or "Сазнајте више")}'
             f'{ikona("external-link") if spoljni else ""}</a>' if b.get("link") else "")
    # логотип је украс (име удружења је већ у тексту), зато alt=""
    logo = (f'<div class="baner-logo"><img src="{e(b["logo"])}" alt="" width="144" height="39" loading="lazy" decoding="async"></div>'
            if b.get("logo") else "")
    return (f'<section class="sub-block baner{" s-logom" if logo else ""}" aria-labelledby="h-{i}">{logo}<div class="baner-tekst">{nad}'
            f'<h2 id="h-{i}">{bogat(b.get("naslov"))}</h2><div class="prose">{bogat(b.get("tekst"))}</div></div>{dugme}</section>')


def imena(tekst):
    """Иницијал и презиме се не раздвајају на крају реда („Н. Дамјанов”)."""
    return re.sub(r"(?<!\w)(\w\.) ", "\\1\u00a0", e(tekst))


def blok_program(b, ctx):
    """Програм скупа или курса: време, наслов и предавачи; паузе и председавајући као посебни редови."""
    en = (ctx or {}).get("jezik") == "en"
    redovi = []
    for x in b.get("stavke", []):
        vrsta = x.get("vrsta") or ""
        if vrsta == "sesija":
            redovi.append(f'<li class="program-sesija">{imena(x["naslov"])}</li>')
            continue
        vreme = (f'<span class="program-vreme mono">{e(x["vreme"])}</span>' if x.get("vreme")
                 else '<span class="program-vreme" aria-hidden="true"></span>')
        oznaka = (f'<span class="badge badge-info">{"Workshop" if en else "Радионица"}</span>' if vrsta == "radionica" else "")
        opis = f'<p>{imena(x["opis"])}</p>' if x.get("opis") else ""
        redovi.append(f'<li class="program-red{" program-pauza" if vrsta == "pauza" else ""}">{vreme}'
                      f'<div><strong>{e(x["naslov"])}</strong>{oznaka}{opis}</div></li>')
    return '<ol class="program">' + "".join(redovi) + "</ol>"


def blok_html(b, _):
    return bogat(b.get("kod"))



# ------------------------------------------------------------------ биолошки и циљани лекови (src/podaci/lekovi)
# Сваки лек је један JSON фајл; страница је lek-<slug>.html. Списак на „Биолошко лечење“ прави блок `lekovi`,
# а везе са болестима блок `lekovi_za_bolest` (на страници „Реуматске болести од А до Ш“).
LEK_GRUPE = {
    "tnf": ("Инхибитори TNF-α", "Блокирају фактор некрозе тумора алфа, главну беланчевину запаљења.", "stit"),
    "il6": ("Инхибитор интерлеукина 6", "Блокира рецептор за IL-6.", "stit"),
    "cd20": ("Лек против Б-лимфоцита (анти-CD20)", "Уклања Б-лимфоците који стварају антитела.", "stit"),
    "il17": ("Инхибитори интерлеукина 17", "Блокирају IL-17A, важан код спондилоартритиса и псоријазе.", "stit"),
    "il23": ("Инхибитор интерлеукина 23", "Блокира IL-23, важан код псоријазе и псоријазног артритиса.", "stit"),
    "jak": ("Циљани синтетски лекови: инхибитори JAK", "Таблете које коче Јанус киназе унутар ћелије. Нису биолошки лекови, али се уводе и прате на исти начин.", "lek"),
}
LEK_PRIMENA = {
    "injekcija": ("Инјекција под кожу", "spric"),
    "infuzija": ("Инфузија у дневној болници", "infuzija"),
    "infuzija-injekcija": ("Инфузија или инјекција под кожу", "infuzija"),
    "tableta": ("Таблета", "lek"),
}
BOLESTI_LEKOVA = {
    "ra": ("Реуматоидни артритис", "reumatske-bolesti.html#reumatoidni-artritis"),
    "as": ("Анкилозирајући спондилитис", "reumatske-bolesti.html#ankilozirajuci-spondilitis"),
    "psa": ("Псоријазни артритис", "reumatske-bolesti.html#psorijazni-artritis"),
    "jia": ("Јувенилни идиопатски артритис", "reumatske-bolesti.html#juvenilni-artritis"),
    "sjia": ("Системски облик јувенилног идиопатског артритиса", "reumatske-bolesti.html#juvenilni-artritis"),
    "still": ("Стилова болест одраслих", ""),
}


def ucitaj_lekove():
    fold = os.path.join(PODACI, "lekovi")
    if not os.path.isdir(fold):
        return []
    lekovi = []
    for ime in sorted(os.listdir(fold)):
        if ime.endswith(".json"):
            lek_ = ucitaj("lekovi", ime)
            lek_["slug"] = lek_.get("slug") or ime[:-5]
            lekovi.append(lek_)
    red = list(LEK_GRUPE)
    return sorted(lekovi, key=lambda x: (red.index(x["grupa"]) if x.get("grupa") in red else 99, x["naziv"]))


# лекови који имају своју страницу на сајту удружења ORS (lek-<slug>.html), за линк „Детаљно на сајту ORS“
ORS_LEKOVI = {"adalimumab", "etanercept", "infliksimab", "golimumab", "tocilizumab", "rituksimab", "sekukinumab",
              "iksekizumab", "tofacitinib", "baricitinib", "upadacitinib"}


def lek_link(lek_):
    return f'lek-{lek_["slug"]}.html'


def lek_kartice(lekovi):
    stavke = []
    for x in lekovi:
        primena = LEK_PRIMENA.get(x.get("primena"), ("", "lek"))
        imena = [i.strip() for i in (x.get("zasticena") or "").split(",") if i.strip()]
        opis = ", ".join(imena[:2]) + (" и други" if len(imena) > 2 else "")
        stavke.append({"naslov": x["naziv"], "opis": " · ".join(t for t in (opis, primena[0]) if t),
                       "link": lek_link(x), "ikona": primena[1]})
    return blok_kartice({"stavke": stavke}, None)


def blok_lekovi(b, _):
    lekovi = ucitaj_lekove()
    delovi = []
    for kljuc, (naziv, opis, ik) in LEK_GRUPE.items():
        grupa = [x for x in lekovi if x.get("grupa") == kljuc]
        if not grupa:
            continue
        delovi.append(f'<section class="lek-grupa" aria-labelledby="grupa-{kljuc}">'
                      + blok_naslov({"tekst": naziv, "nivo": "3", "id": f"grupa-{kljuc}"}, None)
                      + f'<p class="body lek-grupa-opis">{e(opis)}</p>' + lek_kartice(grupa) + "</section>")
    if b.get("po_bolestima", True):
        redovi = []
        for kljuc, (bolest, link) in BOLESTI_LEKOVA.items():
            za = [x for x in lekovi if any(y.get("bolest") == kljuc for y in x.get("bolesti", []))]
            if not za:
                continue
            ime = f'<a href="{e(link)}">{e(bolest)}</a>' if link else e(bolest)
            redovi.append(f'<tr><th scope="row">{ime}</th><td>'
                          + ", ".join(f'<a href="{lek_link(x)}">{e(x["naziv"])}</a>' for x in za) + "</td></tr>")
        if redovi:
            delovi.append(blok_naslov({"tekst": "Лекови по болестима", "nivo": "3", "id": "po-bolestima"}, None))
            delovi.append('<div class="tabela-omot"><table class="tabela lek-tabela"><caption class="sr-only">Лекови по болестима</caption>'
                          '<thead><tr><th scope="col">Болест</th><th scope="col">Лекови</th></tr></thead><tbody>'
                          + "".join(redovi) + "</tbody></table></div>")
    return "\n".join(delovi)


def blok_lekovi_za_bolest(b, _):
    kljuc = b.get("bolest")
    za = [x for x in ucitaj_lekove() if any(y.get("bolest") == kljuc for y in x.get("bolesti", []))]
    if not za:
        return ""
    return (f'<p class="body lekovi-za-bolest">{ikona_odeljenja("spric", "lekovi-ikona")}<span><strong>Биолошки и циљани лекови:</strong> '
            + ", ".join(f'<a href="{lek_link(x)}">{e(x["naziv"])}</a>' for x in za)
            + '. <a href="biolosko-lecenje.html#lekovi">О биолошком лечењу</a></span></p>')


def stranica_lek(x, lekovi):
    grupa = LEK_GRUPE.get(x.get("grupa"), ("", "", "lek"))
    primena = LEK_PRIMENA.get(x.get("primena"), ("", "lek"))
    bolesti = []
    for y in x.get("bolesti", []):
        naziv, link = BOLESTI_LEKOVA.get(y.get("bolest"), (y.get("bolest"), ""))
        bolesti.append({"tekst": f'<a href="{link}">{naziv}</a>' if link else naziv})
    podaci = [("Генеричко име", f'{e(x["naziv"])} <span lang="sr-Latn">({e(x.get("inn"))})</span>'),
              ("Заштићена имена у Србији", f'<span lang="sr-Latn">{e(x.get("zasticena"))}</span>'),
              ("Група", f'<a href="biolosko-lecenje.html#grupa-{e(x.get("grupa"))}">{e(grupa[0])}</a>'),
              ("Начин примене", e(primena[0])),
              ("На Институту", bogat((x.get("institut") or "").replace("треба потврдити.", "").rstrip(": ")
                                     + (' <span class="badge badge-warning">треба потврдити</span>' if "треба потврдити" in (x.get("institut") or "") else "")))]
    dl = '<dl class="lek-podaci">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in podaci if v) + "</dl>"
    # „Нацрт“ док лекар Института не означи „Прегледао лекар Института“ у CMS-у (поље provereno)
    blokovi = ([] if x.get("provereno") else [
        {"_block": "upozorenje", "vrsta": "upozorenje", "naslov": "",
         "tekst": "<strong>Нацрт: текст треба да прегледа лекар Института.</strong> Ово је општа информација за пацијенте, састављена из јавних извора. "
                  "Не замењује савет вашег реуматолога ни упутство које добијате уз лек."}]) + [
        {"_block": "html", "kod": dl},
        {"_block": "naslov", "tekst": "Када се примењује", "nivo": "2", "id": "indikacije", "u_sadrzaju": "Када се примењује", "ikona": "nalazi"},
        {"_block": "lista", "uvod": "Према Листи лекова Републичког фонда за здравствено осигурање (Листа Ц), за реуматолошке болести:", "stavke": bolesti},
        {"_block": "tekst", "sadrzaj": "<p>Лек се уводи када болест остаје активна упркос уобичајеним лековима, на предлог реуматолога и уз одобрење Комисије РФЗО. "
                                       "<a href=\"biolosko-lecenje.html#uvodjenje\">Како се уводи биолошка терапија</a>.</p>"},
        {"_block": "naslov", "tekst": "Како делује", "nivo": "2", "id": "kako-deluje", "u_sadrzaju": "Како делује", "ikona": grupa[2]},
        {"_block": "tekst", "sadrzaj": x.get("kako_deluje", "")},
        {"_block": "naslov", "tekst": "Како се прима", "nivo": "2", "id": "primena", "u_sadrzaju": "Како се прима", "ikona": primena[1]},
        {"_block": "tekst", "sadrzaj": x.get("nacin_primene", "") + "<p>Тачну дозу и размак између доза одређује ваш реуматолог.</p>"},
        {"_block": "naslov", "tekst": "Контроле", "nivo": "2", "id": "kontrole", "u_sadrzaju": "Контроле", "ikona": "pracenje"},
        {"_block": "tekst", "sadrzaj": x.get("kontrole", "")},
        {"_block": "naslov", "tekst": "Честа нежељена дејства", "nivo": "2", "id": "nezeljena-dejstva", "u_sadrzaju": "Нежељена дејства", "ikona": "beleska"},
        {"_block": "lista", "stavke": x.get("nezeljena", [])},
        {"_block": "tekst", "sadrzaj": "<p>Списак није потпун. Сва нежељена дејства су у упутству за пацијента које се налази у паковању лека. "
                                       "Нежељено дејство можете пријавити и сами, Агенцији за лекове и медицинска средства Србије (АЛИМС).</p>"},
        {"_block": "naslov", "tekst": "Инфекције и вакцине", "nivo": "2", "id": "infekcije", "u_sadrzaju": "Инфекције и вакцине", "ikona": "stit"},
        {"_block": "tekst", "sadrzaj": x.get("infekcije", "")},
    ]
    if x.get("napomene"):
        blokovi += [{"_block": "naslov", "tekst": "Трудноћа и друге напомене", "nivo": "2", "id": "napomene", "u_sadrzaju": "Напомене", "ikona": "srce"},
                    {"_block": "tekst", "sadrzaj": x["napomene"]}]
    blokovi.append({"_block": "upozorenje", "vrsta": "hitno", "naslov": "Одмах потражите помоћ",
                    "tekst": "ако после дозе отежано дишете, оток лица или грла, јак осип или вртоглавица: позовите 194 или идите у најближу хитну службу."})
    isti = [y for y in lekovi if y.get("grupa") == x.get("grupa") and y["slug"] != x["slug"]]
    bocno = [{"_block": "sadrzaj", "naslov": "На овој страници"},
             {"_block": "okvir", "naslov": "Сажетак карактеристика лека",
              "tekst": "Званично упутство за пацијента и сажетак карактеристика лека налазе се у регистру лекова АЛИМС. Потражите лек по заштићеном имену.",
              "dugme_tekst": "Регистар лекова АЛИМС", "dugme_link": x.get("alims") or "https://www.alims.gov.rs/humani-lekovi/pretrazivanje-humanih-lekova/"}]
    if isti:
        bocno.append({"_block": "okvir", "naslov": "Други лекови из исте групе",
                      "lista": [{"tekst": f'<a href="{lek_link(y)}">{y["naziv"]}</a>'} for y in isti],
                      "dugme_tekst": "Сви лекови", "dugme_link": "biolosko-lecenje.html#lekovi"})
    if x["slug"] in ORS_LEKOVI:
        bocno.append({"_block": "okvir", "naslov": "Детаљно на сајту ORS",
                      "tekst": "Удружење пацијената ORS објашњава лек једноставнијим језиком: савети за свакодневни живот, путовања, трудноћу.",
                      "dugme_tekst": "Лек на сајту ORS", "dugme_link": f'ors:lek-{x["slug"]}.html'})
    bocno += [{"_block": "okvir", "naslov": "Служба за биолошку терапију", "tekst": "Амбуланта 13, разговори са пацијентима од 12:00 до 14:00 часова.",
               "telefon": "011/3600-913"},
              {"_block": "okvir", "naslov": "Преузимање лека", "tekst": "Ко може да преузме терапију и шта треба донети.",
               "dugme_tekst": "Преузимање биолошке терапије", "dugme_link": "bioloska-terapija.html"}]
    s = {"naslov": x["naziv"], "nadnaslov": "Циљани синтетски лек" if x.get("grupa") == "jak" else "Биолошки лек", "putanja": "Биолошко лечење", "putanja_link": "biolosko-lecenje.html",
         "uvod": f'{x["naziv"]} ({x.get("zasticena")}): како делује, како се прима, контроле и шта треба да знате док га примате.',
         "opis": f'{x["naziv"]} ({x.get("zasticena")}) у лечењу реуматских болести: примена, контроле, нежељена дејства, вакцине.',
         "oznake": ([] if x.get("provereno") else [{"tekst": "Нацрт", "istaknuto": True}]) + [{"tekst": primena[0]}],
         "blokovi": blokovi, "bocno": bocno, "_izvor": f"src/podaci/lekovi/{x['slug']}.json"}
    return stranica_iz_blokova(f'lek-{x["slug"]}', s)


# ------------------------------------------------------------------ календар (kalendar.py)
DANAS = datetime.date.today()
DOGADJAJI = kalendar.ucitaj_dogadjaje(PODACI, DANAS, NACRT)
DOMEN = urllib.parse.urlparse(ADRESA).hostname or "reumatologija.org.rs"
KAL_ICS = "/kalendar.ics"          # стручни скупови
DANI_ICS = "/svetski-dani.ics"     # светски дани


def dogadjaj_ics(x):
    return f"/kalendar/{x['slug']}.ics"


def dogadjaj_adresa(x):
    return f"{cista_adresa('kalendar.html')}#skup-{x['slug']}"


def google_kalendar(x):
    """Линк „Додај у Google календар“: подаци одлазе Google-у тек кад посетилац кликне."""
    if kalendar.ima_vreme(x):
        h, m = kalendar._sat(x["vreme_od"])
        k = kalendar._sat(x.get("vreme_do")) or ((h + 1) % 24, m)
        d = x["pocetak"].strftime("%Y%m%d")
        datumi = f"{d}T{h:02d}{m:02d}00/{d}T{k[0]:02d}{k[1]:02d}00"
    else:
        datumi = f'{x["pocetak"]:%Y%m%d}/{x["kraj"] + datetime.timedelta(days=1):%Y%m%d}'
    q = {"action": "TEMPLATE", "text": x["naziv"], "dates": datumi, "ctz": "Europe/Belgrade",
         "details": "\n".join(y for y in (x.get("opis"), dogadjaj_adresa(x)) if y),
         "location": ", ".join(y for y in (x.get("mesto"), x.get("adresa")) if y)}
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(q)


def vest_postoji(slug):
    return bool(slug) and os.path.exists(os.path.join(PODACI, "vesti", f"{slug}.json"))


def kal_list(pocetak, kraj=None):
    """Плочица са датумом (као лист календара); за читаче екрана је датум у тексту поред."""
    kraj = kraj or pocetak
    if pocetak == kraj:
        dan, mesec = str(pocetak.day), kalendar.MESECI_KRATKO[pocetak.month - 1]
    elif pocetak.month == kraj.month:
        dan, mesec = f"{pocetak.day}–{kraj.day}", kalendar.MESECI_KRATKO[pocetak.month - 1]
    else:
        dan = f"{pocetak.day}–{kraj.day}"
        mesec = f"{kalendar.MESECI_KRATKO[pocetak.month - 1]}–{kalendar.MESECI_KRATKO[kraj.month - 1]}"
    return (f'<span class="kal-list" aria-hidden="true"><span class="kal-mesec">{mesec}</span>'
            f'<span class="kal-dan">{dan}</span><span class="kal-godina">{kraj.year}</span></span>')


def dogadjaj_ld(x):
    """schema.org Event за претраживаче и агенте."""
    d = {"@type": "Event", "@id": dogadjaj_adresa(x), "name": x["naziv"], "url": dogadjaj_adresa(x),
         "startDate": kalendar.iso_pocetak(x), "endDate": kalendar.iso_kraj(x),
         "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
         "eventStatus": "https://schema.org/EventCancelled" if x.get("otkazano") else "https://schema.org/EventScheduled",
         "organizer": {"@type": "Organization", "@id": ADRESA + "/#institut", "name": SAJT["naziv"], "url": ADRESA + "/"},
         "inLanguage": x.get("jezik") or "sr"}
    if x.get("opis"):
        d["description"] = x["opis"]
    if x.get("mesto") or x.get("adresa"):
        d["location"] = {"@type": "Place", "name": x.get("mesto") or x.get("adresa"),
                         "address": x.get("adresa") or x.get("mesto")}
    if x.get("za_koga"):
        d["audience"] = {"@type": "Audience", "audienceType": x["za_koga"]}
    return d


def dogadjaj_html(x, nivo=3):
    vrsta = kalendar.VRSTE_DOGADJAJA.get(x.get("vrsta"), "Скуп")
    znacke = f'<span class="badge badge-info">{e(vrsta)}</span>'
    if x.get("otkazano"):
        znacke += '<span class="badge badge-danger">Отказано</span>'
    elif not x["odrzano"] and x["pocetak"] <= DANAS:
        znacke += '<span class="badge badge-success">У току</span>'
    kada = (f'<time datetime="{x["pocetak"].isoformat()}">{e(kalendar.raspon_tekst(x, MESECI))}</time>'
            + (f', <span class="mono">{e(kalendar.vreme_tekst(x))}</span>' if kalendar.vreme_tekst(x) else ""))
    podaci = [("Када", kada)]
    mesto = ", ".join(y for y in (x.get("mesto"), x.get("adresa")) if y)
    if mesto:
        podaci.append(("Где", e(mesto)))
    if x.get("za_koga"):
        podaci.append(("За кога", e(x["za_koga"])))
    dl = "".join(f"<div><dt>{t}</dt><dd>{v}</dd></div>" for t, v in podaci)
    linkovi = []
    if x.get("prijava") and not x["odrzano"] and not x.get("otkazano"):
        linkovi.append(f'<a class="btn btn-confirm" {link_attr(x["prijava"])}>Пријава<span class="sr-only">: {e(x["naziv"])}</span></a>')
    if x.get("program"):
        linkovi.append(f'<a class="btn btn-default" {link_attr(x["program"])}>{ikona("doc")}Програм<span class="sr-only">: {e(x["naziv"])}</span></a>')
    if vest_postoji(x.get("vest")):
        linkovi.append(f'<a class="btn btn-default" href="vest-{e(x["vest"])}.html">{ikona("info")}'
                       f'{"Вест о скупу" if x["odrzano"] else "Опширније"}<span class="sr-only">: {e(x["naziv"])}</span></a>')
    if not x["odrzano"] and not x.get("otkazano"):
        linkovi.append(f'<a class="btn btn-default" href="{dogadjaj_ics(x)}" download>{ikona("calendar")}'
                       f'Додај у календар<span class="sr-only">: {e(x["naziv"])} (.ics)</span></a>')
        linkovi.append(f'<a class="btn btn-default" {link_attr(google_kalendar(x))}>Google календар'
                       f'<span class="sr-only">: {e(x["naziv"])}</span></a>')
    opis = f'<p class="dogadjaj-opis">{e(x["opis"])}</p>' if x.get("opis") else ""
    dugmad = f'<div class="dogadjaj-dugmad">{"".join(linkovi)}</div>' if linkovi else ""
    return (f'<li class="dogadjaj{" dogadjaj-odrzano" if x["odrzano"] else ""}" id="skup-{e(x["slug"])}">'
            f'{kal_list(x["pocetak"], x["kraj"])}<div class="dogadjaj-telo">'
            f'<div class="dogadjaj-znacke">{znacke}</div><h{nivo} class="dogadjaj-naslov">{e(x["naziv"])}</h{nivo}>'
            f'<dl class="dogadjaj-podaci">{dl}</dl>{opis}{dugmad}</div></li>')


def blok_dogadjaji(b, s):
    """Стручни скупови из „Календар › Скупови“: predstoji (најближи први) или odrzano (најновији први)."""
    odrzano = b.get("prikaz") == "odrzano"
    lista = [x for x in DOGADJAJI if x["odrzano"] == odrzano]
    if odrzano:
        lista = sorted(lista, key=lambda x: x["pocetak"], reverse=True)[: int(b.get("broj") or 10)]
    if s is not None:
        s.setdefault("_ld", []).extend(dogadjaj_ld(x) for x in lista)
    if not lista:
        prazno = b.get("prazno") or ("Још нема одржаних скупова." if odrzano else "Тренутно нема најављених скупова.")
        return f'<p class="kal-prazno">{bogat(prazno)}</p>'
    return f'<ul class="dogadjaji">{"".join(dogadjaj_html(x) for x in lista)}</ul>'


def blok_svetski_dani(b, _):
    """Светски дани: датум се рачуна за наредних 12 месеци, најближи први."""
    stavke = []
    for d in b.get("stavke", []):
        try:
            dan = kalendar.sledeci_datum(d, DANAS)
        except (KeyError, ValueError, TypeError):
            continue   # непотпун унос у CMS-у не сме да обори сајт
        stavke.append((dan, d))
    stavke.sort(key=lambda t: t[0])
    li = []
    for dan, d in stavke:
        razlika = (dan - DANAS).days
        kad = "данас" if razlika == 0 else ("сутра" if razlika == 1 else "")
        znacka = f'<span class="badge badge-success">{kad}</span>' if kad else ""
        naziv = (f'<a {link_attr(d["link"])}>{e(d["naziv"])}</a>' if d.get("link") else e(d["naziv"]))
        opis = f'<span class="svetski-dan-opis">{e(d["opis"])}</span>' if d.get("opis") else ""
        li.append(f'<li class="svetski-dan">{kal_list(dan)}<div><p class="svetski-dan-naziv">{naziv}{znacka}</p>'
                  f'<p class="svetski-dan-datum"><time datetime="{dan.isoformat()}">'
                  f'{kalendar.DANI_TEKST[dan.weekday()]}, {datum_tekst(dan.isoformat())}</time>'
                  f'<span class="svetski-dan-pravilo"> · сваке године: {e(kalendar.pravilo_tekst(d))}</span></p>{opis}</div></li>')
    return f'<ul class="svetski-dani">{"".join(li)}</ul>'


def pretplata_html(naslov="Календар у телефону"):
    """Бочни оквир: претплата на календар скупова и светских дана (.ics, webcal, Google)."""
    def red(put, tekst):
        webcal = "webcal://" + DOMEN + put
        google = "https://calendar.google.com/calendar/r?" + urllib.parse.urlencode({"cid": webcal})
        return (f'<li><strong>{tekst}</strong><span class="pretplata-linkovi">'
                f'<a href="{webcal}">Apple, Outlook<span class="sr-only">: {tekst}</span></a>'
                f'<a href="{e(google)}" rel="noopener">Google<span class="sr-only">: {tekst}</span></a>'
                f'<a href="{put}" download>.ics<span class="sr-only">: {tekst}</span></a></span></li>')
    return (f'<section class="side-card pretplata"><h2>{e(naslov)}</h2>'
            '<p>Претплатите се и нови скупови ће се сами појављивати у вашем календару.</p>'
            f'<ul class="pretplata-lista">{red(KAL_ICS, "Стручни скупови")}{red(DANI_ICS, "Светски дани")}</ul></section>')


def sledeci_dogadjaj():
    return next((x for x in DOGADJAJI if not x["odrzano"] and not x.get("otkazano")), None)


def sledeci_html():
    """Почетна: најближи стручни скуп, кратко, са линком на Календар."""
    x = sledeci_dogadjaj()
    if not x:
        return ""
    return (f'<a class="sledeci-skup" href="kalendar.html#skup-{e(x["slug"])}">{kal_list(x["pocetak"], x["kraj"])}'
            f'<span><span class="sledeci-skup-oznaka">Следећи стручни скуп</span><strong>{e(x["naziv"])}</strong>'
            f'<span>{e(kalendar.raspon_tekst(x, MESECI))}{", " + e(x["mesto"]) if x.get("mesto") else ""}</span></span>'
            f'{ikona("chevron-right", "icon chev")}</a>')


def ics_fajlovi():
    """kalendar.ics, svetski-dani.ics и по један .ics за сваки скуп који није прошао."""
    stamp = kalendar.stamp_sada()
    strana_kal = cista_adresa("kalendar.html")
    # скупови: и прошли (до годину дана уназад), да претплаћени календар не изгуби историју одједном
    granica = DANAS - datetime.timedelta(days=365)
    skupovi = [x for x in DOGADJAJI if x["kraj"] >= granica]
    zapisi("kalendar.ics", kalendar.ics(f"{SAJT['naziv']}: стручни скупови",
                                         "Курсеви, конгреси и стручни састанци Института за реуматологију.",
                                         [kalendar.vevent_dogadjaj(x, DOMEN, dogadjaj_adresa(x), stamp) for x in skupovi]))
    for x in DOGADJAJI:
        if not x["odrzano"]:
            zapisi(f"kalendar/{x['slug']}.ics", kalendar.ics(x["naziv"], SAJT["naziv"],
                                                             [kalendar.vevent_dogadjaj(x, DOMEN, dogadjaj_adresa(x), stamp)]))
    s = ucitaj("stranice", "kalendar.json")
    dani = [d for b in s["blokovi"] if b["_block"] == "svetski_dani" for d in b.get("stavke", [])]
    redovi = []
    for god in (DANAS.year, DANAS.year + 1):
        for d in dani:
            try:
                redovi.append(kalendar.vevent_dan(d, god, DOMEN, strana_kal + "#svetski-dani", stamp))
            except (KeyError, ValueError, TypeError):
                pass
    zapisi("svetski-dani.ics", kalendar.ics("Светски дани реуматских болести",
                                            "Светски дани посвећени реуматским болестима (Институт за реуматологију).",
                                            redovi, timezone=False))


BLOKOVI = {
    "naslov": blok_naslov, "tekst": blok_tekst, "ukratko": blok_ukratko, "napomena": blok_napomena,
    "upozorenje": blok_upozorenje, "provera": blok_provera, "lista": blok_lista, "koraci": blok_koraci,
    "kartice": blok_kartice, "telefoni": blok_telefoni, "sluzbe": blok_sluzbe, "brojke": blok_brojke,
    "fajlovi": blok_fajlovi, "slucaj": blok_slucaj, "pitanja": blok_pitanja, "html": blok_html, "baner": blok_baner,
    "program": blok_program, "lekovi": blok_lekovi, "lekovi_za_bolest": blok_lekovi_za_bolest,
    "dogadjaji": blok_dogadjaji, "svetski_dani": blok_svetski_dani,
}


def mapa_html(b):
    """Статичка мапа (alati/napravi-mapu.py) као линк ка Google мапама. Мапа је уграђена у страницу,
    без плочица са туђих сервера: Google добија податке тек кад посетилац сам кликне на линк."""
    put = os.path.join(STATIC, "img", "mapa-instituta.svg")
    if not os.path.exists(put):
        return f'<p><a {link_attr(b["mapa_link"])}>Отвори у Google мапама</a></p>'
    with open(put, encoding="utf-8") as f:
        svg = f.read().strip()
    opis = b.get("mapa_opis") or "Мапа околине Института"
    svg = svg.replace('aria-hidden="true"', f'role="img" aria-label="{e(opis)}"', 1)
    return (f'<div class="mapa"><a class="mapa-link" {link_attr(b["mapa_link"])}>{svg}'
            f'<span class="mapa-poziv">Отвори у Google мапама{ikona("external-link")}</span></a>'
            '<p class="mapa-izvor">Подаци: © <a href="https://www.openstreetmap.org/copyright" rel="noopener">'
            'сарадници OpenStreetMap-а</a></p></div>')


def okvir_bocno(b, sadrzaj_stavke):
    if b["_block"] == "sadrzaj":
        if not sadrzaj_stavke:
            return ""
        li = "".join(f'<li><a href="#{e(i)}">{e(t)}</a></li>' for i, t in sadrzaj_stavke)
        return (f'<nav class="side-card toc" aria-labelledby="toc-naslov"><h2 id="toc-naslov">{e(b.get("naslov") or "На овој страници")}</h2>'
                f'<ul>{li}</ul></nav>')
    if b["_block"] == "html":
        return bogat(b.get("kod"))
    if b["_block"] == "pretplata":
        return pretplata_html(b.get("naslov") or "Календар у телефону")
    delovi = [f'<h2>{e(b["naslov"])}</h2>']
    if b.get("tekst"):
        delovi.append(f'<p>{bogat(b["tekst"])}</p>')
    if b.get("lista"):
        delovi.append('<ul class="mini-check">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b["lista"]) + "</ul>")
    if b.get("mapa_link"):
        delovi.append(mapa_html(b))
    if b.get("telefon"):
        delovi.append(f'<p class="side-contact">{ikona("phone")}{broj_html(b["telefon"])}</p>')
    if b.get("email"):
        delovi.append(f'<p class="side-contact">{ikona("mail")}<a href="mailto:{e(b["email"])}">{e(b["email"])}</a></p>')
    if b.get("dugme_link"):
        delovi.append(f'<a class="btn btn-default" {link_attr(b["dugme_link"])}>{ikona("doc")}{e(b.get("dugme_tekst") or "Отвори")}</a>')
    # Подсетник само са списком понавља оно што је већ у тексту: на телефону се не приказује
    podsetnik = b.get("lista") and not any(b.get(k) for k in ("telefon", "email", "dugme_link"))
    return f'<section class="side-card{" side-podsetnik" if podsetnik else ""}">' + "".join(delovi) + "</section>"


def stranica_iz_blokova(ime, s):
    sadrzaj_stavke = [(b["id"], b["u_sadrzaju"]) for b in s["blokovi"] if b["_block"] == "naslov" and b.get("id") and b.get("u_sadrzaju")]
    telo = "\n".join(BLOKOVI[b["_block"]](b, s) for b in s["blokovi"] if b["_block"] in BLOKOVI)
    bocno = "\n".join(okvir_bocno(b, sadrzaj_stavke) for b in s.get("bocno", []))
    toc = next((b for b in s.get("bocno", []) if b["_block"] == "sadrzaj"), None)
    if toc and sadrzaj_stavke:
        li = "".join(f'<li><a href="#{e(i)}">{e(t)}</a></li>' for i, t in sadrzaj_stavke)
        naslov_toc = e(toc.get("naslov") or ("On this page" if s.get("jezik") == "en" else "На овој страници"))
        telo = (f'<details class="toc-mobilni"><summary>{ikona("chevron-down")}{naslov_toc}</summary>'
                f'<nav aria-label="{naslov_toc}"><ul>{li}</ul></nav></details>\n' + telo)
    oznake = "".join(
        (f'<li><span class="badge badge-info">{e(o["tekst"])}</span></li>' if o.get("istaknuto") else f'<li>{e(o["tekst"])}</li>')
        for o in s.get("oznake", []))
    foto = fotografija(s.get("slika")) if s.get("slika") else ""
    if s.get("putanja") and s["putanja"] != s["naslov"]:
        putanja = (f'<li><a {link_attr(s["putanja_link"])}>{e(s["putanja"])}</a></li>' if s.get("putanja_link")
                   else f'<li><span>{e(s["putanja"])}</span></li>')
    else:
        putanja = ""
    en = s.get("jezik") == "en"
    izmena = datum_izmene(s.get("_izvor") or f"src/podaci/stranice/{ime}.json")
    azurirano = (f'<p class="azurirano">{"Updated" if en else "Ажурирано"}: <time datetime="{izmena}">'
                 f'{datum_en(izmena) if en else datum_tekst(izmena)}</time></p>') if izmena else ""
    stampaj = (f'<button type="button" class="btn btn-default btn-stampa" data-stampaj hidden>{ikona("doc")}'
               f'{"Print" if en else "Одштампај упутство"}</button>') if s.get("stampa") else ""
    dno = f'<div class="page-head-dno">{azurirano}{stampaj}</div>' if azurirano or stampaj else ""
    glava = f'''<div class="page-head"><div class="wrap{" page-head-grid" if foto else ""}">
  <div class="page-head-text">
    <nav aria-label="{"Breadcrumb" if en else "Путања"}" class="crumbs"><ol><li><a href="index.html"{' lang="sr-Cyrl"' if en else ""}>Почетна</a></li>{putanja}<li><span aria-current="page">{e(s["naslov"])}</span></li></ol></nav>
    {f'<p class="eyebrow">{e(s["nadnaslov"])}</p>' if s.get("nadnaslov") else ""}
    <h1>{e(s["naslov"])}</h1>
    {f'<p class="lead">{e(s["uvod"])}</p>' if s.get("uvod") else ""}
    {f'<ul class="meta-row">{oznake}</ul>' if oznake else ""}
    {dno}
  </div>
  {foto}
</div></div>'''
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage"{' lang="en"' if en else ""}>
{glava}
<div class="wrap doc-layout">
  <div class="doc-main">
{telo}
  </div>
  <aside class="doc-side" data-lenis-prevent aria-label="{"More information" if en else "Додатне информације"}">
{bocno}
  </aside>
</div>
</main>'''
    og = f"img/foto/{s['slika']}.jpg" if s.get("slika") and os.path.exists(os.path.join(STATIC, f"img/foto/{s['slika']}.jpg")) else None
    put = ([(s["putanja"], cista_adresa(s["putanja_link"]) if s.get("putanja_link", "").endswith(".html") else None)]
           if s.get("putanja") and s["putanja"] != s["naslov"] else [])
    put = [(n, u) for n, u in put if u]
    return strana(s["naslov"], s.get("opis") or s.get("uvod", ""), main, ime + ".html", ime + ".html", og, put,
                  ld_dodatno=s.get("_ld"))


# ------------------------------------------------------------------ вести и обавештења
def ucitaj_vesti():
    fold = os.path.join(PODACI, "vesti")
    vesti = []
    danas = datetime.date.today().isoformat()
    for ime in sorted(os.listdir(fold)):
        if not ime.endswith(".json"):
            continue
        v = ucitaj("vesti", ime)
        v["slug"] = v.get("slug") or ime[:-5]
        if v.get("datum") and v["datum"] > danas and not NACRT:
            continue   # заказана објава
        # „Важи до”: после тог дана обавештење више није на почетној, а на страници Вести има ознаку „Истекло”.
        # Без тог поља, истакнуто обавештење са датумом скида се са почетне после ISTAKNUTO_DANA дана.
        if v.get("vazi_do"):
            v["isteklo"] = v["vazi_do"] < danas
        elif v.get("datum"):
            v["isteklo"] = False
            staro = (datetime.date.today() - datetime.date.fromisoformat(v["datum"])).days > ISTAKNUTO_DANA
            if staro:
                v["istaknuto"] = False
        if v.get("isteklo"):
            v["istaknuto"] = False
        vesti.append(v)
    # обавештења без датума (стална) иду на врх, остале по датуму, најновије прве
    vesti.sort(key=lambda v: (v.get("datum") == "", v.get("datum") or ""), reverse=True)
    return vesti


# врста вести: ознака, боја ознаке и тип банера кад је вест истакнута на почетној (исте боје као банери)
VRSTE = {
    "hitno": ("Хитно обавештење", "badge-danger", "hitno"),
    "upozorenje": ("Важно обавештење", "badge-warning", "upozorenje"),
    "info": ("Обавештење", "badge-info", "info"),
    "vest": ("Вест", "badge-success", "uspeh"),
    "oglas": ("Оглас", "badge-info", "info"),
}


def vest_kartica(v, nivo=3):
    oznaka, klasa, _ = VRSTE.get(v.get("vrsta"), VRSTE["info"])
    dat = f'<time datetime="{e(v["datum"])}">{datum_tekst(v["datum"])}</time>' if v.get("datum") else "<span>Стално обавештење</span>"
    return (f'<li class="vest"><div class="vest-meta"><span class="badge {klasa}">{oznaka}</span>{dat}</div>'
            f'<h{nivo}><a href="vest-{e(v["slug"])}.html">{e(v["naslov"])}</a></h{nivo}><p>{e(v.get("izvod"))}</p></li>')


VESTI_GRUPE = {"upozorenje": "obavestenja", "hitno": "obavestenja", "info": "obavestenja", "vest": "vesti", "oglas": "oglasi"}


def stranica_vesti(vesti):
    """Вести по годинама (стална обавештења прва), са филтером по врсти (site.js) и RSS-ом."""
    godine = {}
    for v in vesti:
        godine.setdefault(v["datum"][:4] if v.get("datum") else "", []).append(v)
    delovi = []
    for god, lista_v in godine.items():
        stavke = ""
        for v in lista_v:
            k = vest_kartica(v, 3).replace('<li class="vest">', f'<li class="vest" data-vrsta="{VESTI_GRUPE.get(v.get("vrsta"), "obavestenja")}">', 1)
            if v.get("isteklo"):
                k = k.replace("</div><h3", f'<span class="vest-isteklo">Истекло {datum_tekst(v["vazi_do"])}</span></div><h3', 1)
            stavke += k
        naslov = f"{god}." if god else "Стална обавештења"
        delovi.append(f'<section class="vesti-godina" aria-labelledby="g-{god or "stalno"}">'
                      f'<h2 id="g-{god or "stalno"}">{naslov}</h2><ul class="vesti">{stavke}</ul></section>')
    filter_ = ('<div class="vesti-filter" role="group" aria-label="Прикажи" hidden>'
               + "".join(f'<button type="button" class="btn btn-default" data-filter="{k}" aria-pressed="{"true" if k == "sve" else "false"}">{t}</button>'
                         for k, t in (("sve", "Све"), ("obavestenja", "Обавештења"), ("vesti", "Вести"), ("oglasi", "Огласи")))
               + '</div><p class="sr-only" aria-live="polite" data-filter-poruka></p>')
    lista = filter_ + "".join(delovi)
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage">
<div class="page-head"><div class="wrap"><div class="page-head-text">
  <nav aria-label="Путања" class="crumbs"><ol><li><a href="index.html">Почетна</a></li><li><span aria-current="page">Вести и обавештења</span></li></ol></nav>
  <p class="eyebrow">Институт</p>
  <h1>Вести и обавештења</h1>
  <p class="lead">Обавештења за пацијенте, вести о раду Института и огласи. Најновије је на врху.</p>
</div></div></div>
<div class="wrap doc-layout">
  <div class="doc-main vesti-strana">{lista}</div>
  <aside class="doc-side" data-lenis-prevent aria-label="Додатне информације">
    <section class="side-card"><h2>Пратите вести</h2>
      <p>Нова обавештења можете пратити у апликацији за RSS (нпр. Feedly или Inoreader), без посећивања сајта.</p>
      <a class="btn btn-default" href="/vesti.xml">{ikona("doc")}RSS вести</a></section>
    <section class="side-card"><h2>Питања о лечењу</h2>
      <p>Служба за пацијенте, радним данима од 10 до 12 часова.</p>
      <p class="side-contact">{ikona("mail")}<a href="mailto:{e(SAJT["pacijenti_email"])}">{e(SAJT["pacijenti_email"])}</a></p></section>
  </aside>
</div>
</main>'''
    return strana("Вести и обавештења", "Обавештења за пацијенте, вести и огласи Института за реуматологију.", main, "vesti.html", "vesti.html")


def stranica_vest(v):
    oznaka, klasa, _ = VRSTE.get(v.get("vrsta"), VRSTE["info"])
    dat = f'<li><time datetime="{e(v["datum"])}">{datum_tekst(v["datum"])}</time></li>' if v.get("datum") else ""
    link = f'<p><a class="btn btn-default" {link_attr(v["link"])}>{e(v.get("link_tekst") or "Опширније")}{ikona("chevron-right")}</a></p>' if v.get("link") else ""
    dok = blok_fajlovi({"stavke": v["dokumenti"]}, None) if v.get("dokumenti") else ""
    dok = f'<h2 class="blok-naslov nivo-2">Документи</h2>{dok}' if dok else ""
    skupovi = [x for x in DOGADJAJI if x.get("vest") == v["slug"]]
    kal = ""
    if skupovi:
        kal = ('<h2 class="blok-naslov nivo-2">У календару</h2><ul class="dogadjaji">'
               + "".join(dogadjaj_html(x) for x in skupovi) + '</ul>'
               '<p class="note">Сви скупови и светски дани: <a href="kalendar.html">Календар</a>.</p>')
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage">
<div class="page-head"><div class="wrap"><div class="page-head-text">
  <nav aria-label="Путања" class="crumbs"><ol><li><a href="index.html">Почетна</a></li><li><a href="vesti.html">Вести и обавештења</a></li><li><span aria-current="page">{e(v["naslov"])}</span></li></ol></nav>
  <h1>{e(v["naslov"])}</h1>
  <ul class="meta-row"><li><span class="badge {klasa}">{oznaka}</span></li>{dat}</ul>
</div></div></div>
<div class="wrap section-pad"><article class="clanak">
  <div class="body prose">{bogat(v.get("html"))}</div>
  {link}{dok}{kal}
</article></div>
</main>'''
    return strana(v["naslov"], v.get("izvod", ""), main, "vesti.html", f"vest-{v['slug']}.html",
                  putanja=[("Вести и обавештења", cista_adresa("vesti.html"))])


# ------------------------------------------------------------------ почетна
def jpeg_velicina(putanja):
    """Ширина и висина JPEG-а без спољних библиотека (из SOF заглавља)."""
    with open(putanja, "rb") as f:
        podaci = f.read()
    i = 2
    while i < len(podaci) - 9:
        if podaci[i] != 0xFF:
            i += 1
            continue
        oznaka = podaci[i + 1]
        if oznaka in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(podaci[i + 7:i + 9], "big"), int.from_bytes(podaci[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(podaci[i + 2:i + 4], "big")
    return 1200, 800


def foto_zgrade(p):
    """Фотографија зграде у заглављу почетне (поље foto у pocetna.json, путања у static/)."""
    fajl = p.get("foto")
    if not fajl or not os.path.exists(os.path.join(STATIC, fajl)):
        return ""
    sirina, visina = jpeg_velicina(os.path.join(STATIC, fajl))
    # 900 px: за телефоне (412 px × 1,75–2,6), да не преузимају 1240 px
    varijante = [(fajl, sirina)] + [(fajl[:-4] + f"-{w}.jpg", w) for w in (900, 1240)
                                    if os.path.exists(os.path.join(STATIC, fajl[:-4] + f"-{w}.jpg"))]
    return (f'<figure class="hero-foto">'
            f'{slika_picture(fajl, varijante, "(max-width: 960px) 100vw, 40vw", p.get("foto_alt") or "", sirina, visina)}</figure>')


def sekcija_udruzenje(u):
    """Секција о удружењу пацијената на почетној (ORS): опис, сарадња и хелпер на Институту."""
    if not u or not u.get("naslov"):
        return ""
    skr = f' <span class="udr-skr" lang="sr-Latn">({e(u["skraceno"])})</span>' if u.get("skraceno") else ""
    saradnja = "".join(f'<li>{bogat(x["tekst"])}</li>' for x in u.get("saradnja", []))
    tel = u.get("helper_telefon")
    helper = ""
    if u.get("helper_naslov"):
        red = [f'<h3>{e(u["helper_naslov"])}</h3><dl>']
        if u.get("helper_mesto"):
            red.append(f'<div class="contact-line">{ikona("location")}<dt>Где</dt><dd>{e(u["helper_mesto"])}</dd></div>')
        if u.get("helper_vreme"):
            red.append(f'<div class="contact-line">{ikona("clock")}<dt>Када</dt><dd>{e(u["helper_vreme"])}</dd></div>')
        if tel:
            red.append(f'<div class="contact-line">{ikona("phone")}<dt>Телефон</dt><dd><a class="mono" href="{tel_href(tel)}">{e(tel)}</a></dd></div>')
        red.append("</dl>")
        if u.get("helper_napomena"):
            red.append(f'<p class="note">{e(u["helper_napomena"])}</p>')
        helper = '<div class="udr-helper">' + "".join(red) + "</div>"
    dugme = (f'<a class="btn btn-default" {link_attr(u["link"])}>{e(u.get("link_tekst") or u["link"])}'
             f'<span class="sr-only"> (спољни сајт)</span>{ikona("chevron-right")}</a>') if u.get("link") else ""
    return f'''<section class="block udruzenje" aria-labelledby="udruzenje-naslov"><div class="wrap">
  <div class="udr-kartica">
    <div class="udr-tekst">
      <p class="eyebrow">{e(u.get("nadnaslov"))}</p>
      <h2 id="udruzenje-naslov">{e(u["naslov"])}{skr}</h2>
      <div class="prose">{bogat(u.get("tekst"))}</div>
      {f'<h3>{e(u["saradnja_naslov"])}</h3>' if u.get("saradnja_naslov") else ""}
      {f'<ul class="mini-check">{saradnja}</ul>' if saradnja else ""}
      {dugme}
    </div>
    {helper}
  </div>
</div></section>
'''


def pocetna(vesti):
    p = ucitaj("pocetna.json")
    s = SAJT
    zadaci = "".join(
        f'<li><a class="task" {link_attr(z["link"])}><span class="icon-tile">{ikona(z.get("ikona") or "info")}</span>'
        f'<span><strong>{e(z["naslov"])}</strong><span>{e(z["opis"])}</span></span></a></li>' for z in p["zadaci"])
    istaknute = [v for v in vesti if v.get("istaknuto")][:3]
    alerti = []
    for v in istaknute:
        tip = VRSTE.get(v.get("vrsta"), VRSTE["info"])[2]
        meta = (f'Важи од {datum_tekst(v["datum"])}' if tip in ("upozorenje", "hitno") and v.get("datum")
                else (datum_tekst(v["datum"]) if v.get("datum") else "Стално обавештење"))
        link = v.get("link") or f'vest-{v["slug"]}.html'
        alerti.append(baner(tip, v["naslov"], f'<span class="meta">{e(meta)}</span><p>{e(v.get("izvod"))}</p>'
                            f'<a {link_attr(link)}>{e(v.get("link_tekst") or "Опширније")}<span class="sr-only">: {e(v["naslov"])}</span></a>',
                            tag="article"))
    ostale = [v for v in vesti if not v.get("istaknuto")][:3]
    telefoni = blok_telefoni({"stavke": p["telefoni"]}, None)
    javnost = "".join(
        f'<li><a {link_attr(j["link"])}>{ikona_odeljenja(j.get("ikona") or "", "odeljenje-ikona javnost-ikona") or ikona("doc")}<span><strong>{e(j["naslov"])}</strong><small>{e(j["opis"])}</small></span>{ikona("chevron-right", "icon chev")}</a></li>'
        for j in p["javnost"])
    main = f'''<main id="sadrzaj" tabindex="-1">
<section class="hero" aria-labelledby="hero-naslov"><div class="wrap">
  <div>
    <p class="eyebrow">{e(p["nadnaslov"])}</p>
    <h1 id="hero-naslov">{e(p["naslov"])}</h1>
    <p class="lead">{e(p["uvod"])}</p>
    <ul class="tasks">{zadaci}</ul>
  </div>
  <div class="hero-strana">
  {foto_zgrade(p)}
  <section class="contact-card" aria-labelledby="kontakt-naslov">
    <div><h2 id="kontakt-naslov">{e(p["kontakt_naslov"])}</h2><p>{e(p["kontakt_tekst"])}</p></div>
    <dl>
      <div class="contact-line">{ikona("phone")}<dt>Телефон</dt><dd><a class="mono" href="{tel_href(s["pacijenti_telefon"])}">{e(s["pacijenti_telefon"])}</a></dd></div>
      <div class="contact-line">{ikona("clock")}<dt>Време позива</dt><dd><span class="mono">{e(s["pacijenti_vreme"])}</span> часова</dd></div>
      <div class="contact-line">{ikona("mail")}<dt>Имејл</dt><dd><a href="mailto:{e(s["pacijenti_email"])}">{e(s["pacijenti_email"])}</a></dd></div>
    </dl>
    <a class="btn btn-default" href="kontakt.html">Сви контакти</a>
  </section>
  </div>
</div></section>

<section class="block" aria-labelledby="obavestenja"><div class="wrap">
  <div class="section-head"><h2 id="obavestenja" class="s-ikonom">{ikona_odeljenja("megafon", "odeljenje-ikona naslov-ikona")}Обавештења</h2><a href="vesti.html">Сва обавештења{ikona("chevron-right")}</a></div>
  <div class="alerts">{"".join(alerti)}</div>
</div></section>

<section class="block" aria-label="Телефони и вести"><div class="wrap split">
  <div>
    <div class="section-head"><h2 id="telefoni" class="s-ikonom">{ikona_odeljenja("telefon", "odeljenje-ikona naslov-ikona")}Телефони служби</h2></div>
    {telefoni}
    <p class="note">Телефони одељења су на страници <a href="odeljenja-i-sluzbe.html">Одељења и службе</a>.</p>
  </div>
  <div>
    <div class="section-head"><h2 id="vesti-naslov" class="s-ikonom">{ikona_odeljenja("novine", "odeljenje-ikona naslov-ikona")}Вести и огласи</h2><a href="vesti.html">Све вести{ikona("chevron-right")}</a></div>
    <ul class="vesti vesti-kratko">{"".join(vest_kartica(v) for v in ostale)}</ul>
    {sledeci_html()}
  </div>
</div></section>

{sekcija_udruzenje(p.get("udruzenje"))}
<section class="block" aria-labelledby="javnost"><div class="wrap">
  <div class="section-head"><h2 id="javnost" class="s-ikonom">{ikona_odeljenja("zgrada", "odeljenje-ikona naslov-ikona")}Институт и јавност рада</h2></div>
  <ul class="grid-links">{javnost}</ul>
</div></section>
</main>'''
    return strana(s["naziv"], p["opis"], main, "index.html", "index.html")


# ------------------------------------------------------------------ наши лекари (скупља се са страница одељења)
def skupi_lekare():
    """Лекари са страница одељења: ставке списка испод наслова са сидром „lekari“ и руководиоци служби."""
    lekari = {}
    for ime in sorted(os.listdir(os.path.join(PODACI, "stranice"))):
        if not ime.endswith(".json"):
            continue
        s = ucitaj("stranice", ime)
        slug = ime[:-5]
        u_listi = False
        for b in s.get("blokovi", []):
            if b["_block"] == "naslov":
                u_listi = b.get("id") == "lekari"
            elif b["_block"] == "lista" and u_listi:
                for x in b.get("stavke", []):
                    t = re.sub(r"<[^>]+>", "", x["tekst"]).strip().rstrip(";.")
                    if re.search(r"(^|\s)[Дд]р\b", t):
                        ime_l = t.split(",")[0].strip()
                        lekari.setdefault(cisto_ime(ime_l), (ime_l, s["naslov"], slug, ""))
            elif b["_block"] == "sluzbe" and slug.startswith(("odeljenje-", "specijalisticke", "dnevna", "rehabilitacija", "radiologija", "nauka")):
                for x in b.get("stavke", []):
                    r = x.get("rukovodilac", "")
                    if re.search(r"(^|\s)[Дд]р\b", r):
                        ime_l, _, funkcija = r.partition(",")
                        lekari[cisto_ime(ime_l)] = (ime_l.strip(), s["naslov"], slug, (funkcija.strip() or "") + (", " + x["naziv"] if x["naziv"] != s["naslov"] else ""))
    return lekari


TITULE = ("др", "сци", "мед", "мр", "асист", "клин", "прим", "доц", "проф")


def cisto_ime(ime):
    """„Клин. асист. др Слађана Живојиновић“ -> „Слађана Живојиновић“ (за поређење и сортирање)."""
    return " ".join(r for r in ime.split() if r.rstrip(".").lower() not in TITULE)


def prezime(ime):
    return cisto_ime(ime).split(" ")[-1]


def ucitaj_profile():
    """Профили лекара (src/podaci/lekari-profili.json): звање, ужа област, амбуланте; кључ је име без титуле."""
    put = os.path.join(PODACI, "lekari-profili.json")
    if not os.path.exists(put):
        return {}
    return {cisto_ime(x["ime"]): x for x in ucitaj("lekari-profili.json").get("lekari", []) if x.get("ime")}


def profil_html(p):
    delovi = [f'<span class="lekar-profil">{e(p[k])}</span>' for k in ("zvanje", "oblast", "ambulante") if p.get(k)]
    return "".join(delovi)


def stranica_lekari():
    lekari = skupi_lekare()
    profili = ucitaj_profile()
    po_odeljenju = {}
    for ime, odeljenje, slug, funkcija in lekari.values():
        po_odeljenju.setdefault((odeljenje, slug), []).append((ime, funkcija))
    grupe = []
    opcije = ['<option value="">Сва одељења</option>']
    for i, ((odeljenje, slug), lista) in enumerate(sorted(po_odeljenju.items(), key=lambda k: k[0][1])):
        lista.sort(key=lambda x: (not x[1], prezime(x[0])))
        stavke = "".join(
            f'<li data-ime="{e(ime.lower())}">{ikona_odeljenja("lekar", "lekar-slika")}<span class="lekar-tekst"><span class="lekar-ime">{e(ime)}</span>'
            + (f'<span class="lekar-funkcija">{e(f.lstrip(", "))}</span>' if f else "")
            + profil_html(profili.get(cisto_ime(ime), {})) + "</span></li>"
            for ime, f in lista)
        grupe.append(f'<section class="lekari-grupa" data-odeljenje="{e(slug)}" aria-labelledby="lg-{i}">'
                     f'<h2 id="lg-{i}"><a href="{e(slug)}.html">{e(odeljenje)}</a></h2><ul class="lekari-lista">{stavke}</ul></section>')
        opcije.append(f'<option value="{e(slug)}">{e(odeljenje)}</option>')
    filter_html = (f'<form class="lekari-filter" role="search" aria-label="Претрага лекара" action="lekari.html" method="get" '
                   f'toolname="pretraziLekare" tooldescription="Проналази лекаре Института за реуматологију по имену или презимену и по одељењу. Враћа одељења са списком лекара и њиховим функцијама.">'
                   f'<div class="lekari-polje"><label for="lekar-ime">Име или презиме</label><input id="lekar-ime" name="ime" type="search" autocomplete="off" toolparamdescription="Име или презиме лекара (ћирилица или латиница, може и део имена). Празно: сви лекари."></div>'
                   f'<div class="lekari-polje"><label for="lekar-odeljenje">Одељење</label><select id="lekar-odeljenje" name="odeljenje" toolparamdescription="Одељење или служба. Празно: сва одељења.">{"".join(opcije)}</select></div>'
                   f'<p class="lekari-broj" aria-live="polite"></p></form>')
    s = {"naslov": "Наши лекари", "nadnaslov": "Институт", "putanja": "Одељења и службе", "putanja_link": "odeljenja-i-sluzbe.html",
         "uvod": f"Лекари Института по одељењима, са руководиоцима одељења и служби. Укупно {len(lekari)} лекара.",
         "opis": "Лекари Института за реуматологију по одељењима и службама.",
         "oznake": [{"tekst": "Подаци са страница одељења", "istaknuto": True}],
         "blokovi": [{"_block": "html", "kod": filter_html + "".join(grupe)},
                     {"_block": "napomena", "tekst": "Списак се прави сам са страница одељења: када се на страници одељења измени списак лекара, мења се и овде. Подаци су са старог сајта. Нацрт: треба потврдити са Институтом."}],
         "bocno": [{"_block": "okvir", "naslov": "Заказивање прегледа", "tekst": "Преглед код одређеног лекара договара се приликом заказивања.", "telefon": "011/3600-931"}]}
    return stranica_iz_blokova("lekari", s)


def stranica_404():
    main = '''<main id="sadrzaj" tabindex="-1" class="subpage">
<div class="page-head"><div class="wrap"><div class="page-head-text">
  <p class="eyebrow">Грешка 404</p>
  <h1>Страница није пронађена</h1>
  <p class="lead">Адреса је можда погрешно укуцана или је страница премештена. Почните од почетне странице или позовите главни шалтер.</p>
  <p><a class="btn btn-confirm" href="index.html">Почетна страница</a></p>
</div></div></div>
</main>'''
    return strana("Страница није пронађена", "Страница није пронађена.", main, "", "404.html")


# ------------------------------------------------------------------ латиница (dist/lat/, прави се из ћириличних страница)
CIR_LAT = dict(zip("абвгдђежзијклмнопрстћуфхцчш", "abvgdđežzijklmnoprstćufhcčš"))
CIR_LAT.update({"љ": "lj", "њ": "nj", "џ": "dž"})
CIR_LAT.update({k.upper(): v.capitalize() for k, v in list(CIR_LAT.items())})


def u_latinicu(tekst):
    out = []
    for i, c in enumerate(tekst):
        l = CIR_LAT.get(c)
        if l is None:
            out.append(c)
        elif len(l) == 2 and c.isupper():
            sledeci = tekst[i + 1] if i + 1 < len(tekst) else ""
            prethodni = tekst[i - 1] if i else ""
            out.append(l.upper() if (sledeci.isupper() or (not sledeci.isalpha() and prethodni.isupper())) else l)
        else:
            out.append(l)
    return "".join(out)


ATR_TEKST = re.compile(r'(\s(?:alt|aria-label|title|content|placeholder|data-ime|data-poruka)=")([^"]*)(")')
ATR_PUTANJA = re.compile(r'(\s(?:href|src|srcset)=")((?:css|js|img|fonts|dokumenti)/)')
NE_PRESLOVLJAVAJ = re.compile(r'<(\w+)\b[^>]*(?:\slang="(?:en|la)"|\sdata-notr)[^>]*>')
SAMOZATVARAJUCI = {"img", "br", "input", "meta", "link", "source", "use", "hr", "path", "circle", "rect"}


def strana_latinicom(h):
    alt = re.search(r"<!--alt-->.*?<!--/alt-->", h)
    alt = alt.group(0) if alt else ""
    delovi = re.split(r"(<[^>]+>)", h)
    stek = []          # отворени елементи у којима се текст не пресловљава
    u_skripti = False
    for i, d in enumerate(delovi):
        if not d:
            continue
        if d.startswith("<"):
            m = re.match(r"</?\s*([a-zA-Z0-9]+)", d)
            tag = m.group(1).lower() if m else ""
            if d.startswith("</"):
                if stek and stek[-1][0] == tag:
                    stek[-1][1] -= 1
                    if stek[-1][1] == 0:
                        stek.pop()
                if tag in ("script", "style"):
                    u_skripti = False
            else:
                if tag in ("script", "style"):
                    u_skripti = True
                samo = d.endswith("/>") or tag in SAMOZATVARAJUCI
                if stek and stek[-1][0] == tag and not samo:
                    stek[-1][1] += 1
                elif not samo and NE_PRESLOVLJAVAJ.match(d):
                    stek.append([tag, 1])
                if not stek:
                    d = ATR_TEKST.sub(lambda m: m.group(1) + u_latinicu(m.group(2)) + m.group(3), d)
                d = ATR_PUTANJA.sub(lambda m: m.group(1) + "../" + m.group(2), d)
                d = re.sub(r'(\ssrcset=")([^"]*)', lambda m: m.group(1) + re.sub(r'(,\s*)((?:img|css|js|fonts)/)', r'\1../\2', m.group(2)), d)
                d = d.replace('lang="sr-Cyrl"', 'lang="sr-Latn"')
            delovi[i] = d
        elif not stek and not u_skripti:
            delovi[i] = u_latinicu(d)
    h = "".join(delovi)
    # прекидач писма: на латиничној страници води назад на ћирилицу
    h = re.sub(r'<a class="pismo-link" data-notr href="lat/([^"]*)" lang="sr-Latn" hreflang="sr-Latn">Latinica</a>',
               r'<a class="pismo-link" data-notr href="../\1" lang="sr-Cyrl" hreflang="sr-Cyrl">Ћирилица</a>', h)
    h = h.replace(f'<link rel="canonical" href="{ADRESA}/', f'<link rel="canonical" href="{ADRESA}/lat/')
    h = h.replace(f'<meta property="og:url" content="{ADRESA}/', f'<meta property="og:url" content="{ADRESA}/lat/')
    h = re.sub(r'(<!--alt-->.*?<!--/alt-->)', lambda m: alt, h, count=1)   # hreflang остаје као на ћирилици
    h = re.sub(r'("@type":"WebPage","name":"[^"]*","url":")' + re.escape(ADRESA) + "/", r"\g<1>" + ADRESA + "/lat/", h)
    h = h.replace('"inLanguage":"sr-Cyrl"', '"inLanguage":"sr-Latn"')
    return h


def napravi_latinicu(strane):
    os.makedirs(os.path.join(DIST, "lat"), exist_ok=True)
    for ime in strane:
        with open(os.path.join(DIST, ime), encoding="utf-8") as f:
            h = f.read()
        with open(os.path.join(DIST, "lat", ime), "w", encoding="utf-8") as f:
            lat = strana_latinicom(h)
            if ime == "en.html":   # енглеска страница нема латиничну верзију: канонска остаје /en
                lat = lat.replace(f"{ADRESA}/lat/en", f"{ADRESA}/en")
            f.write(lat)


# ------------------------------------------------------------------ претрага (статички индекс, без спољних сервиса)
def stranica_pretraga():
    forma = ('<form class="pretraga-forma" role="search" action="pretraga.html" method="get" toolname="pretraziSajt" '
             'tooldescription="Претражује све странице сајта Института за реуматологију (пријем, одељења, лекари, лекови, контакт, вести, документи). Враћа до 10 страница са насловом, адресом и описом." toolautosubmit>'
             '<label for="pretraga-upit">Шта тражите?</label>'
             '<div class="pretraga-red"><input id="pretraga-upit" name="q" type="search" autocomplete="off" required '
             'toolparamdescription="Реч или појам за претрагу, ћирилицом или латиницом (нпр. биолошка терапија, упут, Радуновић)." '
             'placeholder="нпр. биолошка терапија, упут, Радуновић"><button class="btn btn-confirm" type="submit">Тражи</button></div></form>'
             '<p class="pretraga-status" aria-live="polite"></p><ol class="pretraga-rezultati"></ol>'
             '<noscript><p>Претрага ради уз укључен JavaScript. Без њега користите мени или <a href="index.html">почетну страницу</a>.</p></noscript>')
    s = {"naslov": "Претрага", "uvod": "Претражите све странице сајта. Можете писати ћирилицом или латиницом, са или без квачица.",
         "opis": "Претрага сајта Института за реуматологију.",
         "blokovi": [{"_block": "html", "kod": forma}],
         "bocno": [{"_block": "okvir", "naslov": "Не налазите шта тражите?", "tekst": "Позовите главни шалтер амбуланти.", "telefon": "011/3600-931"}]}
    return stranica_iz_blokova("pretraga", s)


def indeks_pretrage(strane):
    stavke = []
    for ime in strane:
        if ime in ("404.html", "pretraga.html"):
            continue
        with open(os.path.join(DIST, ime), encoding="utf-8") as f:
            h = f.read()
        naslov = re.sub(r"<[^>]+>", "", html.unescape(re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1))).strip()
        opis = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', h).group(1))
        telo = re.search(r"<main[^>]*>(.*)</main>", h, re.S).group(1)
        telo = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", " ", telo, flags=re.S)
        telo = re.sub(r"<[^>]+>", " ", telo)
        telo = re.sub(r"\s+", " ", html.unescape(telo)).strip()
        stavke.append({"u": ime, "t": naslov, "o": opis, "x": telo[:8000]})
    zapisi("pretraga.json", json.dumps(stavke, ensure_ascii=False, separators=(",", ":")))


# ------------------------------------------------------------------ RSS, manifest, преусмерења
def rss_datum(iso):
    d = datetime.datetime.fromisoformat(iso).replace(hour=8, tzinfo=datetime.timezone.utc)
    return d.strftime("%a, %d %b %Y %H:%M:%S +0000")


def rss(vesti):
    """RSS 2.0 за вести и обавештења (vesti.xml), најновије прве; стална обавештења без датума нису у фиду."""
    x = lambda t: html.escape(t or "", quote=False)
    stavke = ""
    for v in [v for v in vesti if v.get("datum")][:30]:
        url = cista_adresa(f"vest-{v['slug']}.html")
        oznaka = VRSTE.get(v.get("vrsta"), VRSTE["info"])[0]
        stavke += (f"<item><title>{x(v['naslov'])}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
                   f"<pubDate>{rss_datum(v['datum'])}</pubDate><category>{x(oznaka)}</category>"
                   f"<description>{x(v.get('izvod'))}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>{x(SAJT['naziv'])}: вести и обавештења</title><link>{ADRESA}/vesti</link>"
            f'<atom:link href="{ADRESA}/vesti.xml" rel="self" type="application/rss+xml"/>'
            "<description>Обавештења за пацијенте, вести и огласи Института за реуматологију у Београду.</description>"
            f"<language>sr</language>{stavke}</channel></rss>\n")


def manifest():
    """Иконица и назив кад се сајт дода на почетни екран телефона."""
    return json.dumps({
        "name": SAJT["naziv"], "short_name": "Реуматологија", "lang": "sr-Cyrl", "start_url": "/", "scope": "/",
        "display": "browser", "background_color": "#FFFFFF", "theme_color": "#B5010C",
        "icons": [{"src": "/img/ikonica-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/img/ikonica-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/img/ikonica-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
                  {"src": "/img/logo.svg", "sizes": "any", "type": "image/svg+xml"}],
    }, ensure_ascii=False, indent=1) + "\n"


def preusmerenja():
    """Cloudflare _redirects: старе адресе WordPress сајта (src/podaci/preusmerenja.json) → нове странице,
    да линкови са Google-а, из обележивача и са других сајтова раде и после преласка на нови сајт.
    Ћириличне адресе се пишу у три облика: како их шаље прегледач (%D0…), како их је писао WordPress (%d0…) и декодиране."""
    p = ucitaj("preusmerenja.json")
    redovi = []
    vidjeno = set()
    for stara, nova in p["stranice"].items():
        cilj = "/" + nova   # нова адреса без .html, нпр. o-institutu или prijem-i-zakazivanje#posete
        putanja = stara.strip("/")
        if putanja == nova.split("#")[0]:
            continue   # иста адреса на новом сајту (нпр. kontakt): преусмерење би ишло у круг
        kodirano = urllib.parse.quote(putanja)
        oblici = {putanja, kodirano, re.sub(r"%[0-9A-F]{2}", lambda m: m.group(0).lower(), kodirano)}
        for o in sorted(oblici):
            for kraj in ("/", ""):
                izvor = f"/{o}{kraj}"
                if izvor not in vidjeno:
                    vidjeno.add(izvor)
                    redovi.append(f"{izvor} {cilj} 301")
    # правила са * (динамичка, Cloudflare их прима највише 100) морају бити после сталних адреса:
    # чим се појави прво динамичко, Cloudflare и сва следећа рачуна као динамичка
    redovi += [f"{r['stara']} {r['nova']} 301" for r in sorted(p.get("sablon", []), key=lambda r: "*" in r["stara"])]
    return "# Прави build.py из src/podaci/preusmerenja.json\n" + "\n".join(redovi) + "\n"


# ------------------------------------------------------------------ сајт
def zapisi(ime, sadrzaj):
    os.makedirs(os.path.dirname(os.path.join(DIST, ime)), exist_ok=True)
    with open(os.path.join(DIST, ime), "w", encoding="utf-8") as f:
        f.write(sadrzaj)


ZAGLAVLJA = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()
  X-Frame-Options: DENY
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: default-src 'self'; script-src 'self' 'sha256-{hes}'; style-src 'self'; font-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'
/css/*
  Cache-Control: public, max-age=31536000, immutable
/js/*
  Cache-Control: public, max-age=31536000, immutable
/img/*
  Cache-Control: public, max-age=604800
/fonts/*
  Cache-Control: public, max-age=31536000, immutable
/llms.txt
  Content-Type: text/plain; charset=utf-8
  Access-Control-Allow-Origin: *
/llms-full.txt
  Content-Type: text/plain; charset=utf-8
  Access-Control-Allow-Origin: *
/*.md
  Content-Type: text/markdown; charset=utf-8
  Access-Control-Allow-Origin: *
/.well-known/*
  Access-Control-Allow-Origin: *
/pretraga.json
  Access-Control-Allow-Origin: *
/*.ics
  Content-Type: text/calendar; charset=utf-8
  Cache-Control: public, max-age=3600
  Access-Control-Allow-Origin: *
"""


def main():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    zapisi("css/sajt.css", SAJT_CSS)
    vesti = ucitaj_vesti()
    strane = ["index.html", "vesti.html", "404.html"]
    zapisi("index.html", pocetna(vesti))
    zapisi("vesti.html", stranica_vesti(vesti))
    zapisi("404.html", stranica_404())
    zapisi("lekari.html", stranica_lekari())
    strane.append("lekari.html")
    for v in vesti:
        zapisi(f"vest-{v['slug']}.html", stranica_vest(v))
        strane.append(f"vest-{v['slug']}.html")
    for ime in sorted(os.listdir(os.path.join(PODACI, "stranice"))):
        if ime.endswith(".json"):
            slug = ime[:-5]
            zapisi(slug + ".html", stranica_iz_blokova(slug, ucitaj("stranice", ime)))
            strane.append(slug + ".html")

    lekovi = ucitaj_lekove()
    for x in lekovi:
        zapisi(lek_link(x), stranica_lek(x, lekovi))
        strane.append(lek_link(x))

    zapisi("recnik.html", stranica_iz_blokova("recnik", recnik.blokovi_stranice(RECNIK)))
    strane.append("recnik.html")

    zapisi("pretraga.html", stranica_pretraga())
    strane.append("pretraga.html")
    if not INDEKSIRAJ:
        # радни списак за Институт (pregled.py): само на пробним адресама, ван претраге, мапе сајта и латинице
        zapisi("pregled-nacrta.html", stranica_iz_blokova("pregled-nacrta", pregled.html_stranice(*pregled.skupi(PODACI, KOREN), e)))
    indeks_pretrage(strane)
    napravi_latinicu(strane)
    if not INDEKSIRAJ:
        napravi_latinicu(["pregled-nacrta.html"])
    # фајлови за AI агенте: Markdown странице, llms.txt, llms-full.txt, ARD манифест (agenti.py)
    agenti.napravi(DIST, SAJT, ADRESA, strane, probna=not INDEKSIRAJ,
                   izmena=datum_izmene("src/podaci"))

    zapisi("vesti.xml", rss(vesti))
    ics_fajlovi()
    zapisi("manifest.webmanifest", manifest())
    zapisi("_redirects", preusmerenja())

    import base64, hashlib
    skripta = prikaz.GLAVA_SKRIPTA
    hes = base64.b64encode(hashlib.sha256(skripta.encode()).digest()).decode()
    zaglavlja = ZAGLAVLJA.replace("{hes}", hes)
    if ANALITIKA:   # site.js учитава скрипту Cloudflare Web Analytics, која шаље мерење на cloudflareinsights.com
        zaglavlja = zaglavlja.replace("'sha256-" + hes + "';", "'sha256-" + hes + "' https://static.cloudflareinsights.com; "
                                      "connect-src 'self' https://cloudflareinsights.com;", 1)
    if not INDEKSIRAJ:   # и за PDF и друге фајлове, где нема <meta name="robots">
        zaglavlja = zaglavlja.replace("/*\n", "/*\n  X-Robots-Tag: noindex\n", 1)
    if INDEKSIRAJ:   # Markdown копије страница су за агенте; у претрази треба да буду HTML странице
        zaglavlja += "/*.md\n  X-Robots-Tag: noindex\n"
    zapisi("_headers", zaglavlja)
    if not INDEKSIRAJ:
        # пузање је дозвољено да би Google видео noindex и избацио адресе које је већ индексирао
        zapisi("robots.txt", "# Пробна адреса: странице имају noindex (прави сајт је reumatologija.org.rs)\nUser-agent: *\nAllow: /\n")
    else:
        zapisi("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {ADRESA}/sitemap.xml\n")
    url = ""
    for s_ in strane:
        if s_ == "404.html":
            continue
        cir, lat = cista_adresa(s_), cista_adresa(s_, "lat/")
        alt = (f'<xhtml:link rel="alternate" hreflang="sr-Cyrl" href="{cir}"/>'
               f'<xhtml:link rel="alternate" hreflang="sr-Latn" href="{lat}"/>')
        for loc in ((cir,) if s_ == "en.html" else (cir, lat)):
            url += f"<url><loc>{loc}</loc>{'' if s_ == 'en.html' else alt}</url>"
    zapisi("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{url}</urlset>\n')
    print(f"Готово: {len(strane)} страница у dist/")


if __name__ == "__main__":
    main()
