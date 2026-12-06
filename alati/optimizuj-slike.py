#!/usr/bin/env python3
"""Прави AVIF и WebP поред сваке JPEG фотографије у static/img (и у static/img/foto).
Сајт их нуди преко <picture>: прегледач узима AVIF, па WebP, па JPEG.
Иконе, логотип и илустрације остају SVG. Потребан је Pillow 11.3+ (AVIF): pip install "pillow>=11.3"
Покреће се после preuzmi-slike.py; прескаче слике које су већ претворене (--sve: све поново)."""
import os
import sys

from PIL import Image

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(KOREN, "static", "img")


def main():
    sve = "--sve" in sys.argv
    for koren, _, fajlovi in os.walk(FOLDER):
        for ime in sorted(fajlovi):
            if not ime.lower().endswith((".jpg", ".jpeg")):
                continue
            izvor = os.path.join(koren, ime)
            osnova = os.path.splitext(izvor)[0]
            for ext, opcije in ((".avif", {"quality": 55, "speed": 4}), (".webp", {"quality": 78, "method": 6})):
                cilj = osnova + ext
                if not sve and os.path.exists(cilj) and os.path.getmtime(cilj) >= os.path.getmtime(izvor):
                    continue
                with Image.open(izvor) as im:
                    im.convert("RGB").save(cilj, **opcije)
                print(f"{os.path.relpath(cilj, KOREN)}: {os.path.getsize(izvor) // 1024} KB → {os.path.getsize(cilj) // 1024} KB")


if __name__ == "__main__":
    main()
