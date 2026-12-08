#!/usr/bin/env python3
"""Статичка мапа околине Института (static/img/mapa-instituta.svg) из података OpenStreetMap-а.

Мапа се прави једном, овде, а не у прегледачу посетиоца: страница не учитава плочице са туђих сервера
ни Google Maps (нема слања података посетилаца без сагласности). Боје нису у SVG-у: свака целина има
класу (m-zgrada, m-ulica ...), а боје задаје static/css/style.css, па мапа прати светлу и тамну тему.

Покреће се у GitHub Actions (mapa.yml) јер облак у коме ради Claude не дохвата OpenStreetMap:
    python3 alati/napravi-mapu.py
Подаци © сарадници OpenStreetMap-а, ODbL: атрибуција стоји испод мапе на страници.
"""
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZLAZ = os.path.join(KOREN, "static", "img", "mapa-instituta.svg")

# Приближно средиште (Ресавска 69); тачна зграда се тражи у OSM-у по имену или адреси
POCETAK = (44.8005, 20.4655)
SIRINA, VISINA = 520, 400          # видљиви део мапе у метрима (у бочном оквиру широком ~270 px)
SERVERI = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter",
           "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


def overpass(upit):
    podaci = urllib.parse.urlencode({"data": upit}).encode()
    greska = None
    for pokusaj in range(5):  # јавни Overpass сервери су често заузети
        for server in SERVERI:
            try:
                zahtev = urllib.request.Request(server, data=podaci, headers={"User-Agent": "reumatologija-sajt-mapa/1.0"})
                with urllib.request.urlopen(zahtev, timeout=120) as r:
                    return json.load(r)
            except Exception as ex:  # следећи сервер
                greska = ex
                print(f"  {server}: {ex}", file=sys.stderr)
        time.sleep(20 * (pokusaj + 1))
    raise SystemExit(f"Overpass није доступан: {greska}")


def nadji_institut():
    la, lo = POCETAK
    bb = f"{la-0.02},{lo-0.025},{la+0.02},{lo+0.025}"
    upit = f"""[out:json][timeout:60];
(
  nwr["name"~"[Рр]еуматолог|[Rr]eumatolog"]({bb});
  nwr["addr:street"~"^(Ресавска|Resavska)$"]["addr:housenumber"="69"]({bb});
);
out geom;"""
    elementi = overpass(upit)["elements"]
    # Предност: зграда/болница са именом, па било шта са адресом
    def tezina(el):
        t = el.get("tags", {})
        return ("geometry" in el or "members" in el, bool(t.get("name")), t.get("amenity") == "hospital" or "healthcare" in t, "building" in t)
    elementi.sort(key=tezina, reverse=True)
    for el in elementi:
        print("  нађено:", el["type"], el["id"], el.get("tags", {}).get("name", ""), el.get("tags", {}).get("addr:street", ""),
              file=sys.stderr)
    if not elementi:
        raise SystemExit("Институт није нађен у OSM-у.")
    return elementi[0]


def tacke_elementa(el):
    """Сви прстенови (листе (lat, lon)) једног елемента."""
    if el["type"] == "node":
        return [[(el["lat"], el["lon"])]]
    if el["type"] == "way":
        return [[(g["lat"], g["lon"]) for g in el["geometry"]]]
    return [[(g["lat"], g["lon"]) for g in m["geometry"]] for m in el.get("members", []) if m.get("geometry") and m.get("role") != "inner"]


def main():
    if len(sys.argv) > 1:  # python3 alati/napravi-mapu.py osm.json: из раније сачуваних сирових података
        with open(sys.argv[1], encoding="utf-8") as f:
            sirovo = json.load(f)
        globals()["overpass"] = lambda _: {"elements": sirovo["elementi"]}
        globals()["nadji_institut"] = lambda: sirovo["institut"]
    print("Тражим Институт у OpenStreetMap-у ...", file=sys.stderr)
    inst = nadji_institut()
    prstenovi = tacke_elementa(inst)
    sve = [t for p in prstenovi for t in p]
    lat0 = sum(t[0] for t in sve) / len(sve)
    lon0 = sum(t[1] for t in sve) / len(sve)
    kx = math.cos(math.radians(lat0)) * 111320
    ky = 110540

    def xy(lat, lon):
        return ((lon - lon0) * kx + SIRINA / 2, -(lat - lat0) * ky + VISINA / 2)

    dla = (VISINA / 2 + 150) / ky
    dlo = (SIRINA / 2 + 150) / kx
    bb = f"{lat0-dla},{lon0-dlo},{lat0+dla},{lon0+dlo}"
    print("Преузимам улице, зграде и зеленило ...", file=sys.stderr)
    upit = f"""[out:json][timeout:120];
(
  way["highway"]({bb});
  way["building"]({bb});
  relation["building"]({bb});
  way["leisure"~"^(park|garden|playground|pitch)$"]({bb});
  way["landuse"~"^(grass|forest|recreation_ground|cemetery|village_green)$"]({bb});
  relation["leisure"="park"]({bb});
  way["natural"~"^(wood|scrub|water)$"]({bb});
  way["railway"~"^(tram|rail)$"]({bb});
);
out geom;"""
    elementi = overpass(upit)["elements"]
    if os.environ.get("MAPA_SIROVO"):  # сирови подаци за подешавање мапе ван Actions-а
        with open(os.environ["MAPA_SIROVO"], "w", encoding="utf-8") as f:
            json.dump({"institut": inst, "elementi": elementi}, f)

    def put(tacke, zatvoren):
        if not tacke:
            return ""
        p = [xy(*t) for t in tacke]
        d = "M" + " ".join(f"{x:.0f} {y:.0f}" for x, y in p)
        return d + ("Z" if zatvoren else "")

    VRSTE = {  # класа и ширина улице у метрима (на мапи)
        "motorway": ("m-glavna", 26), "trunk": ("m-glavna", 24), "primary": ("m-glavna", 22),
        "secondary": ("m-glavna", 18), "tertiary": ("m-ulica", 14), "unclassified": ("m-ulica", 11),
        "residential": ("m-ulica", 11), "living_street": ("m-ulica", 9), "pedestrian": ("m-pesacka", 8),
        "service": ("m-sporedna", 5),
    }
    for k in ("motorway", "trunk", "primary", "secondary", "tertiary"):
        VRSTE[k + "_link"] = (VRSTE[k][0], VRSTE[k][1] - 6)

    zelenilo, voda, zgrade, sine = [], [], [], []
    ulice = {}  # (класа, ширина) -> [путање]
    imena = {}  # име -> [(дужина, тачке)]
    inst_kljuc = (inst["type"], inst["id"])
    for el in elementi:
        t = el.get("tags", {})
        if (el["type"], el["id"]) == inst_kljuc:
            continue
        if el["type"] == "relation":
            ds = [put([(g["lat"], g["lon"]) for g in m["geometry"]], True) for m in el.get("members", []) if m.get("geometry")]
            d = "".join(ds)
        elif "geometry" in el:
            d = None
        else:
            continue
        if "building" in t:
            zgrade.append(d or put([(g["lat"], g["lon"]) for g in el["geometry"]], True))
        elif t.get("natural") == "water":
            voda.append(d or put([(g["lat"], g["lon"]) for g in el["geometry"]], True))
        elif "railway" in t:
            if d is None:
                sine.append(put([(g["lat"], g["lon"]) for g in el["geometry"]], False))
        elif "highway" in t:
            if d is not None or t.get("area") == "yes":
                continue
            vrsta = VRSTE.get(t["highway"])
            tacke = [(g["lat"], g["lon"]) for g in el["geometry"]]
            if not vrsta:
                if t["highway"] in ("footway", "path", "steps", "cycleway"):
                    ulice.setdefault(("m-staza", 2), []).append(put(tacke, False))
                continue
            ulice.setdefault(vrsta, []).append(put(tacke, False))
            ime = t.get("name")
            if ime and vrsta[0] in ("m-glavna", "m-ulica", "m-pesacka"):
                imena.setdefault(ime, []).append((vrsta[1], [xy(*x) for x in tacke]))
        else:
            zelenilo.append(d or put([(g["lat"], g["lon"]) for g in el["geometry"]], True))

    inst_d = "".join(put(p, True) for p in prstenovi if len(p) > 2)
    ix, iy = SIRINA / 2, VISINA / 2

    # Натписи улица: најдужи видљиви комад сваке улице, текст увек слева надесно
    def iseci(p):
        """Најдужи низ узастопних тачака у видљивом делу (уз мали руб)."""
        r = 22
        gusto = [p[0]]  # тачка на сваких ~5 m, да и дуге праве деонице имају тачке унутар оквира
        for i in range(len(p) - 1):
            n = max(1, int(math.dist(p[i], p[i + 1]) // 5))
            gusto += [(p[i][0] + (p[i + 1][0] - p[i][0]) * k / n, p[i][1] + (p[i + 1][1] - p[i][1]) * k / n) for k in range(1, n + 1)]
        najbolji, tekuci = [], []
        for x, y in gusto:
            if r <= x <= SIRINA - r and r <= y <= VISINA - r:
                tekuci.append((x, y))
            else:
                if duzina(tekuci) > duzina(najbolji):
                    najbolji = tekuci
                tekuci = []
        return tekuci if duzina(tekuci) > duzina(najbolji) else najbolji

    def duzina(p):
        return sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))

    def ugao_ok(p):
        # Натпис само дуж довољно правог комада (без оштрих скретања)
        for i in range(1, len(p) - 1):
            a = math.atan2(p[i][1] - p[i - 1][1], p[i][0] - p[i - 1][0])
            b = math.atan2(p[i + 1][1] - p[i][1], p[i + 1][0] - p[i][0])
            d = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
            if d > math.radians(35):
                return False
        return True

    natpisi, defs = [], []
    zauzeto = []  # средишта натписа, да се не преклапају
    kandidati = []
    def spoji(linije):
        """OSM дели улицу на много кратких путања: спајају се оне које се додирују крајевима."""
        linije = [list(l) for l in linije]
        spojeno = True
        while spojeno:
            spojeno = False
            for i in range(len(linije)):
                for j in range(i + 1, len(linije)):
                    a, b = linije[i], linije[j]
                    if math.dist(a[-1], b[0]) < 1:
                        nova = a + b[1:]
                    elif math.dist(a[-1], b[-1]) < 1:
                        nova = a + b[::-1][1:]
                    elif math.dist(a[0], b[-1]) < 1:
                        nova = b + a[1:]
                    elif math.dist(a[0], b[0]) < 1:
                        nova = b[::-1] + a[1:]
                    else:
                        continue
                    linije[i] = nova
                    del linije[j]
                    spojeno = True
                    break
                if spojeno:
                    break
        return linije

    for ime, komadi in imena.items():
        sirina = max(s for s, _ in komadi)
        najbolji = max((iseci(p) for p in spoji(p for _, p in komadi)), key=duzina)
        kandidati.append((sirina, duzina(najbolji), ime, najbolji))
    # Улица Института прва, па шире и дуже улице
    kandidati.sort(key=lambda k: (k[2] not in ("Ресавска", "Resavska"), -k[0], -k[1]))
    for sirina, duz, ime, p in kandidati:
        velicina = 21 if sirina >= 18 else 19
        potrebno = len(ime) * velicina * 0.62 + 20
        if duz < potrebno or len(p) < 2:
            print(f"  натпис {ime}: видљиво {duz:.0f} m, треба {potrebno:.0f}", file=sys.stderr)
            continue
        if p[-1][0] < p[0][0]:
            p = p[::-1]
        def tacka(na):
            """Тачка на растојању na од почетка путање."""
            predjeno = 0
            for i in range(len(p) - 1):
                s = math.dist(p[i], p[i + 1])
                if predjeno + s >= na:
                    f = (na - predjeno) / s
                    return p[i][0] + f * (p[i + 1][0] - p[i][0]), p[i][1] + f * (p[i + 1][1] - p[i][1])
                predjeno += s
            return p[-1]

        def pravo(sredina):
            t = [tacka(sredina - potrebno / 2 + potrebno * k / 6) for k in range(7)]
            return ugao_ok(t)

        def slobodno(sredina):
            # Цео натпис мора да буде далеко од игле (глава игле је изнад зграде)
            for k in range(11):
                x, y = tacka(sredina - potrebno / 2 + potrebno * k / 10)
                if ix - 48 < x < ix + 48 and iy - 112 < y < iy + 22:
                    return False
            return not any(math.dist(tacka(sredina), z) < 110 for z in zauzeto)

        # Средина натписа: што ближе половини видљивог дела улице, а да не прекрије иглу
        mesta = sorted((duz * k / 20 for k in range(1, 20)), key=lambda m: abs(m - duz / 2))
        sredina = next((m for m in mesta if potrebno / 2 <= m <= duz - potrebno / 2 and pravo(m) and slobodno(m)), None)
        if sredina is None:
            print(f"  натпис {ime}: нема места (игла или други натпис)", file=sys.stderr)
            continue
        zauzeto.append(tacka(sredina))
        n = len(defs)
        defs.append(f'<path id="mu{n}" d="M' + " ".join(f"{x:.0f} {y:.0f}" for x, y in p) + '"/>')
        natpisi.append(f'<text class="m-natpis" font-size="{velicina}" dy="{velicina * 0.35:.1f}">'
                       f'<textPath href="#mu{n}" startOffset="{sredina:.0f}" text-anchor="middle">{esc(ime)}</textPath></text>')

    def grupa(klasa, putanje, sirina=None):
        if not putanje:
            return ""
        atr = f' stroke-width="{sirina}"' if sirina else ""
        return f'<path class="{klasa}"{atr} d="{"".join(putanje)}"/>'

    redosled = sorted(ulice.items(), key=lambda kv: kv[0][1])
    ivice = "".join(grupa("m-ivica " + k[0], v, k[1] + 3) for k, v in redosled if k[0] not in ("m-staza", "m-sporedna"))
    trake = "".join(grupa(k[0], v, k[1]) for k, v in redosled)

    # Ознака: игла изнад зграде
    igla = (f'<g class="m-igla" transform="translate({ix:.1f} {iy:.1f}) scale(1.5)">'
            '<path d="M0 0C-4-12-20-22-20-38a20 20 0 1 1 40 0C20-22 4-12 0 0Z"/>'
            '<circle class="m-igla-tacka" cx="0" cy="-38" r="7.5"/></g>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIRINA} {VISINA}" class="mapa-svg" '
           f'aria-hidden="true" focusable="false">'
           f'<defs>{"".join(defs)}</defs>'
           f'<rect class="m-tlo" width="{SIRINA}" height="{VISINA}"/>'
           + grupa("m-zelenilo", zelenilo) + grupa("m-voda", voda)
           + ivice + trake + grupa("m-sine", sine)
           + grupa("m-zgrada", zgrade)
           + (f'<path class="m-institut" d="{inst_d}"/>' if inst_d else "")
           + "".join(natpisi) + igla + "</svg>\n")
    os.makedirs(os.path.dirname(IZLAZ), exist_ok=True)
    with open(IZLAZ, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Сачувано: {os.path.relpath(IZLAZ, KOREN)} ({len(svg) // 1024} KB, {len(zgrade)} зграда, "
          f"{len(natpisi)} натписа; Институт: {inst['type']} {inst['id']} {lat0:.5f},{lon0:.5f})", file=sys.stderr)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


if __name__ == "__main__":
    main()
