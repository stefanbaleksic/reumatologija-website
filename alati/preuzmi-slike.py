#!/usr/bin/env python3
"""Преузима фотографије са Unsplash-а наведене у src/podaci/slike.json у static/img/foto/.

  python3 alati/preuzmi-slike.py          преузима само фотографије које још нису у фолдеру
  python3 alati/preuzmi-slike.py --sve    преузима све поново

Свака фотографија се смањује на ширину 1200 px и 640 px (JPEG). Потребан је Pillow: pip install pillow
Покреће га и GitHub Actions (.github/workflows/slike.yml) кад се slike.json промени.
Лиценца: https://unsplash.com/license (бесплатно, без обавезног навођења; аутор се ипак наводи испод слике).
"""
import io
import json
import os
import sys
import urllib.request

from PIL import Image

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPISAK = os.path.join(KOREN, "src", "podaci", "slike.json")
FOLDER = os.path.join(KOREN, "static", "img", "foto")


def preuzmi(unsplash_id):
    # /download бележи преузимање код аутора, као што Unsplash тражи
    url = f"https://unsplash.com/photos/{unsplash_id}/download?force=true&w=2000"
    zahtev = urllib.request.Request(url, headers={"User-Agent": "reumatologija-sajt/1.0"})
    with urllib.request.urlopen(zahtev, timeout=60) as r:
        return r.read()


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
