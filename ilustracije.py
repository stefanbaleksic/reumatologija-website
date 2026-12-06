"""Линијске иконе одељења (SVG), у стилу икона удружења ORS: црна линија, црвени детаљ, сиви круг у позадини.
Боје: црвена и сива са логотипа Института, црна из дизајн система."""
C, R, S, B = "#28272D", "#B5010C", "#E3E4E6", "#FFFFFF"
K = f'fill="none" stroke="{C}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
KR = f'fill="none" stroke="{R}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'


def _pozadina():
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

NAZIVI = {"ambulanta": "Амбуланта", "infuzija": "Инфузија", "rehabilitacija": "Рехабилитација", "laboratorija": "Лабораторија",
          "radiologija": "Радиологија", "krevet": "Болнички кревет", "deca": "Деца", "nauka": "Наука"}


def ikona(ime):
    """Иконица за картицу (украсна, читач екрана је прескаче јер наслов картице већ каже све)."""
    if ime not in IKONE:
        return ""
    return (f'<svg class="odeljenje-ikona" viewBox="0 0 48 48" width="48" height="48" aria-hidden="true" focusable="false">'
            f'{_pozadina()}{IKONE[ime]}</svg>')
