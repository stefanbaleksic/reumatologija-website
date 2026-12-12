"""Календар Института: стручни скупови (src/podaci/dogadjaji/*.json), светски дани и iCalendar (.ics).

Само стандардна библиотека. Датуми се рачунају кад се сајт прави; objava.yml прави сајт сваке ноћи,
па прошли скупови сами прелазе у „Одржано“, а светски дани показују датум за наредних 12 месеци.
"""
import calendar
import datetime
import hashlib
import json
import os

DANI_U_NEDELJI = ["ponedeljak", "utorak", "sreda", "cetvrtak", "petak", "subota", "nedelja"]
DANI_TEKST = ["понедељак", "уторак", "среда", "четвртак", "петак", "субота", "недеља"]
REDNI = {"prvi": 1, "drugi": 2, "treci": 3, "cetvrti": 4, "poslednji": -1}
REDNI_TEKST = {"prvi": "први", "drugi": "други", "treci": "трећи", "cetvrti": "четврти", "poslednji": "последњи"}
REDNI_TEKST_Z = {"prvi": "прва", "drugi": "друга", "treci": "трећа", "cetvrti": "четврта", "poslednji": "последња"}
# у месецу (локатив): „у мају“
MESECI_LOK = ["јануару", "фебруару", "марту", "априлу", "мају", "јуну", "јулу", "августу",
              "септембру", "октобру", "новембру", "децембру"]
MESECI_GEN = ["јануара", "фебруара", "марта", "априла", "маја", "јуна", "јула", "августа",
              "септембра", "октобра", "новембра", "децембра"]
MESECI_KRATKO = ["јан", "феб", "мар", "апр", "мај", "јун", "јул", "авг", "сеп", "окт", "нов", "дец"]

VRSTE_DOGADJAJA = {
    "kurs": "Курс",
    "kongres": "Конгрес",
    "sastanak": "Стручни састанак",
    "predavanje": "Предавање",
    "skola": "Школа",
}

ZENSKI_DANI = {"sreda", "subota", "nedelja"}


# ------------------------------------------------------------------ светски дани
def datum_dana(d, godina):
    """Датум светског дана у датој години. Правило: фиксан датум (dan, mesec), „последњи дан месеца“
    (redni=poslednji, dan_u_nedelji=dan) или „први/други/… <дан у недељи> у месецу“."""
    mesec = int(d["mesec"])
    redni, dun = d.get("redni") or "", d.get("dan_u_nedelji") or ""
    if redni and dun == "dan":
        return datetime.date(godina, mesec, calendar.monthrange(godina, mesec)[1] if redni == "poslednji" else REDNI[redni])
    if redni and dun:
        cilj = DANI_U_NEDELJI.index(dun)
        if redni == "poslednji":
            dan = datetime.date(godina, mesec, calendar.monthrange(godina, mesec)[1])
            return dan - datetime.timedelta(days=(dan.weekday() - cilj) % 7)
        prvi = datetime.date(godina, mesec, 1)
        return prvi + datetime.timedelta(days=(cilj - prvi.weekday()) % 7 + 7 * (REDNI[redni] - 1))
    return datetime.date(godina, mesec, int(d["dan"]))


def pravilo_tekst(d):
    """„10. мај“, „последњи дан фебруара“, „прва субота у мају“."""
    mesec = int(d["mesec"])
    redni, dun = d.get("redni") or "", d.get("dan_u_nedelji") or ""
    if redni and dun == "dan":
        return f"{REDNI_TEKST[redni]} дан {MESECI_GEN[mesec - 1]}"
    if redni and dun:
        r = REDNI_TEKST_Z[redni] if dun in ZENSKI_DANI else REDNI_TEKST[redni]
        return f"{r} {DANI_TEKST[DANI_U_NEDELJI.index(dun)]} у {MESECI_LOK[mesec - 1]}"
    return f"{int(d['dan'])}. {MESECI_GEN[mesec - 1]}"


def sledeci_datum(d, danas):
    """Најближи датум од данас (данас се рачуна)."""
    x = datum_dana(d, danas.year)
    return x if x >= danas else datum_dana(d, danas.year + 1)


# ------------------------------------------------------------------ стручни скупови
def ucitaj_dogadjaje(podaci, danas, nacrt=False):
    """Скупови из src/podaci/dogadjaji/*.json, са пољима kraj (date) i odrzano (bool).
    Скуп у нацрту (objavljeno=false) види се само на пробној адреси."""
    fold = os.path.join(podaci, "dogadjaji")
    lista = []
    if not os.path.isdir(fold):
        return lista
    for ime in sorted(os.listdir(fold)):
        if not ime.endswith(".json"):
            continue
        with open(os.path.join(fold, ime), encoding="utf-8") as f:
            x = json.load(f)
        x["slug"] = x.get("slug") or ime[:-5]
        if not x.get("datum_od"):
            continue
        if x.get("objavljeno") is False and not nacrt:
            continue
        x["pocetak"] = datetime.date.fromisoformat(x["datum_od"])
        x["kraj"] = datetime.date.fromisoformat(x["datum_do"]) if x.get("datum_do") else x["pocetak"]
        if x["kraj"] < x["pocetak"]:
            x["kraj"] = x["pocetak"]
        x["odrzano"] = x["kraj"] < danas
        lista.append(x)
    lista.sort(key=lambda x: (x["pocetak"], x["naziv"]))
    return lista


def raspon_tekst(x, meseci):
    """„22–24. октобар 2026.“, „30. мај – 2. јун 2027.“, „12. мај 2027.“ (meseci = називи у номинативу)."""
    p, k = x["pocetak"], x["kraj"]
    if p == k:
        return f"{p.day}. {meseci[p.month - 1]} {p.year}."
    if (p.year, p.month) == (k.year, k.month):
        return f"{p.day}–{k.day}. {meseci[p.month - 1]} {p.year}."
    if p.year == k.year:
        return f"{p.day}. {meseci[p.month - 1]} – {k.day}. {meseci[k.month - 1]} {p.year}."
    return f"{p.day}. {meseci[p.month - 1]} {p.year}. – {k.day}. {meseci[k.month - 1]} {k.year}."


def vreme_tekst(x):
    od, do = (x.get("vreme_od") or "").strip(), (x.get("vreme_do") or "").strip()
    if od and do:
        return f"{od}–{do}"
    return od


def _sat(t):
    """„09:00“ / „9.30“ -> (9, 0) / (9, 30); погрешан запис -> None."""
    t = (t or "").strip().replace(".", ":")
    try:
        h, _, m = t.partition(":")
        h, m = int(h), int(m or 0)
        return (h, m) if 0 <= h < 24 and 0 <= m < 60 else None
    except ValueError:
        return None


def ima_vreme(x):
    """Скуп у једном дану са почетком: у календару има сат; вишедневни је целодневни догађај."""
    return x["pocetak"] == x["kraj"] and _sat(x.get("vreme_od")) is not None


def iso_pocetak(x):
    """Почетак за schema.org: са сатом и зоном Београда кад је познат."""
    if ima_vreme(x):
        h, m = _sat(x["vreme_od"])
        dt = datetime.datetime(x["pocetak"].year, x["pocetak"].month, x["pocetak"].day, h, m)
        return dt.isoformat(timespec="minutes") + _pomak(dt)
    return x["pocetak"].isoformat()


def iso_kraj(x):
    if ima_vreme(x) and _sat(x.get("vreme_do")):
        h, m = _sat(x["vreme_do"])
        dt = datetime.datetime(x["kraj"].year, x["kraj"].month, x["kraj"].day, h, m)
        return dt.isoformat(timespec="minutes") + _pomak(dt)
    return x["kraj"].isoformat()


def _poslednja_nedelja(godina, mesec):
    dan = datetime.date(godina, mesec, calendar.monthrange(godina, mesec)[1])
    return dan - datetime.timedelta(days=(dan.weekday() - 6) % 7)


def _pomak(dt):
    """Београд: +02:00 лети (последња недеља марта – последња недеља октобра), иначе +01:00."""
    leto = _poslednja_nedelja(dt.year, 3) <= dt.date() < _poslednja_nedelja(dt.year, 10)
    return "+02:00" if leto else "+01:00"


# ------------------------------------------------------------------ iCalendar (RFC 5545)
VTIMEZONE = [
    "BEGIN:VTIMEZONE", "TZID:Europe/Belgrade",
    "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST",
    "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT",
    "BEGIN:STANDARD", "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET",
    "DTSTART:19701025T030000", "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD",
    "END:VTIMEZONE",
]


def _esc(t):
    return (t or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def _presavij(red):
    """Редови дужи од 75 бајтова се преламају (RFC 5545, 3.1), без цепања UTF-8 знакова."""
    b = red.encode("utf-8")
    if len(b) <= 75:
        return red
    delovi, tren, granica = [], "", 75
    for znak in red:
        if len((tren + znak).encode("utf-8")) > granica:
            delovi.append(tren)
            tren, granica = "", 74   # наставак почиње размаком
        tren += znak
    delovi.append(tren)
    return "\r\n ".join(delovi)


def _ymd(d):
    return d.strftime("%Y%m%d")


def vevent_dogadjaj(x, domen, adresa_strane, stamp):
    red = ["BEGIN:VEVENT", f"UID:{x['slug']}@{domen}", f"DTSTAMP:{stamp}"]
    if ima_vreme(x):
        h, m = _sat(x["vreme_od"])
        red.append(f"DTSTART;TZID=Europe/Belgrade:{_ymd(x['pocetak'])}T{h:02d}{m:02d}00")
        kraj = _sat(x.get("vreme_do")) or ((h + 1) % 24, m)
        red.append(f"DTEND;TZID=Europe/Belgrade:{_ymd(x['pocetak'])}T{kraj[0]:02d}{kraj[1]:02d}00")
    else:
        red.append(f"DTSTART;VALUE=DATE:{_ymd(x['pocetak'])}")
        red.append(f"DTEND;VALUE=DATE:{_ymd(x['kraj'] + datetime.timedelta(days=1))}")
    red.append(f"SUMMARY:{_esc(x['naziv'])}")
    mesto = ", ".join(y for y in (x.get("mesto"), x.get("adresa")) if y)
    if mesto:
        red.append(f"LOCATION:{_esc(mesto)}")
    opis = [x.get("opis") or ""]
    if vreme_tekst(x) and not ima_vreme(x):
        opis.append(f"Време: {vreme_tekst(x)}")
    opis.append(adresa_strane)
    red.append(f"DESCRIPTION:{_esc(chr(10).join(o for o in opis if o))}")
    red.append(f"URL:{adresa_strane}")
    if x.get("otkazano"):
        red.append("STATUS:CANCELLED")
    red.append(f"CATEGORIES:{_esc(VRSTE_DOGADJAJA.get(x.get('vrsta'), 'Скуп'))}")
    red.append("END:VEVENT")
    return red


def vevent_dan(d, godina, domen, adresa_strane, stamp):
    dan = datum_dana(d, godina)
    uid = f"{hashlib.sha1(d['naziv'].encode()).hexdigest()[:10]}-{godina}@{domen}"
    red = ["BEGIN:VEVENT", f"UID:svetski-dan-{uid}", f"DTSTAMP:{stamp}",
           f"DTSTART;VALUE=DATE:{_ymd(dan)}", f"DTEND;VALUE=DATE:{_ymd(dan + datetime.timedelta(days=1))}",
           f"SUMMARY:{_esc(d['naziv'])}", "TRANSP:TRANSPARENT", f"URL:{adresa_strane}",
           f"DESCRIPTION:{_esc((d.get('opis') + chr(10) if d.get('opis') else '') + adresa_strane)}",
           "CATEGORIES:Светски дан", "END:VEVENT"]
    return red


def ics(naziv, opis, dogadjaji_redovi, timezone=True):
    linije = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Institut za reumatologiju//Kalendar//SR",
              "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{_esc(naziv)}",
              f"X-WR-CALDESC:{_esc(opis)}", "X-WR-TIMEZONE:Europe/Belgrade",
              "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    if timezone:
        linije += VTIMEZONE
    for r in dogadjaji_redovi:
        linije += r
    linije.append("END:VCALENDAR")
    return "\r\n".join(_presavij(l) for l in linije) + "\r\n"


def stamp_sada():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
