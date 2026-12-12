"""Речник медицинских појмова (src/podaci/recnik.json).

1. Страница recnik.html: сви појмови по азбуци, сваки са сидром (#id).
2. На осталим страницама прво појављивање сваког појма у главном садржају постаје линк ка речнику
   (<a class="pojam" data-pojam="id">). Без JavaScript-а то је обичан линк; уз JavaScript (static/js/site.js)
   постаје дугме које отвара кратко објашњење одмах испод речи. Текст објашњења је у <template id="pojam-...">
   на крају странице, па га читач екрана не чита два пута.
3. Објашњења која није прегледао лекар Института (provereno: false) носе ознаку „Нацрт”.

Облици речи („oblici” у JSON-у): одвојени зарезом, * замењује наставак (нпр. „ултразвук*” хвата и „ултразвука”).
"""
import html
import json
import os
import re

AZBUKA = "абвгдђежзијклљмнњопрстћуфхцчџш"
# у овим елементима се појмови не означавају (наслови, линкови, дугмад, мени, код...)
PRESKOCI = {"a", "h1", "h2", "h3", "h4", "h5", "h6", "button", "label", "summary", "script", "style", "code", "pre",
            "dfn", "abbr", "nav", "select", "option", "textarea", "time", "svg", "template", "figcaption", "th", "dt"}
SAMOZATVARAJUCI = {"img", "br", "input", "meta", "link", "source", "use", "hr", "path", "circle", "rect", "wbr", "col"}
STRANE_BEZ_POJMOVA = ("en.html", "recnik.html", "404.html", "pretraga.html")


def e(t):
    return html.escape(t or "", quote=True)


def ucitaj(podaci):
    put = os.path.join(podaci, "recnik.json")
    if not os.path.exists(put):
        return {"naslov": "Речник појмова", "uvod": "", "pojmovi": []}
    with open(put, encoding="utf-8") as f:
        r = json.load(f)
    for p in r["pojmovi"]:
        oblici = [o.strip() for o in p.get("oblici", "").split(",") if o.strip()] or [p["pojam"]]
        # дужи облици прво („биолошки лек” пре „биолошки”); * = било који наставак речи
        delovi = []
        for o in sorted(oblici, key=len, reverse=True):
            d = r"\s+".join(re.escape(rec).replace(r"\*", r"\w*") for rec in o.split())
            delovi.append(f"(?-i:{d})" if o == o.upper() else d)   # скраћенице (ANA, CRP) само великим словима
        p["_re"] = re.compile(r"(?<![\w-])(?:" + "|".join(delovi) + r")(?![\w-])", re.IGNORECASE)
    return r


def kljuc(t):
    """Српски азбучни ред; латинички називи (ANA, CRP, JAK) иду на крај."""
    t = t.lower()
    return [AZBUKA.index(c) if c in AZBUKA else 100 + ord(c) for c in t]


def oznaci(main, recnik, putanja_fajla):
    """Прво појављивање сваког појма у <main> постаје линк ка речнику. Враћа (html, [id употребљених појмова])."""
    if putanja_fajla in STRANE_BEZ_POJMOVA or putanja_fajla.startswith("arhiva-") or not recnik["pojmovi"]:
        return main, []
    pojmovi = recnik["pojmovi"]
    upotrebljeni = []
    delovi = re.split(r"(<[^>]+>|<!--.*?-->)", main, flags=re.S)
    stek = []    # отворени елементи у којима се не означава: [tag, дубина]
    u_main = False
    for i, d in enumerate(delovi):
        if not d:
            continue
        if d.startswith("<"):
            if d.startswith("<!--"):
                continue
            m = re.match(r"</?\s*([a-zA-Z0-9]+)", d)
            tag = m.group(1).lower() if m else ""
            if tag == "main":
                u_main = not d.startswith("</")
                continue
            if d.startswith("</"):
                if stek and stek[-1][0] == tag:
                    stek[-1][1] -= 1
                    if stek[-1][1] == 0:
                        stek.pop()
            elif not (d.endswith("/>") or tag in SAMOZATVARAJUCI):
                if stek and stek[-1][0] == tag:
                    stek[-1][1] += 1
                elif tag in PRESKOCI or re.search(r'\s(?:lang="(?:en|la)"|data-notr|aria-hidden="true"|hidden)\b', d) \
                        or re.search(r'\sclass="[^"]*\b(?:crumbs|toc-mobilni|meta-row|page-head-dno|sr-only)\b', d):
                    stek.append([tag, 1])
            continue
        if stek or not u_main or not d.strip():
            continue
        # текстуални део: тражи најраније појављивање неког још неупотребљеног појма, понавља до краја текста
        izlaz, ostatak = "", d
        while True:
            najbolji = None
            for p in pojmovi:
                if p["id"] in upotrebljeni:
                    continue
                mm = p["_re"].search(ostatak)
                if mm and (najbolji is None or mm.start() < najbolji[1].start()):
                    najbolji = (p, mm)
            if not najbolji:
                break
            p, mm = najbolji
            upotrebljeni.append(p["id"])
            izlaz += (ostatak[:mm.start()] + f'<a class="pojam" href="recnik.html#{p["id"]}" data-pojam="{p["id"]}">'
                      f'{mm.group(0)}</a>')
            ostatak = ostatak[mm.end():]
        delovi[i] = izlaz + ostatak
    return "".join(delovi), upotrebljeni


def _nacrt(p):
    if p.get("provereno"):
        return ""
    return '<span class="pojam-nacrt">Нацрт<span class="sr-only">: објашњење још није прегледао лекар Института</span></span>'


def sabloni(recnik, upotrebljeni):
    """<template> са објашњењем за сваки појам на страници (JavaScript их приказује испод речи)."""
    po_id = {p["id"]: p for p in recnik["pojmovi"]}
    out = []
    for i in upotrebljeni:
        p = po_id[i]
        vise = f' <a href="{e(p["vise"])}">Опширније</a>' if p.get("vise") else ""
        out.append(f'<template id="pojam-{i}"><strong class="pojam-ime">{e(p["pojam"])}</strong> {_nacrt(p)}'
                   f'<span class="pojam-tekst">{e(p["objasnjenje"])}</span>'
                   f'<span class="pojam-linkovi">{vise} <a href="recnik.html#{i}">Речник појмова</a></span></template>')
    return "".join(out)


def blokovi_stranice(recnik):
    """Садржај странице recnik.html као блокови (build.py, stranica_iz_blokova)."""
    pojmovi = sorted(recnik["pojmovi"], key=lambda p: kljuc(p["pojam"]))
    grupe = {}
    for p in pojmovi:
        c = p["pojam"][0].upper()
        slovo = c if c.lower() in AZBUKA else "A–Z"
        grupe.setdefault(slovo, []).append(p)
    sid = {k: ("lat" if k == "A–Z" else str(AZBUKA.index(k.lower()) + 1)) for k in grupe}   # ASCII сидра (иста на ћирилици и латиници)
    slova = "".join(f'<li><a href="#slovo-{sid[k]}" aria-label="Појмови на слово {k}">{k}</a></li>' if k != "A–Z"
                    else '<li><a href="#slovo-lat" aria-label="Скраћенице латиницом" data-notr>A–Z</a></li>' for k in grupe)
    tela = []
    for k, ps in grupe.items():
        stavke = "".join(
            f'<div class="recnik-stavka" id="{p["id"]}"><dt><dfn>{e(p["pojam"])}</dfn> {_nacrt(p)}</dt>'
            f'<dd>{e(p["objasnjenje"])}' + (f' <a href="{e(p["vise"])}">Опширније</a>' if p.get("vise") else "") + '</dd></div>'
            for p in ps)
        naslov = '<span data-notr>A–Z</span> (скраћенице)' if k == "A–Z" else k
        tela.append(f'<h2 class="recnik-slovo" id="slovo-{sid[k]}">{naslov}</h2><dl class="recnik">{stavke}</dl>')
    kod = (f'<nav class="recnik-slova" aria-label="Слова у речнику"><ul>{slova}</ul></nav>' + "".join(tela))
    nepregledano = any(not p.get("provereno") for p in pojmovi)
    blokovi = []
    if nepregledano:
        blokovi.append({"_block": "upozorenje", "vrsta": "upozorenje", "naslov": "",
                        "tekst": "<strong>Нацрт.</strong> Објашњења са ознаком „Нацрт” треба да прегледа и одобри лекар Института. "
                                 "Ово су опште информације и не замењују разговор са вашим лекаром."})
    blokovi.append({"_block": "tekst", "sadrzaj": "<p>Ове речи су на страницама сајта истакнуте тачкастом линијом. "
                                                  "Кликните на реч да бисте видели објашњење одмах испод ње. "
                                                  "У панелу „Приказ и приступачност” можете укључити да сва објашњења буду стално отворена.</p>"})
    blokovi.append({"_block": "html", "kod": kod})
    return {"naslov": recnik.get("naslov") or "Речник појмова", "nadnaslov": "За пацијенте", "putanja": "За пацијенте",
            "uvod": recnik.get("uvod", ""), "opis": "Објашњења медицинских појмова са сајта Института за реуматологију, једноставним језиком.",
            "blokovi": blokovi, "_izvor": "src/podaci/recnik.json"}
