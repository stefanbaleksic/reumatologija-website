"""Страница „Преглед нацрта“ (pregled-nacrta.html): сва места на сајту која треба да прегледа и потврди Институт.

Списак се прави сам при сваком прављењу сајта, из JSON фајлова у src/podaci:
  - цела страница је нацрт ако има ознаку „Нацрт“ или општи банер „Нацрт: …“ на врху;
  - појединачно место је сваки пасус, ставка или банер са „треба потврдити“ или „Нацрт“.
Кад уредник у CMS-у уклони ознаку и банер (или „треба потврдити“), место нестаје са списка.

Страница постоји само на пробној адреси (noindex), није у претрази, мапи сајта ни у латиници.
Одговори лекара (тачно / треба исправити / напомена) чувају се у прегледачу (localStorage) и
преузимају се као текстуални извештај (static/js/site.js, „Преглед нацрта“).
"""
import hashlib
import html
import json
import os
import re

ZNAK = re.compile(r"[Тт]реба потврдити|Нацрт|прегледа лекар|одобри лекар|[Пп]одаци недостају")
# општи банер на врху странице: значи да је цела страница нацрт
OPSTI = re.compile(r"Текст је састављен|Подаци означени са|[Тт]екст треба да прегледа лекар|Нацрт текста треба")
LEKAR = re.compile(r"прегледа лекар|одобри лекар|прегледа и одобри лекар")
# странице са медицинским садржајем: увек их прегледа лекар, без обзира на текст банера
MEDICINSKE = {"biolosko-lecenje", "deca-i-roditelji", "kada-hitno", "reumatske-bolesti", "rehabilitacija",
              "za-lekare", "priprema-za-pregled"}
DELOVI = re.compile(r"</p>|</li>|<br\s*/?>|</h\d>", re.I)


def _cist(t):
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"(Нацрт:\s*)?[Тт]реба потврдити( са Институтом)?( пре објаве)?[.:]?", "", t)
    t = re.sub(r"^\s*Нацрт:?\s*", "", t)
    t = re.sub(r"\s+([.,])", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip(" :;,")
    if re.search(r"Да ли [^.?]*$", t):
        t += "?"
    return t


def _isecak(t, duzina=320):
    """Само пасус или ставка у којој је ознака, не цео текст блока."""
    delovi = [d for d in DELOVI.split(t) if ZNAK.search(d)] or [t]
    s = " … ".join(c for c in (_cist(d) for d in delovi) if c)
    return s if len(s) <= duzina else s[:duzina].rsplit(" ", 1)[0] + " …"


def _niske(o, put=()):
    if isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith("_"):
                yield from _niske(v, put + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _niske(v, put + (str(i),))
    elif isinstance(o, str):
        yield put, o


def oznake_cms(koren):
    """Путања JSON фајла → назив у бочном менију CMS-а (из .pages.yml, без YAML библиотеке)."""
    nazivi, labele, ime_grupe = {}, {}, {}
    with open(os.path.join(koren, ".pages.yml"), encoding="utf-8") as f:
        redovi = f.read().split("\n")
    pocetak = next(i for i, r in enumerate(redovi) if r.startswith("content:"))
    for r in redovi[pocetak:]:
        m = re.match(r"^( *)(?:- )?(label|path): *(.+?) *$", r)
        if not m:
            continue
        uvlaka = len(m.group(1)) + (2 if "- " in r[:len(m.group(1)) + 2] else 0)
        vrednost = m.group(3).strip("'\"")
        if m.group(2) == "label":
            labele[uvlaka] = vrednost
            for u in [u for u in labele if u > uvlaka]:
                del labele[u]
        elif vrednost.startswith("src/podaci"):
            grupa = [labele[u] for u in sorted(labele) if u < uvlaka and u >= 4]
            nazivi[vrednost] = " › ".join(grupa + [labele.get(uvlaka, "")])
    return nazivi


def skupi(podaci, koren):
    """Списак страница са местима за потврду."""
    cms = oznake_cms(koren)
    strane = []

    def dodaj(fajl, ime_html, naslov, d, polja, cms_naziv, uvek_lekar=False):
        cela, mesta, lekar = False, [], uvek_lekar
        if any(o.get("tekst") == "Нацрт" for o in d.get("oznake", [])):
            cela = True
        sidra = {}  # индекс блока → последње сидро пре њега
        poslednje = ""
        for i, b in enumerate(d.get("blokovi", [])):
            if b.get("_block") == "naslov" and b.get("id"):
                poslednje = b["id"]
            sidra[str(i)] = poslednje
        po_jedinici = {}
        for put, s in _niske({k: d.get(k) for k in polja}):
            if put and put[-1] in ("id", "u_sadrzaju", "ikona", "slug", "alims"):
                continue
            if LEKAR.search(s):
                lekar = True
            if not ZNAK.search(s):
                continue
            if put[0] == "blokovi" and len(put) > 1 and put[1] == "0" and OPSTI.search(s):
                cela = True
                continue
            if OPSTI.search(s) and "Нацрт" in s:
                cela = True
                continue
            jedinica = put[:-1] if len(put) > 1 else put
            po_jedinici.setdefault(jedinica, []).append(s)
        for jedinica, niske in po_jedinici.items():
            tekst = _isecak(" </p> ".join(niske))
            if not tekst:
                continue
            sidro = sidra.get(jedinica[1], "") if jedinica[0] == "blokovi" and len(jedinica) > 1 else ""
            mesta.append({"id": hashlib.sha1(f"{fajl}:{'/'.join(jedinica)}".encode()).hexdigest()[:10],
                          "tekst": tekst, "link": ime_html + (f"#{sidro}" if sidro else "")})
        if cela or mesta:
            strane.append({"fajl": fajl, "html": ime_html, "naslov": naslov, "cms": cms_naziv,
                           "cela": cela, "lekar": lekar, "mesta": mesta,
                           "id": hashlib.sha1(fajl.encode()).hexdigest()[:10]})

    folder = os.path.join(podaci, "stranice")
    for ime in sorted(os.listdir(folder)):
        if not ime.endswith(".json"):
            continue
        with open(os.path.join(folder, ime), encoding="utf-8") as f:
            d = json.load(f)
        put = f"src/podaci/stranice/{ime}"
        dodaj(put, ime[:-5] + ".html", d.get("naslov", ime), d, ("naslov", "uvod", "blokovi", "bocno"),
              "Странице › " + cms.get(put, ime).split(" › ")[-1], uvek_lekar=ime[:-5] in MEDICINSKE)

    folder = os.path.join(podaci, "lekovi")
    lekovi_cms = cms.get("src/podaci/lekovi", "Лекови")
    for ime in sorted(os.listdir(folder)):
        if not ime.endswith(".json"):
            continue
        with open(os.path.join(folder, ime), encoding="utf-8") as f:
            d = json.load(f)
        # страница лека има ознаку „Нацрт“ док није означено „Прегледао лекар Института“ (build.py, stranica_lek)
        d = dict(d, oznake=[] if d.get("provereno") else [{"tekst": "Нацрт"}])
        dodaj(f"src/podaci/lekovi/{ime}", f"lek-{d.get('slug', ime[:-5])}.html", d.get("naziv", ime), d,
              [k for k in d if k not in ("slug", "alims", "inn", "oznake", "provereno")],
              f"{lekovi_cms} › {d.get('naziv', ime)} (квачица „Прегледао лекар Института“)",
              uvek_lekar=True)

    # речник: сваки појам без квачице „Прегледао лекар Института“ носи ознаку „Нацрт“ (recnik.py)
    with open(os.path.join(podaci, "recnik.json"), encoding="utf-8") as f:
        rec = json.load(f)
    pojmovi = [x for x in rec.get("pojmovi", []) if not x.get("provereno")]
    if pojmovi:
        strane.append({"fajl": "src/podaci/recnik.json", "html": "recnik.html", "naslov": rec.get("naslov", "Речник"),
                       "cms": cms.get("src/podaci/recnik.json", "Речник појмова") + " (квачица „Прегледао лекар Института“)",
                       "cela": False, "lekar": True, "id": "recnik",
                       "mesta": [{"id": "recnik-" + x["id"], "link": f'recnik.html#{x["id"]}',
                                  "tekst": f'{x["pojam"]}: {_cist(x.get("objasnjenje", ""))}'} for x in pojmovi]})

    # списак лекара се прави сам са страница одељења; потврда иде уз странице одељења
    strane.append({"fajl": "src/podaci/stranice/odeljenje-*.json", "html": "lekari.html", "naslov": "Наши лекари",
                   "cms": "Странице › одељења (списак лекара) и Профили лекара", "cela": False, "lekar": False,
                   "mesta": [{"id": "lekari-spisak", "link": "lekari.html",
                              "tekst": "Списак лекара се прави сам са страница одељења. Подаци су са старог сајта: проверите имена, звања и одељења."}],
                   "id": "lekari"})
    lekar = sorted([s for s in strane if s["lekar"]], key=lambda s: s["naslov"])
    sluzba = sorted([s for s in strane if not s["lekar"]], key=lambda s: s["naslov"])
    return lekar, sluzba


def _polje(pid, oznaka, e):
    return (f'<fieldset class="pregled-odluka" data-pregled-stavka="{pid}">'
            f'<legend class="sr-only">Потврда: {e(oznaka)}</legend>'
            f'<label><input type="radio" name="o-{pid}" value="tacno"> Тачно, може да се објави</label>'
            f'<label><input type="radio" name="o-{pid}" value="ispraviti"> Треба исправити</label>'
            f'<label class="pregled-napomena"><span>Исправка или напомена</span>'
            f'<textarea name="n-{pid}" rows="2"></textarea></label></fieldset>')


def html_stranice(lekar, sluzba, e):
    ukupno = sum(int(s["cela"]) + len(s["mesta"]) for s in lekar + sluzba)

    def odeljak(naslov, sid, uvod, strane):
        h = [f'<h2 id="{sid}">{e(naslov)}</h2><p>{uvod}</p>']
        for s in strane:
            h.append(f'<section class="pregled-strana" aria-labelledby="ps-{s["id"]}" data-pregled-strana>'
                     f'<h3 id="ps-{s["id"]}"><a href="{e(s["html"])}">{e(s["naslov"])}</a></h3>'
                     f'<p class="pregled-cms">У CMS-у: {e(s["cms"])}</p><ol class="pregled-mesta">')
            if s["cela"]:
                h.append(f'<li class="pregled-stavka pregled-cela" data-tekst="{e("Цела страница: " + s["naslov"])}" data-link="{e(s["html"])}" data-cms="{e(s["cms"])}">'
                         f'<p><strong>Цела страница.</strong> Прочитајте страницу од почетка до краја. Кад је све тачно, уредник уклања ознаку „Нацрт“ и жути банер на врху.</p>'
                         + _polje(s["id"] + "-cela", s["naslov"] + ", цела страница", e) + '</li>')
            for i, m in enumerate(s["mesta"], 1):
                h.append(f'<li class="pregled-stavka" data-tekst="{e(s["naslov"] + ": " + m["tekst"])}" data-link="{e(m["link"])}" data-cms="{e(s["cms"])}">'
                         f'<blockquote>{e(m["tekst"])}</blockquote><p class="pregled-link"><a href="{e(m["link"])}">Погледај на страници</a></p>'
                         + _polje(m["id"], f'{s["naslov"]}, место {i}', e) + '</li>')
            h.append('</ol></section>')
        return "".join(h)

    alat = (f'<div class="pregled-alat" data-pregled hidden>'
            f'<label for="pregled-ime">Име и презиме лица које прегледа</label>'
            f'<input id="pregled-ime" type="text" autocomplete="name">'
            f'<p class="pregled-stanje" aria-live="polite" data-pregled-stanje>Прегледано 0 од {ukupno}</p>'
            f'<div class="pregled-dugmad">'
            f'<button type="button" class="btn btn-confirm" data-pregled-preuzmi>Преузми извештај</button>'
            f'<button type="button" class="btn btn-default" data-pregled-stampaj>Одштампај</button>'
            f'<button type="button" class="btn btn-default" data-pregled-skriveno aria-pressed="false">Сакриј потврђено</button>'
            f'<button type="button" class="btn btn-default" data-pregled-obrisi>Обриши моје одговоре</button></div></div>')
    uputstvo = ('<p>Ово је списак свих места на сајту која Институт треба да потврди пре објаве на reumatologija.org.rs. '
                'Списак се ажурира сам: кад уредник исправи текст и уклони ознаку, место нестаје одавде.</p>'
                '<ol><li>Отворите место линком <em>Погледај на страници</em> и прочитајте га у целини.</li>'
                '<li>Означите <strong>Тачно</strong> или <strong>Треба исправити</strong> и упишите исправку.</li>'
                '<li>На крају преузмите извештај и пошаљите га уреднику сајта. Он уноси исправке у CMS.</li></ol>'
                '<p>Одговори се чувају само у овом прегледачу, на овом рачунару, и никуда се не шаљу сами. '
                'Ако више лекара прегледа, свако преузима свој извештај.</p>'
                '<noscript><p><strong>Без JavaScript-а</strong> одштампајте страницу и одговоре упишите руком.</p></noscript>')
    telo = (uputstvo + alat
            + odeljak("Прегледа лекар Института", "lekar",
                      "Медицински текстови: болести, лекови, хитна стања, рехабилитација и подаци уз њих.", lekar)
            + odeljak("Потврђује служба Института", "sluzba",
                      "Организациони подаци: телефони, особе, рокови, процедуре, документи. Одговара управа, правна служба или одсек на који се податак односи.", sluzba))
    return {"naslov": "Преглед нацрта", "nadnaslov": "Само за Институт",
            "uvod": f"Места на сајту која треба прегледати и потврдити пре објаве: {ukupno}.",
            "opis": "Радни списак за преглед текстова у нацрту. Није део јавног сајта.",
            "oznake": [{"tekst": f"Лекар: {sum(int(s['cela']) + len(s['mesta']) for s in lekar)}"},
                       {"tekst": f"Служба: {sum(int(s['cela']) + len(s['mesta']) for s in sluzba)}"}],
            "blokovi": [{"_block": "html", "kod": telo}],
            "bocno": [{"_block": "okvir", "naslov": "Упутство за уреднике",
                       "tekst": "Како се у CMS-у исправља текст и уклања ознака „Нацрт“.",
                       "dugme_tekst": "Отвори CMS", "dugme_link": "https://reumatologija-cms.stefanbaleksic.com"}]}
