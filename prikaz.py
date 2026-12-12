"""Панел „Приказ и приступачност” (по узору на нови ОРС сајт, stefanbaleksic/ors-website, build.py PRIKAZ_PROZOR).

Опције: брзи избор (Слабији вид, Дислексија, Мигрена, Ограничена покретљивост руку, Старије особе), величина текста,
фонт за дислексију, читљив фонт (Andika, има ћирилицу), већи размак, поравнање лево, тамни режим, висок контраст,
истакнути линкови, режими вида (филтери боја), смањи покрете, већи курсор, већа дугмад и линкови, режим читања,
лењир, маска за читање, читање наглас, објашњења појмова, сакриј слике, „Врати подразумевано” и пријава проблема.

Опције су класе на <html>; избор се памти у localStorage прегледача (кључеви ri-*), не шаље се никоме.
Ћирилица је основа, латиница се прави сама (build.py, strana_latinicom), енглески текст је у PREVOD_EN.
"""

# Скрипта у <head>: примењује сачуване опције пре првог приказа (да страница не „трепне”).
# Њен SHA-256 иде у Content-Security-Policy (build.py, _headers), па се мења само заједно са build-ом.
GLAVA_SKRIPTA = (
    "(function(){var d=document.documentElement,c=d.classList;c.add('js');try{"
    "var g=function(k){return localStorage.getItem(k)},t=g('ri-tema'),v=g('ri-velicina');"
    "if(t==='tamna')d.setAttribute('data-theme','dark');else if(t==='svetla')d.setAttribute('data-theme','light');"
    "if(v==='1')c.add('veci-tekst');if(v==='2'||v==='3')c.add('najveci-tekst');if(v==='3')c.add('ogroman-tekst');"
    "var o={'ri-disleksija':'disleksija','ri-kontrast':'visok-kontrast','ri-razmak':'razmak','ri-levo':'levo',"
    "'ri-linkovi':'istaknuti-linkovi','ri-mirno':'mirno','ri-kursor':'veliki-kursor','ri-lenjir':'lenjir-ukljucen',"
    "'ri-slike':'bez-slika','ri-citanje':'rezim-citanja','ri-citljiv':'citljiv-font','ri-mete':'velike-mete',"
    "'ri-naglas':'naglas','ri-maska':'maska-ukljucena','ri-pojmovi':'pojmovi-otvoreni'};for(var k in o)if(g(k)==='1')c.add(o[k]);"
    "var w=g('ri-vid');if(w&&/^[a-z-]+$/.test(w))c.add('vid-'+w);"
    "var m=g('ri-mirno');if(m==='0')c.add('pokreti');"
    "else if(m===null&&window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)c.add('mirno')"
    "}catch(e){}})()"
)

# Иконица приступачности (фигура у кругу), иста као на ОРС-у
IKONA = ('<svg class="icon ikona-pristupacnost" aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" '
         'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
         '<circle cx="12" cy="12" r="10.1"/><circle cx="12" cy="6.9" r="1.35" fill="currentColor" stroke="none"/>'
         '<path d="M7 9.6 12 10.6 17 9.6M12 10.6v3.6M12 14.2l-2.6 4.3M12 14.2l2.6 4.3"/></svg>')

# Иконице за брзи избор (у плочици као на картицама почетне, .icon-tile)
IKONE_PROFILA = {
    "vid": '<path d="M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8Z"/><circle cx="8" cy="8" r="2.25"/>',
    "disleksija": '<path d="M1.75 12.5 4.5 3.5l2.75 9M2.7 9.5h3.6M9.75 7.25c.4-.9 1.2-1.4 2.2-1.4 1.4 0 2.3.9 2.3 2.3v4.35M14.25 9.9c-2.9 0-4.5.6-4.5 1.6 0 .7.6 1.1 1.5 1.1 1.7 0 3-1 3-2.7"/>',
    "migrena": '<path d="M2 5.5c1.5-1.5 3-1.5 4.5 0s3 1.5 4.5 0 2.5-1.2 3-.8M2 10.5c1.5-1.5 3-1.5 4.5 0s3 1.5 4.5 0 2.5-1.2 3-.8"/>',
    # шака (длан са прстима): ограничена покретљивост руку
    "ruke": '<path d="M5.5 8V3.25a1 1 0 0 1 2 0V7.5M7.5 7V2.25a1 1 0 0 1 2 0V7.5M9.5 7.25V3.25a1 1 0 0 1 2 0V9.5c0 2.75-1.75 4.75-4.25 4.75-1.6 0-2.7-.8-3.5-2.1L2.4 9.9a1 1 0 0 1 1.6-1.15L5.5 10.25V8"/>',
    # наочаре: старије особе
    "stariji": '<circle cx="4.25" cy="9.5" r="2.75"/><circle cx="11.75" cy="9.5" r="2.75"/><path d="M7 9.25c.6-.5 1.4-.5 2 0M1.5 9 2.5 4.5h1.5M14.5 9l-1-4.5H12"/>',
}


def _ikona_profila(ime):
    return ('<span class="icon-tile" aria-hidden="true"><svg class="icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
            f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" focusable="false">{IKONE_PROFILA[ime]}</svg></span>')


# Матрице за далтонизам (исте као на ОРС-у); филтер на <html> их користи преко url(#...)
SVG_FILTERI = ('<svg class="vid-filteri" aria-hidden="true" focusable="false" width="0" height="0">'
               '<filter id="vid-crveno-zelena"><feColorMatrix type="matrix" values="1 0 0 0 0 0.1628 0.725 0.1122 0 0 0.4547 -0.6454 1.1907 0 0 0 0 0 1 0"/></filter>'
               '<filter id="vid-plavo-zuta"><feColorMatrix type="matrix" values="0.7412 -0.4072 0.666 0 0 0.0751 0.5852 0.3397 0 0 0 0 1 0 0 0 0 0 1 0"/></filter></svg>')

T_CIR = {
    "naslov": "Приказ и приступачност", "zatvori": "Затвори подешавања приказа", "dugme_kratko": "Приказ",
    "g_profili": "Брзи избор", "profili_opis": "Један клик укључи више опција одједном. Сваку можете после променити и сами.",
    "p_vid": ("Слабији вид", "Много већи текст, висок контраст, истакнути линкови, већи курсор", "Укључен је брзи избор Слабији вид."),
    "p_disleksija": ("Дислексија", "Фонт за дислексију, већи размак, поравнање лево, лењир", "Укључен је брзи избор Дислексија."),
    "p_migrena": ("Мигрена и вртоглавица", "Без покрета, пригушене боје, без слика", "Укључен је брзи избор Мигрена и вртоглавица."),
    "p_ruke": ("Ограничена покретљивост руку", "Већа дугмад и линкови, већи курсор и јачи фокус, без покрета", "Укључен је брзи избор Ограничена покретљивост руку."),
    "p_stariji": ("Старије особе", "Већи текст, читљив фонт, већи размак, истакнути линкови, већи курсор", "Укључен је брзи избор Старије особе."),
    "profil_iskljucen": "Брзи избор је искључен.",
    "g_tekst": "Текст", "velicina": "Величина текста", "v0": "Обична", "v1": "Већа", "v2": "Много већа", "v3": "Највећа",
    "disleksija": "Фонт за дислексију", "disleksija_napomena": "Фонт има само латинична слова; ћирилица остаје у обичном фонту",
    "citljiv": ("Читљив фонт", "Јаснија слова, лако се разликују I, l и 1 (ћирилица и латиница)"),
    "razmak": ("Већи размак", "Више простора између редова, речи и слова"),
    "levo": ("Поравнање лево", "Сав текст поравнат уз леву ивицу"),
    "g_boje": "Боје",
    "tema": ("Тамни режим", "Светла слова на тамној позадини"),
    "kontrast": ("Висок контраст", "Јаче боје текста и ивица"),
    "linkovi": ("Истакнути линкови", "Сви линкови подвучени и подебљани"),
    "g_vid": "Режими вида", "vid_opis": "Филтер боја за целу страницу, за различите проблеме са видом",
    "vidovi": [("", "Обичне боје", ""), ("sivo", "Црно-бело", "Без боја, за слабије разликовање боја"),
               ("prigusene", "Пригушене боје", "За осетљивост на светло и мигрену"),
               ("tople", "Топлије боје", "Мање плавог светла, лакше за уморне очи"),
               ("jace", "Јаче боје", "За слабији вид и бледу слику"),
               ("crveno-zelena", "Црвена и зелена", "За далтонизам: лакше разликовање црвене и зелене"),
               ("plavo-zuta", "Плава и жута", "За далтонизам: лакше разликовање плаве и жуте")],
    "g_kretanje": "Кретање и фокус",
    "mirno": ("Смањи покрете", "Без анимација и клизања, помаже код вртоглавице и мигрене"),
    "kursor": ("Већи курсор и јачи фокус", "Крупнији показивач миша и дебљи оквир око изабраног елемента"),
    "mete": ("Већа дугмад и линкови", "Лакши клик и додир: већа поља и више места између линкова"),
    "g_citanje": "Читање",
    "citanje": ("Режим читања", "Сакрива мени и бочну колону, па остаје само текст"),
    "lenjir": ("Лењир за читање", "Светла трака прати миш или прст и истиче ред који читате"),
    "slike": ("Сакриј слике", "Мирнија страница и мање података на телефону"),
    "naglas": ("Читање наглас", "Уређај чита страницу или означени текст; ништа се не шаље на интернет"),
    "maska": ("Маска за читање", "Затамњује страницу осим неколико редова око миша или прста"),
    "pojmovi": ("Објашњења појмова", "Објашњења медицинских речи стално отворена у тексту"),
    "vrati": "Врати подразумевано", "vraceno": "Приказ је враћен на подразумевани.",
    "prijava": "Нешто не могу да прочитам или користим", "izlaz_citanja": "Изађи из режима читања",
    "izjava": "Изјава о приступачности",
}

T_EN = {
    "naslov": "Display and accessibility", "zatvori": "Close display settings", "dugme_kratko": "Display",
    "g_profili": "Quick presets", "profili_opis": "One click turns on several options at once. You can still change each of them yourself.",
    "p_vid": ("Low vision", "Much larger text, high contrast, highlighted links, larger cursor", "Low vision preset is on."),
    "p_disleksija": ("Dyslexia", "Dyslexia font, wider spacing, left alignment, reading ruler", "Dyslexia preset is on."),
    "p_migrena": ("Migraine and vertigo", "No motion, muted colours, no images", "Migraine and vertigo preset is on."),
    "p_ruke": ("Limited hand mobility", "Larger buttons and links, larger cursor and stronger focus, no motion", "Limited hand mobility preset is on."),
    "p_stariji": ("Older adults", "Larger text, readable font, wider spacing, highlighted links, larger cursor", "Older adults preset is on."),
    "profil_iskljucen": "Preset is off.",
    "g_tekst": "Text", "velicina": "Text size", "v0": "Normal", "v1": "Larger", "v2": "Much larger", "v3": "Largest",
    "disleksija": "Dyslexia font", "disleksija_napomena": "",
    "citljiv": ("Readable font", "Clearer letters, easy to tell I, l and 1 apart"),
    "razmak": ("Wider spacing", "More space between lines, words and letters"),
    "levo": ("Align left", "All text aligned to the left edge"),
    "g_boje": "Colours",
    "tema": ("Dark mode", "Light text on a dark background"),
    "kontrast": ("High contrast", "Stronger text and border colours"),
    "linkovi": ("Highlight links", "All links underlined and bold"),
    "g_vid": "Vision modes", "vid_opis": "A colour filter for the whole page, for different vision needs",
    "vidovi": [("", "Normal colours", ""), ("sivo", "Greyscale", "No colours, for weaker colour perception"),
               ("prigusene", "Muted colours", "For light sensitivity and migraine"),
               ("tople", "Warmer colours", "Less blue light, easier on tired eyes"),
               ("jace", "Stronger colours", "For low vision and a faded image"),
               ("crveno-zelena", "Red and green", "Colour blindness: easier to tell red from green"),
               ("plavo-zuta", "Blue and yellow", "Colour blindness: easier to tell blue from yellow")],
    "g_kretanje": "Motion and focus",
    "mirno": ("Reduce motion", "No animations or smooth scrolling, helps with vertigo and migraine"),
    "kursor": ("Larger cursor and stronger focus", "Bigger mouse pointer and a thicker outline around the selected element"),
    "mete": ("Larger buttons and links", "Easier to click and tap: bigger targets and more space between links"),
    "g_citanje": "Reading",
    "citanje": ("Reading mode", "Hides the menu and side column so only the text remains"),
    "lenjir": ("Reading ruler", "A bright band follows the mouse or finger and highlights the line you read"),
    "slike": ("Hide images", "A calmer page and less data on your phone"),
    "naglas": ("Read aloud", "Your device reads the page or selected text; nothing is sent online"),
    "maska": ("Reading mask", "Darkens the page except a few lines around the mouse or finger"),
    "pojmovi": ("Term explanations", "Explanations of medical words always open in the text"),
    "vrati": "Reset to default", "vraceno": "Display has been reset to default.",
    "prijava": "I cannot read or use something", "izlaz_citanja": "Exit reading mode",
    "izjava": "Accessibility statement",
}


def _prekidac(opcija, ime, opis):
    return (f'<button type="button" class="pr-prekidac" data-opcija="{opcija}" aria-pressed="false">'
            f'<span class="pr-tekst"><span class="pr-ime">{ime}</span><span class="pr-opis">{opis}</span></span><span class="pr-toggle" aria-hidden="true"></span></button>')


def _profil(ime, t):
    naslov, opis, poruka = t
    return (f'<button type="button" class="pr-profil" data-profil="{ime}" data-poruka="{poruka}" aria-pressed="false">'
            f'{_ikona_profila(ime)}<span class="pr-tekst"><span class="pr-ime">{naslov}</span><span class="pr-opis">{opis}</span></span></button>')


def prozor(en=False, email="", izjava="pristupacnost.html"):
    """<dialog> са десне стране; страница остаје видљива па се промена види одмах."""
    t = T_EN if en else T_CIR
    jezik = ' lang="en"' if en else ""
    vidovi = "".join(
        f'<button type="button" data-vid="{k}" aria-pressed="{"true" if not k else "false"}"><span class="pr-radio" aria-hidden="true"></span>'
        f'<span class="pr-tekst"><span class="pr-ime">{ime}</span>' + (f'<span class="pr-opis">{opis}</span>' if opis else "") + '</span>'
        '<span class="pr-vid-uzorak" aria-hidden="true"></span></button>'
        for k, ime, opis in t["vidovi"])
    dis_opis = '<span class="disleksija-primer" data-notr lang="en">OpenDyslexic</span>'
    if t["disleksija_napomena"]:
        dis_opis += f'<span class="pr-opis-mala">{t["disleksija_napomena"]}</span>'
    return f'''<dialog class="prikaz-prozor" id="prikaz-prozor" aria-labelledby="pr-naslov"{jezik} data-lenis-prevent>
  <div class="pr-okvir">
    <div class="pr-zaglavlje">
      <h2 id="pr-naslov">{t["naslov"]}</h2>
      <button type="button" class="pr-zatvori" data-zatvori aria-label="{t["zatvori"]}"><svg class="icon" aria-hidden="true" focusable="false"><use href="#i-close"/></svg></button>
    </div>
    <div class="pr-telo">
      <section class="pr-grupa" aria-labelledby="pr-g-profili">
        <h3 id="pr-g-profili">{t["g_profili"]}</h3>
        <p class="pr-pomoc">{t["profili_opis"]}</p>
        <div class="pr-profili">{_profil("vid", t["p_vid"])}{_profil("disleksija", t["p_disleksija"])}{_profil("migrena", t["p_migrena"])}{_profil("ruke", t["p_ruke"])}{_profil("stariji", t["p_stariji"])}</div>
        <p class="pr-poruka-profil" hidden>{t["profil_iskljucen"]}</p>
      </section>
      <section class="pr-grupa" aria-labelledby="pr-g-tekst">
        <h3 id="pr-g-tekst">{t["g_tekst"]}</h3>
        <p class="pr-oznaka" id="pr-velicina">{t["velicina"]}</p>
        <div class="pr-segment" role="group" aria-labelledby="pr-velicina">
          <button type="button" data-velicina="0" aria-pressed="true"><span class="pr-a" aria-hidden="true" data-notr>A</span><span class="pr-a-ime">{t["v0"]}</span></button>
          <button type="button" data-velicina="1" aria-pressed="false"><span class="pr-a pr-a1" aria-hidden="true" data-notr>A+</span><span class="pr-a-ime">{t["v1"]}</span></button>
          <button type="button" data-velicina="2" aria-pressed="false"><span class="pr-a pr-a2" aria-hidden="true" data-notr>A++</span><span class="pr-a-ime">{t["v2"]}</span></button>
          <button type="button" data-velicina="3" aria-pressed="false"><span class="pr-a pr-a3" aria-hidden="true" data-notr>A+++</span><span class="pr-a-ime">{t["v3"]}</span></button>
        </div>
        {_prekidac("disleksija", t["disleksija"], dis_opis)}
        {_prekidac("citljiv", t["citljiv"][0], t["citljiv"][1] + '<span class="citljiv-primer" aria-hidden="true" data-notr>Аа Бб Ђђ · Il1 · Šš Đđ</span>')}
        {_prekidac("razmak", *t["razmak"])}
        {_prekidac("levo", *t["levo"])}
      </section>
      <section class="pr-grupa" aria-labelledby="pr-g-boje">
        <h3 id="pr-g-boje">{t["g_boje"]}</h3>
        {_prekidac("tema", *t["tema"])}
        {_prekidac("kontrast", *t["kontrast"])}
        {_prekidac("linkovi", *t["linkovi"])}
      </section>
      <section class="pr-grupa" aria-labelledby="pr-g-vid">
        <h3 id="pr-g-vid">{t["g_vid"]}</h3>
        <p class="pr-pomoc" id="pr-vid-opis">{t["vid_opis"]}</p>
        <div class="pr-vid" role="group" aria-labelledby="pr-g-vid" aria-describedby="pr-vid-opis">{vidovi}</div>
      </section>
      <section class="pr-grupa" aria-labelledby="pr-g-kretanje">
        <h3 id="pr-g-kretanje">{t["g_kretanje"]}</h3>
        {_prekidac("mirno", *t["mirno"])}
        {_prekidac("kursor", *t["kursor"])}
        {_prekidac("mete", *t["mete"])}
      </section>
      <section class="pr-grupa" aria-labelledby="pr-g-citanje">
        <h3 id="pr-g-citanje">{t["g_citanje"]}</h3>
        {_prekidac("naglas", *t["naglas"])}
        {_prekidac("citanje", *t["citanje"])}
        {_prekidac("lenjir", *t["lenjir"])}
        {_prekidac("maska", *t["maska"])}
        {"" if en else _prekidac("pojmovi", *t["pojmovi"])}
        {_prekidac("slike", *t["slike"])}
      </section>
    </div>
    <div class="pr-podnozje">
      <button type="button" class="btn btn-default pr-vrati">{t["vrati"]}</button>
      <p class="pr-linkovi"><a class="pr-prijava" data-prijava-problem href="mailto:{email}">{t["prijava"]}</a> <a href="{izjava}">{t["izjava"]}</a></p>
      <p class="pr-status sr-only" role="status"></p>
      <p class="pr-poruka" hidden>{t["vraceno"]}</p>
    </div>
  </div>
</dialog>'''


def dugme(en=False, kratko=False, klasa=""):
    """Дугме које отвара панел (горња трака: кратко „Приказ”, подножје: пун назив). Без JavaScript-а се сакрива."""
    t = T_EN if en else T_CIR
    jezik = ' lang="en"' if en else ""
    oznaka = f' aria-label="{t["naslov"]}"' if kratko else ""
    tekst = t["dugme_kratko"] if kratko else t["naslov"]
    return (f'<button type="button" class="prikaz-dugme {klasa}" aria-haspopup="dialog" aria-controls="prikaz-prozor" '
            f'aria-expanded="false"{oznaka}{jezik}>{IKONA}<span>{tekst}</span></button>')


def izlaz_citanja(en=False):
    t = T_EN if en else T_CIR
    jezik = ' lang="en"' if en else ""
    return f'<button type="button" class="btn btn-default izlaz-citanja" data-citanje-izlaz{jezik}>{t["izlaz_citanja"]}</button>'


# Читање наглас: трака при дну екрана, видљива кад је у панелу укључено „Читање наглас” (static/js/site.js).
# Користи само гласове инсталиране на уређају (speechSynthesis, localService), без спољних сервиса.
CITAC_CIR = {
    "oznaka": "Читање наглас", "slusaj": "Слушај", "pauza": "Пауза", "nastavi": "Настави", "stani": "Стани",
    "brzina": "Брзина", "brzine": "спора|обична|бржа", "iskljuci": "Искључи читање наглас",
    "spremno": "Притисните „Слушај” за читање странице. Ако прво означите део текста, чита се само тај део.",
    "glas": "Глас: {ime} (на вашем уређају).",
    "glas_hr": "Глас: {ime}, хрватски (на вашем уређају); српски глас није инсталиран.",
    "nema": ("На овом уређају нема гласа за српски или хрватски. Глас можете бесплатно додати у подешавањима: "
             "Android: Google претварање текста у говор, српски; iPhone и Mac: Приступачност, Изговорени садржај, Гласови, хрватски; "
             "Windows: Време и језик, Говор, хрватски."),
    "kraj": "Читање је завршено.",
}
CITAC_EN = {
    "oznaka": "Read aloud", "slusaj": "Listen", "pauza": "Pause", "nastavi": "Resume", "stani": "Stop",
    "brzina": "Speed", "brzine": "slow|normal|fast", "iskljuci": "Turn off read aloud",
    "spremno": "Press “Listen” to hear the page. If you select some text first, only that part is read.",
    "glas": "Voice: {ime} (on your device).", "glas_hr": "Voice: {ime} (on your device).",
    "nema": "There is no English voice on this device. You can add one in your system's speech or accessibility settings.",
    "kraj": "Finished reading.",
}

_IKONA_PUSTI = ('<svg class="icon citac-i-pusti" aria-hidden="true" focusable="false" viewBox="0 0 16 16"><path d="M4.5 2.75v10.5L13 8z" fill="currentColor"/></svg>'
                '<svg class="icon citac-i-pauza" aria-hidden="true" focusable="false" viewBox="0 0 16 16"><path d="M4 2.75h2.75v10.5H4zM9.25 2.75H12v10.5H9.25z" fill="currentColor"/></svg>')
_IKONA_STANI = '<svg class="icon" aria-hidden="true" focusable="false" viewBox="0 0 16 16"><rect x="3.5" y="3.5" width="9" height="9" rx="1" fill="currentColor"/></svg>'


def citac(en=False):
    t = CITAC_EN if en else CITAC_CIR
    jezik = ' lang="en"' if en else ""
    podaci = " ".join(f'data-t-{k}="{v}"' for k, v in t.items() if k in ("pauza", "nastavi", "slusaj", "glas", "glas_hr", "nema", "kraj", "spremno", "brzine"))
    return (f'<section class="citac" id="citac" aria-label="{t["oznaka"]}" hidden{jezik} {podaci}>'
            f'<div class="citac-dugmad">'
            f'<button type="button" class="btn btn-confirm citac-pusti" data-citac="pusti">{_IKONA_PUSTI}<span>{t["slusaj"]}</span></button>'
            f'<button type="button" class="btn btn-default" data-citac="stani" disabled>{_IKONA_STANI}<span>{t["stani"]}</span></button>'
            f'<button type="button" class="btn btn-default citac-brzina" data-citac="brzina">{t["brzina"]}: <span>{t["brzine"].split("|")[1]}</span></button>'
            f'<button type="button" class="btn btn-default citac-zatvori" data-citac="zatvori" aria-label="{t["iskljuci"]}">'
            '<svg class="icon" aria-hidden="true" focusable="false"><use href="#i-close"/></svg></button>'
            f'</div><p class="citac-status" role="status">{t["spremno"]}</p></section>')
