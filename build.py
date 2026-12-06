#!/usr/bin/env python3
"""Прави сајт Института за реуматологију у фолдер dist/.

Садржај је у src/podaci/ (JSON фајлови које уређује Pages CMS), изглед у static/css/style.css.
Покретање: python3 build.py   (потребан је само Python 3, без додатних библиотека)
"""
import datetime
import html
import json
import os
import re
import shutil
import sys

KOREN = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(KOREN, "src")
PODACI = os.path.join(SRC, "podaci")
STATIC = os.path.join(KOREN, "static")
DIST = os.path.join(KOREN, "dist")

# Адреса сајта (за sitemap.xml и канонске линкове). Мења се кад сајт добије прави домен.
ADRESA = os.environ.get("SAJT_ADRESA", "https://reumatologija.stefanbaleksic.com").rstrip("/")
NACRT = os.environ.get("NACRT") == "1"   # пробна адреса: без индексирања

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
    return str(tekst or "")


def datum_tekst(iso):
    if not iso:
        return ""
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}. {MESECI[d.month - 1]} {d.year}."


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
    srcset = ""
    if os.path.exists(os.path.join(STATIC, f"img/foto/{ime}-640.jpg")):
        srcset = f' srcset="img/foto/{ime}-640.jpg 640w, {fajl} 1200w" sizes="(max-width: 960px) 100vw, 45vw"'
    return (f'<figure class="{klasa}"><img src="{fajl}"{srcset} alt="{e(s["alt"])}" width="{sirina}" '
            f'height="{visina}" decoding="async">{potpis}</figure>')


# ------------------------------------------------------------------ заглавље и подножје
SAJT = ucitaj("sajt.json")


def link_attr(link):
    spoljni = link.startswith("http")
    return f'href="{e(link)}"' + (' rel="noopener"' if spoljni else "")


def zaglavlje(aktivno):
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
    return f'''<a class="skip" href="#sadrzaj">Пређи на садржај</a>
<aside class="utility" aria-label="Брзи контакт"><div class="wrap">
  <ul>
    <li>{ikona("phone")}Главни шалтер <a class="mono" href="{tel_href(tel)}">{e(tel)}</a></li>
    <li>{ikona("mail")}<a href="mailto:{e(s["pacijenti_email"])}">{e(s["pacijenti_email"])}</a></li>
    <li><a href="en.html" lang="en" hreflang="en">English</a></li>
  </ul>
  <p class="utility-adresa">{ikona("location")}{e(s["adresa"])}</p>
</div></aside>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html" aria-label="{e(s["naziv"])}, почетна страница">
    <svg viewBox="0 0 1064 1121" aria-hidden="true" focusable="false"><use href="#logo"/></svg>
    <span class="brand-name"><strong>{e(s["naziv"])}</strong><span>{e(s["mesto"])}</span></span>
  </a>
  <button class="btn btn-default nav-toggle" type="button" aria-controls="glavna-navigacija" aria-expanded="false">{ikona("menu")}<span>Мени</span></button>
  <nav class="nav" id="glavna-navigacija" aria-label="Главна навигација"><ul>{"".join(stavke)}</ul></nav>
  <a class="btn btn-confirm nav-cta" {link_attr(s["istaknuto_dugme"]["link"])}>{e(s["istaknuto_dugme"]["tekst"])}</a>
</div></header>'''


def podnozje():
    s = SAJT
    kolone = "".join(
        f'<nav aria-labelledby="f-{i}"><h2 id="f-{i}">{e(k["naslov"])}</h2><ul>'
        + "".join(f'<li><a {link_attr(x["link"])}>{e(x["naziv"])}</a></li>' for x in k["stavke"])
        + "</ul></nav>" for i, k in enumerate(s["podnozje"]))
    godina = datetime.date.today().year
    return f'''<footer class="site-footer"><div class="wrap">
  <div>
    <a class="brand" href="index.html" aria-label="{e(s["naziv"])}, почетна страница">
      <svg viewBox="0 0 1064 1121" aria-hidden="true" focusable="false"><use href="#logo"/></svg>
      <span class="brand-name"><strong>{e(s["naziv"])}</strong><span>{e(s["mesto"])}</span></span>
    </a>
    <address>
      <span>{e(s["adresa"])}</span>
      <span>Главни шалтер: <a class="mono" href="{tel_href(s["glavni_salter"])}">{e(s["glavni_salter"])}</a></span>
      <a href="mailto:{e(s["pacijenti_email"])}">{e(s["pacijenti_email"])}</a>
    </address>
  </div>
  {kolone}
</div>
<div class="footer-bottom"><div class="wrap">
  <span>© {godina} {e(s["naziv"])}</span>
  <a href="#vrh">Назад на врх</a>
</div></div>
</footer>'''


def strana(naslov, opis, sadrzaj, aktivno, putanja_fajla):
    pun_naslov = naslov if aktivno == "index.html" else f"{naslov} · {SAJT['naziv']}"
    robots = '<meta name="robots" content="noindex">\n' if NACRT else ""
    kanonski = ADRESA + "/" + ("" if putanja_fajla == "index.html" else putanja_fajla)
    return f'''<!doctype html>
<html lang="sr-Cyrl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(pun_naslov)}</title>
<meta name="description" content="{e(opis)}">
{robots}<link rel="canonical" href="{e(kanonski)}">
<meta property="og:title" content="{e(naslov)}">
<meta property="og:description" content="{e(opis)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#B5010C">
<link rel="icon" href="img/logo.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap">
<link rel="stylesheet" href="css/style.css">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<div id="vrh"></div>
{svg_defs()}
{zaglavlje(aktivno)}
{sadrzaj}
{podnozje()}
<script src="js/site.js" defer></script>
</body>
</html>
'''


# ------------------------------------------------------------------ блокови страница
def blok_naslov(b, _):
    nivo = "3" if str(b.get("nivo")) == "3" else "2"
    idattr = f' id="{e(b["id"])}"' if b.get("id") else ""
    return f'<h{nivo} class="blok-naslov nivo-{nivo}"{idattr}>{e(b["tekst"])}</h{nivo}>'


def blok_tekst(b, _):
    return f'<div class="body prose">{bogat(b.get("sadrzaj"))}</div>'


def blok_ukratko(b, _):
    return f'<p class="ukratko">{bogat(b.get("tekst"))}</p>'


def blok_napomena(b, _):
    return f'<p class="signature">{bogat(b.get("tekst"))}</p>'


def blok_upozorenje(b, _):
    upoz = b.get("vrsta") == "upozorenje"
    klasa, ik, uloga = ("alert-warning", "warning", "Упозорење") if upoz else ("alert-info", "info", "Информација")
    naslov = f'<h3>{e(b["naslov"])}</h3>' if b.get("naslov") else ""
    return (f'<div class="alert {klasa}">{ikona(ik, "icon alert-icon")}<div><span class="sr-only">{uloga}: </span>'
            f'{naslov}<p>{bogat(b.get("tekst"))}</p></div></div>')


def blok_provera(b, _):
    return '<ul class="checklist">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b.get("stavke", [])) + "</ul>"


def blok_lista(b, _):
    uvod = f'<p class="body">{bogat(b["uvod"])}</p>' if b.get("uvod") else ""
    klasa = "legal" if b.get("sitna") else "lista"
    return uvod + f'<ul class="{klasa}">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b.get("stavke", [])) + "</ul>"


def blok_koraci(b, _):
    vrem = b.get("vremenska")
    stavke = "".join(
        f'<li><span class="{"godina" if vrem else "step mono"}" aria-hidden="{"false" if vrem else "true"}">'
        f'{e(x["naslov"]) if vrem else i}</span><div>'
        + ("" if vrem else f'<h3>{e(x["naslov"])}</h3>')
        + f'<p>{bogat(x.get("tekst"))}</p></div></li>'
        for i, x in enumerate(b.get("stavke", []), 1))
    return f'<ol class="{"timeline" if vrem else "koraci"}">{stavke}</ol>'


def blok_kartice(b, _):
    num = b.get("numerisane")
    stavke = []
    for i, x in enumerate(b.get("stavke", []), 1):
        znak = f'<span class="step mono" aria-hidden="true">{i}</span>' if num else ""
        unutra = f'{znak}<span><strong>{e(x["naslov"])}</strong><small>{e(x.get("opis"))}</small></span>'
        if x.get("link"):
            stavke.append(f'<li><a {link_attr(x["link"])}>{unutra}</a></li>')
        else:
            stavke.append(f'<li><div class="kartica">{unutra}</div></li>')
    return f'<ul class="who{" who-tri" if len(stavke) % 3 == 0 else ""}">' + "".join(stavke) + "</ul>"


def broj_html(broj):
    """Телефон као линк (ако личи на број), у моно фонту."""
    delovi = re.split(r"(\s·\s)", broj)
    out = []
    for d in delovi:
        if d.strip() == "·":
            out.append(d)
            continue
        m = re.search(r"(0\d{1,3}[/ ]?\d{3,4}[- ]?\d{2,4}(?:[- ]\d{2,4})?)", d)
        if m and not re.search(r"\d:\d", d):
            pre, br, posle = d[:m.start()], m.group(1), d[m.end():]
            out.append(f'{e(pre)}<a class="mono" href="{tel_href(br)}">{e(br)}</a>{e(posle)}')
        else:
            out.append(f'<span class="mono">{e(d)}</span>')
    return "".join(out)


def blok_telefoni(b, _):
    naslov = f'<h3 class="blok-naslov nivo-3">{e(b["naslov"])}</h3>' if b.get("naslov") else ""
    redovi = "".join(f'<div class="dir-red"><dt>{e(x["naziv"])}</dt><dd class="num">{broj_html(x["broj"])}</dd></div>'
                     for x in b.get("stavke", []))
    return f'{naslov}<dl class="directory">{redovi}</dl>'


def blok_sluzbe(b, _):
    kart = []
    for x in b.get("stavke", []):
        red = [f'<h3>{e(x["naziv"])}</h3>']
        dl = []
        if x.get("rukovodilac"):
            dl.append(f'<div><dt>Руководи</dt><dd>{e(x["rukovodilac"])}</dd></div>')
        if x.get("sestra"):
            dl.append(f'<div><dt>Одговорна сестра или техничар</dt><dd>{e(x["sestra"])}</dd></div>')
        if x.get("telefoni"):
            dl.append(f'<div><dt>Телефон</dt><dd>{broj_html(x["telefoni"])}</dd></div>')
        if x.get("email"):
            dl.append(f'<div><dt>Имејл</dt><dd><a href="mailto:{e(x["email"])}">{e(x["email"])}</a></dd></div>')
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
        ext = x["link"].rsplit(".", 1)[-1].upper() if "." in x["link"][-6:] else "ДОКУМЕНТ"
        dat = f'<small>{e(x["opis"])}</small>' if x.get("opis") else ""
        stavke.append(f'<li class="doc">{ikona("doc")}<div><a {link_attr(x["link"])}>{e(x["naziv"])}'
                      f'<span class="sr-only"> ({ext})</span></a>{dat}</div>'
                      f'<span class="badge badge-neutral" aria-hidden="true">{ext}</span></li>')
    return '<ul class="docs">' + "".join(stavke) + "</ul>"


def blok_slucaj(b, ctx):
    upoz = ""
    if b.get("upozorenje_naslov"):
        upoz = blok_upozorenje({"vrsta": "upozorenje", "naslov": b["upozorenje_naslov"], "tekst": b.get("upozorenje_tekst")}, ctx)
    return (f'<section class="sub-block case" id="{e(b["id"])}" aria-labelledby="h-{e(b["id"])}">'
            f'<div class="case-head"><span class="step mono" aria-hidden="true">{e(b.get("broj"))}</span>'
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


def blok_html(b, _):
    return bogat(b.get("kod"))


BLOKOVI = {
    "naslov": blok_naslov, "tekst": blok_tekst, "ukratko": blok_ukratko, "napomena": blok_napomena,
    "upozorenje": blok_upozorenje, "provera": blok_provera, "lista": blok_lista, "koraci": blok_koraci,
    "kartice": blok_kartice, "telefoni": blok_telefoni, "sluzbe": blok_sluzbe, "brojke": blok_brojke,
    "fajlovi": blok_fajlovi, "slucaj": blok_slucaj, "pitanja": blok_pitanja, "html": blok_html,
}


def okvir_bocno(b, sadrzaj_stavke):
    if b["_block"] == "sadrzaj":
        if not sadrzaj_stavke:
            return ""
        li = "".join(f'<li><a href="#{e(i)}">{e(t)}</a></li>' for i, t in sadrzaj_stavke)
        return (f'<nav class="side-card toc" aria-labelledby="toc-naslov"><h2 id="toc-naslov">{e(b.get("naslov") or "На овој страници")}</h2>'
                f'<ul>{li}</ul></nav>')
    if b["_block"] == "html":
        return bogat(b.get("kod"))
    delovi = [f'<h2>{e(b["naslov"])}</h2>']
    if b.get("tekst"):
        delovi.append(f'<p>{bogat(b["tekst"])}</p>')
    if b.get("lista"):
        delovi.append('<ul class="mini-check">' + "".join(f'<li>{bogat(x["tekst"])}</li>' for x in b["lista"]) + "</ul>")
    if b.get("telefon"):
        delovi.append(f'<p class="side-contact">{ikona("phone")}{broj_html(b["telefon"])}</p>')
    if b.get("email"):
        delovi.append(f'<p class="side-contact">{ikona("mail")}<a href="mailto:{e(b["email"])}">{e(b["email"])}</a></p>')
    if b.get("dugme_link"):
        delovi.append(f'<a class="btn btn-default" {link_attr(b["dugme_link"])}>{ikona("doc")}{e(b.get("dugme_tekst") or "Отвори")}</a>')
    return '<section class="side-card">' + "".join(delovi) + "</section>"


def stranica_iz_blokova(ime, s):
    sadrzaj_stavke = [(b["id"], b["u_sadrzaju"]) for b in s["blokovi"] if b["_block"] == "naslov" and b.get("id") and b.get("u_sadrzaju")]
    telo = "\n".join(BLOKOVI[b["_block"]](b, s) for b in s["blokovi"] if b["_block"] in BLOKOVI)
    bocno = "\n".join(okvir_bocno(b, sadrzaj_stavke) for b in s.get("bocno", []))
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
    glava = f'''<div class="page-head"><div class="wrap{" page-head-grid" if foto else ""}">
  <div class="page-head-text">
    <nav aria-label="{"Breadcrumb" if en else "Путања"}" class="crumbs"><ol><li><a href="index.html"{' lang="sr-Cyrl"' if en else ""}>Почетна</a></li>{putanja}<li><span aria-current="page">{e(s["naslov"])}</span></li></ol></nav>
    {f'<p class="eyebrow">{e(s["nadnaslov"])}</p>' if s.get("nadnaslov") else ""}
    <h1>{e(s["naslov"])}</h1>
    {f'<p class="lead">{e(s["uvod"])}</p>' if s.get("uvod") else ""}
    {f'<ul class="meta-row">{oznake}</ul>' if oznake else ""}
  </div>
  {foto}
</div></div>'''
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage"{' lang="en"' if en else ""}>
{glava}
<div class="wrap doc-layout">
  <div class="doc-main">
{telo}
  </div>
  <aside class="doc-side" aria-label="{"More information" if en else "Додатне информације"}">
{bocno}
  </aside>
</div>
</main>'''
    return strana(s["naslov"], s.get("opis") or s.get("uvod", ""), main, ime + ".html", ime + ".html")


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
        vesti.append(v)
    # обавештења без датума (стална) иду на врх, остале по датуму, најновије прве
    vesti.sort(key=lambda v: (v.get("datum") == "", v.get("datum") or ""), reverse=True)
    return vesti


VRSTE = {
    "upozorenje": ("Важно обавештење", "badge-danger"),
    "info": ("Обавештење", "badge-info"),
    "vest": ("Вест", "badge-success"),
    "oglas": ("Оглас", "badge-neutral"),
}


def vest_kartica(v, nivo=3):
    oznaka, klasa = VRSTE.get(v.get("vrsta"), VRSTE["info"])
    dat = f'<time datetime="{e(v["datum"])}">{datum_tekst(v["datum"])}</time>' if v.get("datum") else "<span>Стално обавештење</span>"
    return (f'<li class="vest"><div class="vest-meta"><span class="badge {klasa}">{oznaka}</span>{dat}</div>'
            f'<h{nivo}><a href="vest-{e(v["slug"])}.html">{e(v["naslov"])}</a></h{nivo}><p>{e(v.get("izvod"))}</p></li>')


def stranica_vesti(vesti):
    lista = "".join(vest_kartica(v, 2) for v in vesti)
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage">
<div class="page-head"><div class="wrap"><div class="page-head-text">
  <nav aria-label="Путања" class="crumbs"><ol><li><a href="index.html">Почетна</a></li><li><span aria-current="page">Вести и обавештења</span></li></ol></nav>
  <p class="eyebrow">Институт</p>
  <h1>Вести и обавештења</h1>
  <p class="lead">Обавештења за пацијенте, вести о раду Института и огласи. Најновије је на врху.</p>
</div></div></div>
<div class="wrap section-pad"><ul class="vesti">{lista}</ul></div>
</main>'''
    return strana("Вести и обавештења", "Обавештења за пацијенте, вести и огласи Института за реуматологију.", main, "vesti.html", "vesti.html")


def stranica_vest(v):
    oznaka, klasa = VRSTE.get(v.get("vrsta"), VRSTE["info"])
    dat = f'<li><time datetime="{e(v["datum"])}">{datum_tekst(v["datum"])}</time></li>' if v.get("datum") else ""
    link = f'<p><a class="btn btn-default" {link_attr(v["link"])}>{e(v.get("link_tekst") or "Опширније")}{ikona("chevron-right")}</a></p>' if v.get("link") else ""
    dok = blok_fajlovi({"stavke": v["dokumenti"]}, None) if v.get("dokumenti") else ""
    dok = f'<h2 class="blok-naslov nivo-2">Документи</h2>{dok}' if dok else ""
    main = f'''<main id="sadrzaj" tabindex="-1" class="subpage">
<div class="page-head"><div class="wrap"><div class="page-head-text">
  <nav aria-label="Путања" class="crumbs"><ol><li><a href="index.html">Почетна</a></li><li><a href="vesti.html">Вести и обавештења</a></li><li><span aria-current="page">{e(v["naslov"])}</span></li></ol></nav>
  <h1>{e(v["naslov"])}</h1>
  <ul class="meta-row"><li><span class="badge {klasa}">{oznaka}</span></li>{dat}</ul>
</div></div></div>
<div class="wrap section-pad"><article class="clanak">
  <div class="body prose">{bogat(v.get("html"))}</div>
  {link}{dok}
</article></div>
</main>'''
    return strana(v["naslov"], v.get("izvod", ""), main, "vesti.html", f"vest-{v['slug']}.html")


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
    vece = fajl[:-4] + "-1240.jpg"
    srcset = (f' srcset="{fajl} {sirina}w, {vece} 1240w" sizes="(max-width: 960px) 100vw, 40vw"'
              if os.path.exists(os.path.join(STATIC, vece)) else "")
    return (f'<figure class="hero-foto"><img src="{fajl}"{srcset} alt="{e(p.get("foto_alt") or "")}" '
            f'width="{sirina}" height="{visina}" fetchpriority="high"></figure>')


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
        upoz = v.get("vrsta") == "upozorenje"
        meta = f'Важи од {datum_tekst(v["datum"])}' if upoz and v.get("datum") else (datum_tekst(v["datum"]) if v.get("datum") else "Стално обавештење")
        link = v.get("link") or f'vest-{v["slug"]}.html'
        alerti.append(
            f'<article class="alert {"alert-warning" if upoz else "alert-info"}">{ikona("warning" if upoz else "info", "icon alert-icon")}'
            f'<div><h3>{e(v["naslov"])}</h3><span class="meta">{e(meta)}</span><p>{e(v.get("izvod"))}</p>'
            f'<a {link_attr(link)}>{e(v.get("link_tekst") or "Опширније")}<span class="sr-only">: {e(v["naslov"])}</span></a></div></article>')
    ostale = [v for v in vesti if not v.get("istaknuto")][:3]
    telefoni = blok_telefoni({"stavke": p["telefoni"]}, None)
    javnost = "".join(
        f'<li><a {link_attr(j["link"])}>{ikona("doc")}<span><strong>{e(j["naslov"])}</strong><small>{e(j["opis"])}</small></span>{ikona("chevron-right", "icon chev")}</a></li>'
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
  <div class="section-head"><h2 id="obavestenja">Обавештења</h2><a href="vesti.html">Сва обавештења{ikona("chevron-right")}</a></div>
  <div class="alerts">{"".join(alerti)}</div>
</div></section>

<section class="block" aria-label="Телефони и вести"><div class="wrap split">
  <div>
    <div class="section-head"><h2 id="telefoni">Телефони служби</h2></div>
    {telefoni}
    <p class="note">Телефони одељења су на страници <a href="odeljenja-i-sluzbe.html">Одељења и службе</a>.</p>
  </div>
  <div>
    <div class="section-head"><h2 id="vesti-naslov">Вести и огласи</h2><a href="vesti.html">Све вести{ikona("chevron-right")}</a></div>
    <ul class="vesti vesti-kratko">{"".join(vest_kartica(v) for v in ostale)}</ul>
  </div>
</div></section>

{sekcija_udruzenje(p.get("udruzenje"))}
<section class="block" aria-labelledby="javnost"><div class="wrap">
  <div class="section-head"><h2 id="javnost">Институт и јавност рада</h2></div>
  <ul class="grid-links">{javnost}</ul>
</div></section>
</main>'''
    return strana(s["naziv"], p["opis"], main, "index.html", "index.html")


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


# ------------------------------------------------------------------ сајт
def zapisi(ime, sadrzaj):
    with open(os.path.join(DIST, ime), "w", encoding="utf-8") as f:
        f.write(sadrzaj)


ZAGLAVLJA = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()
  X-Frame-Options: DENY
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: default-src 'self'; script-src 'self' 'sha256-{hes}'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'
/css/*
  Cache-Control: public, max-age=86400
/img/*
  Cache-Control: public, max-age=604800
"""


def main():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    vesti = ucitaj_vesti()
    strane = ["index.html", "vesti.html", "404.html"]
    zapisi("index.html", pocetna(vesti))
    zapisi("vesti.html", stranica_vesti(vesti))
    zapisi("404.html", stranica_404())
    for v in vesti:
        zapisi(f"vest-{v['slug']}.html", stranica_vest(v))
        strane.append(f"vest-{v['slug']}.html")
    for ime in sorted(os.listdir(os.path.join(PODACI, "stranice"))):
        if ime.endswith(".json"):
            slug = ime[:-5]
            zapisi(slug + ".html", stranica_iz_blokova(slug, ucitaj("stranice", ime)))
            strane.append(slug + ".html")

    import base64, hashlib
    skripta = "document.documentElement.classList.add('js')"
    hes = base64.b64encode(hashlib.sha256(skripta.encode()).digest()).decode()
    zapisi("_headers", ZAGLAVLJA.replace("{hes}", hes))
    if NACRT:
        zapisi("robots.txt", "User-agent: *\nDisallow: /\n")
    else:
        zapisi("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {ADRESA}/sitemap.xml\n")
    url = "".join(f"<url><loc>{ADRESA}/{'' if s == 'index.html' else s}</loc></url>" for s in strane if s != "404.html")
    zapisi("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{url}</urlset>\n')
    print(f"Готово: {len(strane)} страница у dist/")


if __name__ == "__main__":
    main()
