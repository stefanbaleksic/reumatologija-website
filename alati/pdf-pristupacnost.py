#!/usr/bin/env python3
"""Приступачност PDF докумената у static/dokumenti/ (WCAG 2.1, PDF/UA основе).

  python3 alati/pdf-pristupacnost.py            само провера: извештај у alati/pdf-izvestaj.json и сажетак на екрану
  python3 alati/pdf-pristupacnost.py --popravi  + упише наслов документа, језик и „прикажи наслов уместо имена фајла”
                                                  (садржај страница се не мења; фајл се мења само кад нешто недостаје)
  python3 alati/pdf-pristupacnost.py --ocr      + скенираним документима дода невидљив текстуални слој (OCR, српски
                                                  ћирилица и латиница), да читач екрана и претрага могу да их прочитају.
                                                  Изглед страница остаје исти. Ради само за документе са текућих страница
                                                  „Јавност рада” (не за архиву), осим ако се дода --sve.

Потребно: pip install pikepdf; pdftotext (poppler-utils); за --ocr и pdftoppm, tesseract-ocr, tesseract-ocr-srp, tesseract-ocr-srp-latn.

Шта се НЕ може поправити аутоматски (остаје Институту, види PRISTUPACNOST.md):
  - структурне ознаке (tagged PDF: наслови, табеле, редослед читања) за документе направљене без њих;
    поуздано се праве само у изворном програму (Word: Сачувај као PDF › „Ознаке структуре документа”);
  - alt текст за слике, потписе и печате;
  - тачност OCR текста (скенирани потписани акти, табеле).
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse

import pikepdf

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(KOREN, "static")
PODACI = os.path.join(KOREN, "src", "podaci")
IZVESTAJ = os.path.join(KOREN, "alati", "pdf-izvestaj.json")

CIR = re.compile(r"[Ѐ-ӿ]")
SLOVA = re.compile(r"[A-Za-zЀ-ӿčćžšđČĆŽŠĐ]")


def stranice_dokumenata():
    """Који PDF се појављује на којој страници (по JSON-у у src/podaci)."""
    gde = {}
    for f in glob.glob(os.path.join(PODACI, "**", "*.json"), recursive=True):
        ime = os.path.splitext(os.path.basename(f))[0]
        if "/vesti/" in f:
            ime = "vest-" + ime
        tekst = open(f, encoding="utf-8").read()
        for m in re.finditer(r'(?:/?static/)?(dokumenti/[^"\s\\)]+?\.pdf)\b', tekst, re.I):
            put = urllib.parse.unquote(m.group(1))
            gde.setdefault(put, set()).add(ime)
    return gde


def tekst_pdf(putanja, strana_max=None):
    try:
        r = subprocess.run(["pdftotext"] + (["-l", str(strana_max)] if strana_max else []) + ["-enc", "UTF-8", putanja, "-"],
                           capture_output=True, timeout=60)
        return r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return ""


EN = re.compile(r"\b(the|and|of|with|in|for|is|are)\b", re.I)
SR = re.compile(r"\b(je|i|u|za|na|se|od|da|su|sa|ili)\b", re.I)


def jezik_iz_teksta(t):
    """sr-Cyrl, sr-Latn или en, по већини слова и најчешћих речи."""
    cir, lat = len(CIR.findall(t)), len(re.findall(r"[A-Za-z]", t))
    if cir + lat < 40:
        return None
    if cir >= lat:
        return "sr-Cyrl"
    return "en" if len(EN.findall(t)) > 2 * len(SR.findall(t)) else "sr-Latn"


def naslov_iz_imena(put):
    """Наслов из имена фајла кад документ нема свој: „Plan-javnih-nabavki_2024.pdf” → „Plan javnih nabavki 2024”."""
    ime = os.path.splitext(os.path.basename(put))[0]
    ime = re.sub(r"[-_]+", " ", ime)
    ime = re.sub(r"\s+", " ", ime).strip()
    return ime[:1].upper() + ime[1:] if ime else None


# наслови које програми сами упишу и који ништа не говоре
LOS_NASLOV = re.compile(r"^(untitled|scanned image|scan\w*|document\d*|microsoft word.*|naslov|title|\W*)$", re.I)


def naslov_iz_sajta(put, nazivi):
    n = nazivi.get(put)
    if not n:
        return None
    n = re.sub(r"\(\s+", "(", n)
    n = re.sub(r"\s+", " ", n).strip(" –-—")
    if "/acta/" in put and not n.lower().startswith("acta"):
        n = "Acta rheumatologica Belgradensia, " + n[:1].lower() + n[1:]
    return n or None


def los_naslov(n):
    return not n or bool(LOS_NASLOV.match(n.strip()))


def nazivi_sa_sajta():
    """Назив документа онако како пише на сајту (поље „naziv” у блоку „Документи”) — најбољи наслов за PDF."""
    nazivi = {}
    for f in glob.glob(os.path.join(PODACI, "**", "*.json"), recursive=True):
        def prodji(o):
            if isinstance(o, dict):
                link, naziv = o.get("link"), o.get("naziv")
                if isinstance(link, str) and isinstance(naziv, str) and link.lower().endswith(".pdf") and "dokumenti/" in link:
                    put = urllib.parse.unquote(link.split("dokumenti/", 1)[1])
                    nazivi.setdefault("dokumenti/" + put, naziv.strip())
                for v in o.values():
                    prodji(v)
            elif isinstance(o, list):
                for v in o:
                    prodji(v)
        try:
            prodji(json.load(open(f, encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return nazivi


def pregledaj(putanja):
    s = {"velicina": os.path.getsize(putanja)}
    try:
        with pikepdf.open(putanja) as pdf:
            root = pdf.Root
            s["strana"] = len(pdf.pages)
            s["sifrovan"] = pdf.is_encrypted
            mark = root.get("/MarkInfo")
            s["oznacen"] = bool(root.get("/StructTreeRoot") is not None and mark is not None and bool(mark.get("/Marked", False)))
            s["jezik"] = str(root.get("/Lang")) if root.get("/Lang") is not None else None
            naslov = None
            try:
                naslov = str(pdf.docinfo.get("/Title")) if pdf.docinfo.get("/Title") is not None else None
            except Exception:
                pass
            if not naslov:
                try:
                    with pdf.open_metadata() as meta:
                        naslov = meta.get("dc:title")
                except Exception:
                    pass
            s["naslov"] = (naslov or "").strip() or None
            vp = root.get("/ViewerPreferences")
            s["prikazi_naslov"] = bool(vp is not None and bool(vp.get("/DisplayDocTitle", False)))
    except pikepdf.PasswordError:
        s["greska"] = "заштићен лозинком"
        return s
    except Exception as ex:  # оштећен фајл
        s["greska"] = f"не може да се отвори: {type(ex).__name__}"
        return s
    t = tekst_pdf(putanja)
    strane = t.split("\f")[:s["strana"]]
    # страна без текста = слика (скенирана страна, корица или цела страна са фотографијом)
    s["strana_bez_teksta"] = sum(1 for x in strane if len(SLOVA.findall(x)) < 20) + max(0, s["strana"] - len(strane))
    s["skeniran"] = s["strana_bez_teksta"] == s["strana"]
    s["jezik_teksta"] = jezik_iz_teksta(t[:20000])
    return s


def popravi(putanja, naslov, jezik):
    """Упише наслов (Info + XMP), /Lang и DisplayDocTitle. Садржај страница се не мења."""
    with pikepdf.open(putanja, allow_overwriting_input=True) as pdf:
        izmena = False
        root = pdf.Root
        if jezik and root.get("/Lang") is None:
            root.Lang = pikepdf.String(jezik)
            izmena = True
        imao = pdf.docinfo.get("/Title")
        if naslov and (imao is None or los_naslov(str(imao))):
            with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
                meta["dc:title"] = naslov
            pdf.docinfo["/Title"] = pikepdf.String(naslov)
            izmena = True
        vp = root.get("/ViewerPreferences")
        if vp is None:
            root.ViewerPreferences = pikepdf.Dictionary(DisplayDocTitle=True)
            izmena = True
        elif not bool(vp.get("/DisplayDocTitle", False)):
            vp.DisplayDocTitle = True
            izmena = True
        if izmena:
            pdf.save(putanja, preserve_pdfa=True, fix_metadata_version=False)
        return izmena


def ocr(putanja, jezik):
    """Невидљив текстуални слој (Tesseract) преко постојећих страна: изглед и слике остају исти.
    Свака страна се за OCR растеризује на ~2500 px ширине (скенови са старог сајта често имају погрешан DPI,
    па ocrmypdf даје нечитљив текст), а текст се постави преко стране у њеној правој величини."""
    lang = "srp+srp_latn" if jezik != "sr-Latn" else "srp_latn+srp"
    with tempfile.TemporaryDirectory() as tmp, pikepdf.open(putanja, allow_overwriting_input=True) as pdf:
        for i, strana in enumerate(pdf.pages, 1):
            mb = [float(x) for x in strana.mediabox]
            sirina = (mb[2] - mb[0]) / 72
            dpi = max(72, min(400, round(2500 / sirina)))
            slika = os.path.join(tmp, f"s{i}")
            subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(i), "-l", str(i), "-singlefile", "-png", putanja, slika],
                           check=True, capture_output=True, timeout=600)
            r = subprocess.run(["tesseract", slika + ".png", os.path.join(tmp, f"t{i}"), "-l", lang, "--dpi", "300",
                                "-c", "textonly_pdf=1", "pdf"], capture_output=True, text=True, timeout=600)
            if r.returncode != 0:
                return False, [r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "tesseract грешка"]
            with pikepdf.open(os.path.join(tmp, f"t{i}.pdf")) as tekst:
                strana.add_overlay(pdf.pages.append(tekst.pages[0]) or pdf.pages[-1], pikepdf.Rectangle(*mb))
                del pdf.pages[-1]
        pdf.save(os.path.join(tmp, "ocr.pdf"))
        t = tekst_pdf(os.path.join(tmp, "ocr.pdf"))
        if len(SLOVA.findall(t)) < 40:
            return False, ["OCR није нашао читљив текст"]
        os.replace(os.path.join(tmp, "ocr.pdf"), putanja)
    return True, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--popravi", action="store_true")
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--sve", action="store_true", help="OCR и за архиву")
    a = ap.parse_args()

    gde = stranice_dokumenata()
    nazivi = nazivi_sa_sajta()
    fajlovi = sorted(p for p in glob.glob(os.path.join(STATIC, "dokumenti", "**", "*"), recursive=True)
                     if os.path.isfile(p) and p.lower().endswith(".pdf"))
    rez = {}
    for p in fajlovi:
        put = os.path.relpath(p, STATIC)
        stranice = sorted(gde.get(put, []))
        # текући документ = линкован са неке странице која није „Архива …” (Јавност рада, вести, наука …)
        tekuci = any(not x.startswith("arhiva-") for x in stranice)
        s = pregledaj(p)
        s["stranice"], s["tekuci"] = stranice, tekuci
        if "greska" not in s:
            if a.ocr and s["skeniran"] and (tekuci or a.sve):
                ok, poruka = ocr(p, s["jezik_teksta"])
                s["ocr"] = "додат" if ok else "није успео: " + " ".join(poruka)
                if ok:
                    s.update({k: v for k, v in pregledaj(p).items() if k in ("velicina", "strana_bez_teksta", "skeniran", "jezik_teksta", "naslov", "jezik")})
                    s["ocr_tekst"] = True
            if a.popravi:
                naslov = (None if los_naslov(s["naslov"]) else s["naslov"]) or naslov_iz_sajta(put, nazivi) or naslov_iz_imena(put)
                jezik = s["jezik"] or s["jezik_teksta"] or "sr"
                if popravi(p, naslov, jezik):
                    s["popravljeno"] = True
                    s.update({k: v for k, v in pregledaj(p).items() if k in ("velicina", "naslov", "jezik", "prikazi_naslov")})
        rez[put] = s
        print(("." if "greska" not in s else "!"), end="", flush=True)
    print()

    # OCR ознака остаје и у следећим покретањима (не види се из самог фајла)
    if os.path.isfile(IZVESTAJ):
        staro = json.load(open(IZVESTAJ, encoding="utf-8")).get("dokumenti", {})
        for put, s in rez.items():
            if staro.get(put, {}).get("ocr_tekst"):
                s["ocr_tekst"] = True

    def broj(uslov, skup=None):
        return sum(1 for s in (skup or rez.values()) if "greska" not in s and uslov(s))
    tek = [s for s in rez.values() if s["tekuci"]]
    sazetak = {}
    for ime, skup in (("tekuci", tek), ("svi", list(rez.values()))):
        sazetak[ime] = {
            "ukupno": len(skup),
            "greska": sum(1 for s in skup if "greska" in s),
            "oznaceni": broj(lambda s: s["oznacen"], skup),
            "naslov": broj(lambda s: not los_naslov(s["naslov"]), skup),
            "jezik": broj(lambda s: s["jezik"], skup),
            "prikazi_naslov": broj(lambda s: s["prikazi_naslov"], skup),
            "skenirani_bez_teksta": broj(lambda s: s["skeniran"], skup),
            "sa_stranama_bez_teksta": broj(lambda s: s["strana_bez_teksta"] and not s["skeniran"], skup),
            "ocr_tekst": broj(lambda s: s.get("ocr_tekst"), skup),
        }
    json.dump({"datum": datetime.date.today().isoformat(), "sazetak": sazetak, "dokumenti": rez},
              open(IZVESTAJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    for ime, z in sazetak.items():
        print(f"{'Текући (Јавност рада)' if ime == 'tekuci' else 'Сви PDF'}: {z}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
