"""Линијске иконе одељења (SVG), у стилу икона удружења ORS: црна линија, црвени детаљ, сиви круг у позадини.
Боје: црвена и сива са логотипа Института, црна из дизајн система."""
C, R, S, B = "#28272D", "#B5010C", "#E3E4E6", "#FFFFFF"
K = f'fill="none" stroke="{C}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
KR = f'fill="none" stroke="{R}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'


def _pozadina(ime=""):
    if ime == "lekar":  # место за фотографију: цео округли сиви диск, као аватар
        return f'<circle cx="24" cy="24" r="23" fill="{S}"/>'
    return f'<circle cx="20" cy="27" r="16" fill="{S}"/>'


IKONE = {
    # слушалице
    "ambulanta": (f'<path d="M14 8v9a8 8 0 0 0 16 0V8" {K}/><path d="M11 8h6M27 8h6" {K}/>'
                  f'<path d="M22 25v5a8 8 0 0 0 16 0v-4" {K}/><circle cx="38" cy="22" r="4" fill="{B}" stroke="{R}" stroke-width="2"/>'),
    # инфузија
    "infuzija": (f'<path d="M16 6h14v16a4 4 0 0 1-4 4h-6a4 4 0 0 1-4-4z" fill="{B}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
                 f'<path d="M17 16h12v6a3 3 0 0 1-3 3h-6a3 3 0 0 1-3-3z" fill="{R}"/>'
                 f'<path d="M20 10h6" {K}/><path d="M23 26v4" {K}/><rect x="20.5" y="30" width="5" height="6" rx="1.5" fill="{B}" stroke="{C}" stroke-width="2"/>'
                 f'<path d="M23 36v3c0 3 3 4 6 4h9" {K}/>'),
    # рехабилитација: тег (вежбе)
    "rehabilitacija": (f'<path d="M14 24h20" {K}/><rect x="8" y="15" width="6" height="18" rx="2" fill="{R}"/>'
              f'<rect x="34" y="15" width="6" height="18" rx="2" fill="{R}"/>'
              f'<path d="M4 20v8M44 20v8" {K}/>'),
    # епрувета
    "laboratorija": (f'<path d="M18 6h12M20 6v26a4 4 0 0 0 8 0V6" fill="{B}" stroke="{C}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
                     f'<path d="M21 22h6v10a3 3 0 0 1-6 0z" fill="{R}"/>'
                     f'<path d="M33 18h6M36 15v6" {KR}/><circle cx="35" cy="34" r="2" fill="{R}"/>'),
    # рендгенски снимак кости
    "radiologija": (f'<rect x="8" y="7" width="32" height="34" rx="3" fill="{B}" stroke="{C}" stroke-width="2"/>'
                    f'<path d="M19 19l10 10" {K}/>'
                    f'<path d="M19 19a2.6 2.6 0 1 0-3.6-1.2 2.6 2.6 0 1 0 1.2 3.6M29 29a2.6 2.6 0 1 0 3.6 1.2 2.6 2.6 0 1 0-1.2-3.6" {K}/>'
                    f'<path d="M13 36h6" {KR}/><circle cx="34" cy="13" r="2" fill="{R}"/>'),
    # болнички кревет
    "krevet": (f'<path d="M6 12v28M6 32h36v8" {K}/><path d="M6 26h36v6" fill="{B}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
               f'<rect x="10" y="20" width="9" height="6" rx="3" fill="{B}" stroke="{C}" stroke-width="2"/>'
               f'<path d="M34 10v8M30 14h8" {KR}/>'),
    # дечја реуматологија: кревет и меда
    "deca": (f'<path d="M6 14v26M6 32h36v8" {K}/><path d="M6 27h36v5" {K}/>'
             f'<circle cx="31" cy="17" r="5" fill="{B}" stroke="{C}" stroke-width="2"/><circle cx="27" cy="12" r="2" fill="{B}" stroke="{C}" stroke-width="2"/>'
             f'<circle cx="35" cy="12" r="2" fill="{B}" stroke="{C}" stroke-width="2"/><circle cx="31" cy="18" r="1.4" fill="{R}"/>'
             f'<path d="M14 20l1.5 3 3 .4-2.2 2 .6 3-2.9-1.5-2.9 1.5.6-3-2.2-2 3-.4z" fill="{R}"/>'),
    # наука: микроскоп
    "nauka": (f'<path d="M20 8l8 4-6 12-8-4z" fill="{B}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
              f'<path d="M24 6l2-3" {K}/><path d="M18 24l-2 4" {K}/>'
              f'<path d="M28 18a10 10 0 0 1 2 18" {K}/><path d="M10 42h28M16 38h16" {K}/>'
              f'<circle cx="16" cy="31" r="3" fill="{R}"/>'),
}

NAZIVI = {"ambulanta": "Амбуланта (слушалице)", "infuzija": "Инфузија", "rehabilitacija": "Рехабилитација (тег)",
          "laboratorija": "Лабораторија (епрувета)", "radiologija": "Радиологија (снимак)", "krevet": "Болнички кревет",
          "deca": "Деца (меда)", "nauka": "Наука (микроскоп)"}


# ---- иконице за странице за пацијенте (пријем, припрема, биолошко лечење) и реуматске болести, исти стил
W = f'fill="{B}" stroke="{C}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
RF = f'fill="{R}"'

IKONE.update({
    # упут: лист са црвеним крстом
    "uput": (f'<path d="M12 6h17l9 9v25a2 2 0 0 1-2 2H12a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z" {W}/><path d="M29 6v9h9" {K}/>'
             f'<path d="M21.5 14h5v4.5H31v5h-4.5V28h-5v-4.5H17v-5h4.5z" {RF}/><path d="M16 34h16M16 38h10" {K}/>'),
    # дом здравља: зграда са крстом
    "dom-zdravlja": (f'<path d="M6 22L24 8l18 14" {K}/><path d="M11 19v21h26V19" {W}/><path d="M20 40v-9h8v9" {K}/>'
                     f'<path d="M22 15h4v3.5h3.5v4H26V26h-4v-3.5h-3.5v-4H22z" {RF}/><path d="M4 40h40" {K}/>'),
    # календар: заказивање
    "kalendar": (f'<rect x="7" y="10" width="34" height="31" rx="3" {W}/><path d="M7 18h34M16 6v8M32 6v8" {K}/>'
                 f'<rect x="27" y="29" width="8" height="7" rx="1.5" {RF}/>'
                 f'<circle cx="15" cy="25" r="1.6" fill="{C}"/><circle cx="24" cy="25" r="1.6" fill="{C}"/><circle cx="33" cy="25" r="1.6" fill="{C}"/>'
                 f'<circle cx="15" cy="33" r="1.6" fill="{C}"/><circle cx="24" cy="33" r="1.6" fill="{C}"/>'),
    # монитор са кривом: консултативни и дијагностички прегледи
    "ekran": (f'<rect x="5" y="8" width="38" height="25" rx="3" {W}/><path d="M24 33v6M16 41h16" {K}/>'
              f'<path d="M10 22h6l3-7 5 12 3-5h11" {KR}/>'),
    # сат: радно време, долазак на време
    "sat": (f'<circle cx="24" cy="24" r="16" {W}/><path d="M24 14v10l7 4" {K}/><circle cx="24" cy="24" r="2.4" {RF}/>'
            f'<path d="M24 8.5v2M39.5 24h-2M24 39.5v-2M8.5 24h2" {KR}/>'),
    # торба за болницу
    "torba": (f'<path d="M18 15v-4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v4" {K}/><rect x="6" y="15" width="36" height="25" rx="3" {W}/>'
              f'<path d="M22 21h4v4h4v4h-4v4h-4v-4h-4v-4h4z" {RF}/><path d="M12 15v25M36 15v25" {K}/>'),
    # посете: две особе
    "poseta": (f'<circle cx="18" cy="15" r="6" {W}/><path d="M6 41v-3a12 12 0 0 1 24 0v3" {W}/>'
               f'<circle cx="33" cy="18" r="5" {RF}/><path d="M33 27a9 9 0 0 1 9 9v5" {KR}/>'),
    # документа: лична карта
    "dokumenta": (f'<rect x="5" y="11" width="38" height="27" rx="3" {W}/><circle cx="16" cy="22" r="4" {K}/>'
                  f'<path d="M9.5 32a6.5 6.5 0 0 1 13 0" {K}/><path d="M28 20h10" {KR}/><path d="M28 26h10M28 32h6" {K}/>'),
    # налази: подметач са графиконом
    "nalazi": (f'<rect x="9" y="9" width="30" height="33" rx="3" {W}/><rect x="17" y="5" width="14" height="7" rx="2" {W}/>'
               f'<path d="M14 30l6-7 5 4 8-9" {KR}/><path d="M14 36h20" {K}/>'),
    # лек: капсула и таблета
    "lek": (f'<g transform="rotate(-45 22 22)"><rect x="7" y="15" width="30" height="14" rx="7" {W}/>'
            f'<path d="M22 15h8a7 7 0 0 1 0 14h-8z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/></g>'
            f'<circle cx="36" cy="36" r="6" {W}/><path d="M32 40l8-8" {K}/>'),
    # белешка и оловка: запишите тегобе
    "beleska": (f'<rect x="7" y="7" width="26" height="34" rx="2" {W}/><path d="M12 15h16M12 21h16M12 27h9" {K}/>'
                f'<path d="M37 16l5 5-13 13-6.5 1.5L24 29z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
                f'<path d="M34 19l5 5" {K}/>'),
    # облачић са упитником: питања за лекара
    "pitanja": (f'<path d="M9 8h30a3 3 0 0 1 3 3v19a3 3 0 0 1-3 3H21l-9 8v-8H9a3 3 0 0 1-3-3V11a3 3 0 0 1 3-3z" {W}/>'
                f'<path d="M19.5 16.5a4.5 4.5 0 1 1 6.3 4.1c-1.2.6-1.8 1.4-1.8 2.7v.7" fill="none" stroke="{R}" stroke-width="2.4" stroke-linecap="round"/>'
                f'<circle cx="24" cy="28.5" r="1.7" {RF}/>'),
    # шприц: биолошка терапија
    "spric": (f'<g transform="rotate(-45 24 24)"><path d="M3 24h9" {K}/><rect x="12" y="19" width="20" height="10" rx="1.5" {W}/>'
              f'<rect x="13" y="20" width="10" height="8" {RF}/><path d="M32 24h7M39 18v12M17 19v3M21 19v3M25 19v3" {K}/></g>'),
    # плућа: претходни прегледи (туберкулоза)
    "pluca": (f'<path d="M24 6v13M24 19l-4 4M24 19l4 4" {K}/>'
              f'<path d="M19 15c-6 1-11 11-11 21 0 3 2 5 5 5 4 0 7-2 7-6V18c0-2-.5-3-1-3z" {W}/>'
              f'<path d="M29 15c6 1 11 11 11 21 0 3-2 5-5 5-4 0-7-2-7-6V18c0-2 .5-3 1-3z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'),
    # одлука: лист са квачицом
    "odluka": (f'<path d="M12 6h17l9 9v25a2 2 0 0 1-2 2H12a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z" {W}/><path d="M29 6v9h9" {K}/>'
               f'<path d="M16 27l5 5 11-11" fill="none" stroke="{R}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'),
    # праћење: графикон
    "pracenje": (f'<path d="M8 7v33h33" {K}/><path d="M13 32l7-9 6 5 11-14" {KR}/>'
                 f'<circle cx="20" cy="23" r="2.4" {W}/><circle cx="26" cy="28" r="2.4" {W}/><circle cx="37" cy="14" r="2.4" {RF}/>'),
    # безбедност: штит
    "stit": (f'<path d="M24 5l15 5v12c0 9.5-6.5 16-15 20-8.5-4-15-10.5-15-20V10z" {W}/>'
             f'<path d="M22 15h4v5h5v4h-5v5h-4v-5h-5v-4h5z" {RF}/>'),
    # апотека: бочица лека
    "apoteka": (f'<rect x="15" y="5" width="18" height="7" rx="1.5" {W}/><rect x="12" y="12" width="24" height="30" rx="3" {W}/>'
                f'<path d="M12 20h24M12 34h24" {K}/><path d="M22.5 22.5h3v3h3v3h-3v3h-3v-3h-3v-3h3z" {RF}/>'),
    # --- реуматске болести
    # кичма: анкилозирајући спондилитис
    "kicma": (f'<rect x="17" y="4" width="14" height="7" rx="2.5" {W}/><rect x="16" y="14" width="16" height="7" rx="2.5" {W}/>'
              f'<rect x="16" y="24" width="16" height="7" rx="2.5" fill="{R}" stroke="{C}" stroke-width="2"/><rect x="15" y="34" width="18" height="8" rx="2.5" {W}/>'
              f'<path d="M12 17.5h4M32 17.5h4M11 27.5h5M32 27.5h5" {K}/>'),
    # крвни суд: васкулитис
    "krvni-sud": (f'<path d="M4 19h16c6 0 9-6 16-6h8M4 31h16c6 0 9 6 16 6h8" {K}/><path d="M30 25h14" {K}/>'
                  f'<circle cx="11" cy="25" r="3" {RF}/><circle cx="20" cy="25" r="3" {RF}/><circle cx="38" cy="19" r="2" {RF}/><circle cx="38" cy="31" r="2" {RF}/>'),
    # стопало, црвен палац: гихт
    "stopalo": (f'<path d="M13 4v27c0 6 3 10 9 10h17a4 4 0 0 0 0-8h-9c-4 0-6-2-7-5l-1-4V4" {W}/>'
                f'<path d="M33 33v8M28 33v8" {K}/><circle cx="38" cy="37" r="3.5" {RF}/><path d="M38 28.5v-3M44.5 31l2-2" {KR}/>'),
    # мишић (савијена рука): миозитис
    "misic": (f'<path d="M3 24h4M41 24h4" {K}/><path d="M7 24c6-11 28-11 34 0-6 11-28 11-34 0z" {W}/>'
              f'<path d="M13 21c7-3 15-3 22 0M12 24h24M13 27c7 3 15 3 22 0" {KR}/>'),
    # колено: артроза
    "koleno": (f'<path d="M18 4h12v13c0 2 3 3 3 5.5 0 3-4 4-9 4s-9-1-9-4c0-2.5 3-3.5 3-5.5z" {W}/>'
               f'<path d="M15 33c0-2.5 4-3.5 9-3.5s9 1 9 3.5c0 2-3 3-3 5V44H18v-6c0-2-3-3-3-5z" {W}/>'
               f'<path d="M17 28.2h14" fill="none" stroke="{R}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="2 3"/>'),
    # кост са порама: остеопороза
    "kost": (f'<path d="M15.5 12.5a4 4 0 1 0-5.6 4.7l18.4 18.4a4 4 0 1 0 4.7 5.6 4 4 0 1 0 5.6-4.7L20.2 18.1a4 4 0 1 0-4.7-5.6z" {W}/>'
             f'<circle cx="21" cy="22" r="1.5" {RF}/><circle cx="25" cy="25" r="1.8" {RF}/><circle cx="28" cy="29.5" r="1.4" {RF}/><circle cx="24.5" cy="30" r="1.2" {RF}/>'),
    # рамена: полимијалгија реуматика
    "ramena": (f'<circle cx="24" cy="12" r="6" {W}/><path d="M6 42v-4c0-9 6-15 18-15s18 6 18 15v4" {W}/>'
               f'<circle cx="11" cy="29" r="3.5" {RF}/><circle cx="37" cy="29" r="3.5" {RF}/>'),
    # кожа са плаковима: псоријазни артритис
    "koza": (f'<path d="M5 20c6-4 12 4 19 0s13 4 19 0v20H5z" {W}/><path d="M5 30h38" {K}/>'
             f'<ellipse cx="14" cy="23.5" rx="4" ry="2.2" {RF}/><ellipse cx="31" cy="24" rx="5" ry="2.4" {RF}/><circle cx="23" cy="36" r="2" fill="{C}"/>'),
    # шака са зглобовима: реуматоидни артритис
    "saka": (f'<path d="M14 42V14a3 3 0 0 1 6 0v12V10a3 3 0 0 1 6 0v16V12a3 3 0 0 1 6 0v15-9a3 3 0 0 1 6 0v12c0 8-5 12-12 12z" {W}/>'
             f'<path d="M14 30l-4-6a3 3 0 0 0-5 3l6 10" {W}/>'
             f'<circle cx="17" cy="20" r="2.2" {RF}/><circle cx="23" cy="18" r="2.2" {RF}/><circle cx="29" cy="20" r="2.2" {RF}/>'),
    # прст и пахуља: системска склероза (Рејно)
    "prst": (f'<path d="M12 42V12a6 6 0 0 1 12 0v30" {W}/><path d="M12.6 15a6 6 0 0 1 10.8 0V12a6 6 0 0 0-10.8 0z" {RF}/>'
             f'<path d="M12 25h12" {K}/>'
             f'<path d="M36 9v14M30 12.5l12 7M30 19.5l12-7" {KR}/>'),
    # лептир: лупус
    "leptir": (f'<path d="M24 20c-3-8-11-13-16-10-4 3-1 11 7 12-6 2-8 8-4 11 4 2 10-3 13-10z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
               f'<path d="M24 20c3-8 11-13 16-10 4 3 1 11-7 12 6 2 8 8 4 11-4 2-10-3-13-10z" {W}/>'
               f'<path d="M24 16v22M22 13l2 3 2-3" {K}/>'),
    # око и кап: Сјогренов синдром
    "oko": (f'<path d="M4 21c5-7 12-11 20-11s15 4 20 11c-5 7-12 11-20 11S9 28 4 21z" {W}/><circle cx="24" cy="21" r="5.5" {K}/>'
            f'<circle cx="24" cy="21" r="2" fill="{C}"/><path d="M33 33s-4 5-4 7.5a4 4 0 0 0 8 0C37 38 33 33 33 33z" {RF}/>'),
    # особа са болним тачкама: фибромијалгија
    "tacke": (f'<circle cx="24" cy="9" r="5" {W}/><path d="M16 43V26c0-5 3-9 8-9s8 4 8 9v17" {W}/><path d="M16 24l-6 11M32 24l6 11" {K}/>'
              f'<circle cx="19" cy="21" r="2.2" {RF}/><circle cx="29" cy="21" r="2.2" {RF}/><circle cx="20" cy="32" r="2.2" {RF}/><circle cx="28" cy="32" r="2.2" {RF}/><circle cx="24" cy="39" r="2.2" {RF}/>'),
})

NAZIVI.update({
    "uput": "Упут", "dom-zdravlja": "Дом здравља", "kalendar": "Календар", "ekran": "Монитор (преглед)", "sat": "Сат",
    "torba": "Торба", "poseta": "Посете (особе)", "dokumenta": "Лична карта", "nalazi": "Налази", "lek": "Лек",
    "beleska": "Белешка", "pitanja": "Питања", "spric": "Шприц", "pluca": "Плућа", "odluka": "Одлука (квачица)",
    "pracenje": "Праћење (графикон)", "stit": "Штит", "apoteka": "Апотека (бочица)",
    "kicma": "Кичма", "krvni-sud": "Крвни суд", "stopalo": "Стопало", "misic": "Мишић", "koleno": "Колено", "kost": "Кост",
    "ramena": "Рамена", "koza": "Кожа", "saka": "Шака", "prst": "Прст и хладноћа", "leptir": "Лептир", "oko": "Око и кап",
    "tacke": "Болне тачке",
})


# ---- друга серија: биолошка терапија (преузимање), ценовник, боравак у болници, права пацијената, лекари
IKONE.update({
    # пацијент лично: особа са личном картом
    "osoba": (f'<circle cx="20" cy="14" r="7" {W}/><path d="M6 42v-3a14 14 0 0 1 22-11.5" {W}/>'
              f'<rect x="26" y="28" width="18" height="13" rx="2" fill="{R}" stroke="{C}" stroke-width="2"/><path d="M30 33h10M30 37h6" fill="none" stroke="{B}" stroke-width="2" stroke-linecap="round"/>'),
    # члан уже породице: одрасли и дете
    "porodica": (f'<circle cx="17" cy="12" r="6" {W}/><path d="M5 42v-6a12 12 0 0 1 24 0v6" {W}/>'
                 f'<circle cx="35" cy="22" r="4.5" {RF}/><path d="M28 42v-3a7 7 0 0 1 14 0v3" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'),
    # старатељ: особа и штит
    "staratelj": (f'<circle cx="18" cy="13" r="6.5" {W}/><path d="M5 42v-4a13 13 0 0 1 21-10" {W}/>'
                  f'<path d="M35 23l8 3v6c0 5-3.5 8.5-8 10.5-4.5-2-8-5.5-8-10.5v-6z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'),
    # чување и превоз лека: ручни фрижидер са пахуљом
    "hladno": (f'<path d="M18 12v-3a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v3" {K}/><rect x="6" y="12" width="36" height="29" rx="3" {W}/>'
               f'<path d="M6 20h36" {K}/><path d="M24 24v14M18 27.5l12 7M18 34.5l12-7" {KR}/>'),
    # када терапија неће бити издата: лист са црвеним X
    "zabrana": (f'<path d="M12 6h17l9 9v25a2 2 0 0 1-2 2H12a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z" {W}/><path d="M29 6v9h9" {K}/>'
                f'<path d="M18 22l12 12M30 22L18 34" fill="none" stroke="{R}" stroke-width="3" stroke-linecap="round"/>'),
    # правни основ, права: вага
    "vaga": (f'<path d="M24 7v33M15 41h18M10 13h28" {K}/><circle cx="24" cy="8" r="2.4" {RF}/>'
             f'<path d="M10 13L4 27h12zM38 13l-6 14h12z" {K}/><path d="M4 27a6 6 0 0 0 12 0z" {W}/><path d="M32 27a6 6 0 0 0 12 0z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'),
    # без упута: новчаница и кованица
    "novac": (f'<rect x="4" y="12" width="32" height="20" rx="2.5" {W}/><circle cx="20" cy="22" r="4.5" {K}/><path d="M9 17v10M31 17v10" {K}/>'
              f'<circle cx="35" cy="33" r="8" fill="{R}" stroke="{C}" stroke-width="2"/><path d="M35 29v8" fill="none" stroke="{B}" stroke-width="2" stroke-linecap="round"/>'),
    # плаћање: платна картица
    "kartica": (f'<rect x="5" y="11" width="38" height="26" rx="3" {W}/><path d="M5 18h38" {K}/><path d="M5 18h38v5H5z" fill="{C}"/>'
                f'<rect x="10" y="28" width="9" height="5" rx="1.2" {RF}/><path d="M27 31h10" {K}/>'),
    # пријем: врата и стрелица унутра
    "ulaz": (f'<path d="M22 6h16a2 2 0 0 1 2 2v32a2 2 0 0 1-2 2H22" {W}/><path d="M22 42V6" {K}/>'
             f'<path d="M4 24h20M17 17l7 7-7 7" fill="none" stroke="{R}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'),
    # излазак из болнице: врата и стрелица напоље
    "izlaz": (f'<path d="M26 6H10a2 2 0 0 0-2 2v32a2 2 0 0 0 2 2h16z" {W}/><circle cx="21" cy="25" r="1.6" fill="{C}"/>'
              f'<path d="M24 24h20M37 17l7 7-7 7" fill="none" stroke="{R}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'),
    # дан на одељењу: тањир и прибор (оброци)
    "obrok": (f'<circle cx="24" cy="25" r="13" {W}/><circle cx="24" cy="25" r="7" fill="{R}"/>'
              f'<path d="M5 9v9a3 3 0 0 0 3 3v19M8 9v8M11 9v9a3 3 0 0 1-3 3" {K}/><path d="M41 40V9c-3 2-4 6-4 11h4" {K}/>'),
    # превоз: санитетско возило
    "vozilo": (f'<path d="M4 33V15a2 2 0 0 1 2-2h22v20M28 19h8l7 8v6h-4" {W}/><path d="M4 33h6M18 33h13" {K}/>'
               f'<circle cx="14" cy="34" r="4" {W}/><circle cx="35" cy="34" r="4" {W}/>'
               f'<path d="M14 18h3v3h3v3h-3v3h-3v-3h-3v-3h3z" {RF}/>'),
    # коме се обратити: телефонска слушалица
    "telefon": (f'<path d="M14 6l6 1 3 9-4 3c2 5 5 8 10 10l3-4 9 3 1 6c0 4-3 7-7 7C22 41 7 26 7 13c0-4 3-7 7-7z" {W}/>'
                f'<path d="M30 6a12 12 0 0 1 12 12M30 12a6 6 0 0 1 6 6" {KR}/>'),
    # приговор: коверат
    "pismo": (f'<rect x="5" y="11" width="38" height="27" rx="3" {W}/><path d="M6 13l18 14 18-14" {K}/>'
              f'<circle cx="38" cy="13" r="6" {RF}/><path d="M38 10v3.5" fill="none" stroke="{B}" stroke-width="2" stroke-linecap="round"/><circle cx="38" cy="16.3" r="1.1" fill="{B}"/>'),
    # утврђивање чињеница: лупа
    "lupa": (f'<circle cx="20" cy="20" r="12" {W}/><path d="M29 29l12 12" fill="none" stroke="{C}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M14 20h12M14 15h8M14 25h6" {KR}/>'),
    # институција: зграда са стубовима
    "zgrada": (f'<path d="M4 17L24 6l20 11z" {W}/><path d="M7 41h34M5 44h38" {K}/>'
               f'<path d="M11 21v16M19 21v16M29 21v16M37 21v16" {K}/><circle cx="24" cy="13" r="2" {RF}/>'),
    # похвале и предлози: срце
    "srce": (f'<path d="M24 41S6 30 6 17a9 9 0 0 1 18-3 9 9 0 0 1 18 3c0 13-18 24-18 24z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
             f'<path d="M13 17a4 4 0 0 1 4-4" fill="none" stroke="{B}" stroke-width="2" stroke-linecap="round"/>'),
    # лекар (место за фотографију): особа у мантилу са слушалицама
    "lekar": (f'<path d="M10 41c0-8 6-13 14-13s14 5 14 13A22 22 0 0 1 10 41z" {W}/><circle cx="24" cy="17" r="7.5" {W}/>'
              f'<path d="M20.5 28.5l3.5 6 3.5-6" {K}/><path d="M17 30v5a3 3 0 0 0 6 0" {KR}/><path d="M31 30v4.5" {KR}/><circle cx="31" cy="36.5" r="2.2" {RF}/>'),
})

NAZIVI.update({
    "osoba": "Особа са личном картом", "porodica": "Породица", "staratelj": "Старатељ (особа и штит)", "hladno": "Чување на хладном",
    "zabrana": "Лист са X", "vaga": "Вага (право)", "novac": "Новац", "kartica": "Платна картица", "ulaz": "Улаз", "izlaz": "Излаз",
    "obrok": "Оброк", "vozilo": "Санитетско возило", "telefon": "Телефон", "pismo": "Коверат", "lupa": "Лупа", "zgrada": "Институција",
    "srce": "Срце", "lekar": "Лекар",
})


# ---- трећа серија: контакт (управа и немедицинске службе)
IKONE.update({
    # кабинет директора: актовка
    "aktovka": (f'<path d="M18 14v-3a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v3" {K}/><rect x="5" y="14" width="38" height="26" rx="3" {W}/>'
                f'<path d="M5 25h38" {K}/><rect x="20" y="22" width="8" height="6" rx="1.5" {RF}/>'),
    # главна сестра: капа са крстом
    "sestra": (f'<path d="M8 30V16c5-5 11-7 16-7s11 2 16 7v14z" {W}/><path d="M8 30h32v6H8z" {W}/>'
               f'<path d="M22 14h4v4h4v4h-4v4h-4v-4h-4v-4h4z" {RF}/>'),
    # јавне набавке: корпа
    "korpa": (f'<path d="M3 8h6l5 22h24l4-15H12" {W}/><path d="M14 30l-2 5h28" {K}/>'
              f'<circle cx="17" cy="40" r="3" {W}/><circle cx="35" cy="40" r="3" {W}/><path d="M18 21h18" {KR}/>'),
    # односи с јавношћу: мегафон
    "megafon": (f'<path d="M6 19h8l20-10v30L14 29H6z" {W}/><path d="M14 19v10" {K}/><path d="M12 29l3 11h5l-2-10" {K}/>'
                f'<path d="M39 18a8 8 0 0 1 0 12" {KR}/><path d="M42 13a14 14 0 0 1 0 22" {KR}/>'),
    # фактурисање: рачун
    "racun": (f'<path d="M11 5h26v38l-4.3-3-4.4 3-4.3-3-4.4 3-4.3-3-4.3 3z" {W}/><path d="M16 13h16M16 19h16M16 25h9" {K}/>'
              f'<path d="M26 32h6" fill="none" stroke="{R}" stroke-width="3" stroke-linecap="round"/>'),
    # техничка служба: кључ
    "alat": (f'<path d="M30 6a9 9 0 0 0-8.5 12L7 32.5a4 4 0 0 0 5.7 5.7L27.3 23.6A9 9 0 0 0 39.5 14l-5.3 5.3-5-1-1-5L33.5 8A9 9 0 0 0 30 6z" {W}/>'
             f'<circle cx="10.5" cy="35" r="2.2" {RF}/><path d="M33 33h8M37 29v8" {KR}/>'),
    # како до нас: ознака на мапи
    "lokacija": (f'<path d="M6 14l11-5 14 5 11-5v27l-11 5-14-5-11 5z" {W}/><path d="M17 9v27M31 14v27" {K}/>'
                 f'<path d="M24 31s-7-7-7-12a7 7 0 0 1 14 0c0 5-7 12-7 12z" fill="{R}" stroke="{C}" stroke-width="2" stroke-linejoin="round"/>'
                 f'<circle cx="24" cy="19" r="2.4" fill="{B}"/>'),
})

NAZIVI.update({"aktovka": "Актовка (управа)", "sestra": "Капа сестре", "korpa": "Корпа (набавке)", "megafon": "Мегафон",
               "racun": "Рачун", "alat": "Кључ (техника)", "lokacija": "Мапа"})


# ---- почетна: вести и огласи
IKONE["novine"] = (f'<path d="M10 8h30a2 2 0 0 1 2 2v28a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V12" {W}/><path d="M6 14h4v24" {K}/>'
                   f'<rect x="15" y="14" width="10" height="9" rx="1.2" {RF}/><path d="M29 15h8M29 21h8M15 28h22M15 34h16" {K}/>')
NAZIVI["novine"] = "Новине"


# интерна акта: фасцикла са параграфом
IKONE["fascikla"] = (f'<path d="M5 12a2 2 0 0 1 2-2h11l4 4h19a2 2 0 0 1 2 2v22a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2z" {W}/><path d="M5 19h38" {K}/>'
                     f'<path d="M27 24.5a3 3 0 1 0-4.5 2.6l3 1.6a3 3 0 1 1-4.5 2.6M24 27.6a2.6 2.6 0 0 0 0 4.6" fill="none" stroke="{R}" stroke-width="2.2" stroke-linecap="round"/>')
NAZIVI["fascikla"] = "Фасцикла (акта)"


def ikona(ime, klasa="odeljenje-ikona"):
    """Иконица за картицу, корак, службу или наслов (украсна, читач екрана је прескаче јер наслов већ каже све)."""
    if ime not in IKONE:
        return ""
    return (f'<svg class="{klasa}" viewBox="0 0 48 48" width="48" height="48" aria-hidden="true" focusable="false">'
            f'{_pozadina(ime)}{IKONE[ime]}</svg>')
