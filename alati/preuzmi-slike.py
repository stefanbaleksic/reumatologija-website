#!/usr/bin/env python3
"""Преузима фотографије са Unsplash-а наведене у src/podaci/slike.json у static/img/foto/.

  python3 alati/preuzmi-slike.py          преузима само фотографије које још нису у фолдеру
  python3 alati/preuzmi-slike.py --sve    преузима све поново

Свака фотографија се смањује на ширину 1200 px и 640 px (JPEG). Потребан је Pillow: pip install pillow
Покреће га и GitHub Actions (.github/workflows/slike.yml) кад се slike.json промени.
Са тајном UNSPLASH_ACCESS_KEY користи званични Unsplash API; без ње чита јавну страницу фотографије.
Лиценца: https://unsplash.com/license (бесплатно, без обавезног навођења; аутор се ипак наводи испод слике).
"""
import html
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from PIL import Image

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPISAK = os.path.join(KOREN, "src", "podaci", "slike.json")
FOLDER = os.path.join(KOREN, "static", "img", "foto")


ZAGLAVLJA = {"User-Agent": "Mozilla/5.0 (reumatologija-sajt; +https://reumatologija.stefanbaleksic.com)"}


def procitaj(url, zaglavlja=None):
    zahtev = urllib.request.Request(url, headers={**ZAGLAVLJA, **(zaglavlja or {})})
    with urllib.request.urlopen(zahtev, timeout=60) as r:
        return r.read()


def adresa_slike(unsplash_id):
    """Адреса фотографије на images.unsplash.com.

    1. званични API, ако постоји тајна UNSPLASH_ACCESS_KEY (бележи и преузимање код аутора, како Unsplash тражи);
    2. иначе јавна страница фотографије (og:image).
    Стара адреса /photos/<id>/download од 2026. тражи пријаву (HTTP 401).
    """
    kljuc = os.environ.get("UNSPLASH_ACCESS_KEY")
    if kljuc:
        auth = {"Authorization": f"Client-ID {kljuc}"}
        podaci = json.loads(procitaj(f"https://api.unsplash.com/photos/{unsplash_id}", auth))
        try:
            procitaj(podaci["links"]["download_location"], auth)
        except Exception as greska:  # бележење није услов за преузимање
            print("  (преузимање није забележено:", greska, ")")
        return podaci["urls"]["raw"]
    strana = procitaj(f"https://unsplash.com/photos/{unsplash_id}").decode("utf-8", "replace")
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', strana) or \
        re.search(r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"', strana)
    if not m:
        raise SystemExit(f"Нема og:image на страници фотографије {unsplash_id}")
    return html.unescape(m.group(1))


def preuzmi(unsplash_id):
    adresa = adresa_slike(unsplash_id)
    delovi = urllib.parse.urlsplit(adresa)
    upit = dict(urllib.parse.parse_qsl(delovi.query))
    upit = {k: v for k, v in upit.items() if k in ("ixid", "ixlib")}
    upit.update({"w": "2000", "q": "85", "fm": "jpg", "fit": "max"})
    return procitaj(urllib.parse.urlunsplit(delovi._replace(query=urllib.parse.urlencode(upit))))


def main():
    sve = "--sve" in sys.argv
    os.makedirs(FOLDER, exist_ok=True)
    with open(SPISAK, encoding="utf-8") as f:
        slike = json.load(f)
    promena = False
    for s in slike:
        cilj = os.path.join(FOLDER, s["ime"] + ".jpg")
        if os.path.exists(cilj) and not sve:
            continue
        print("Преузимам", s["ime"], s["unsplash_id"])
        im = Image.open(io.BytesIO(preuzmi(s["unsplash_id"]))).convert("RGB")
        for sirina, ime in ((1200, s["ime"] + ".jpg"), (640, s["ime"] + "-640.jpg")):
            kopija = im.copy()
            kopija.thumbnail((sirina, sirina * 4))
            kopija.save(os.path.join(FOLDER, ime), "JPEG", quality=78, optimize=True, progressive=True)
            if sirina == 1200:
                s["sirina"], s["visina"] = kopija.size
        promena = True
    if promena:
        with open(SPISAK, "w", encoding="utf-8") as f:
            json.dump(slike, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print("Готово.")


if __name__ == "__main__":
    main()
