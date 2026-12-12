#!/usr/bin/env python3
"""Провера сајта пре објаве (покреће се после python3 build.py).

  python3 alati/provera.py          мртви унутрашњи линкови и сидра, наслови, alt текст, llms.txt и ARD манифест,
                                    301 за сваку страницу старог сајта
  python3 alati/provera.py --axe    + провера приступачности (axe-core) у светлој и тамној теми, на рачунару и телефону
  python3 alati/provera.py --tastatura  + рад тастатуром: Tab стиже до свега, фокус се види и није покривен,
                                         „Пређи на садржај”, мени, падајући подменији и панел „Приказ” (Esc)

За --axe и --tastatura једном у фолдеру alati/: npm install axe-core@4.10.2 playwright@1.49.1 && npx playwright install chromium
Враћа грешку (излазни код 1) ако нешто није у реду, па се ништа не објављује.
"""
import html.parser
import json
import os
import subprocess
import sys
import urllib.parse

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(KOREN, "dist")


class Citac(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.linkovi, self.idovi, self.h1, self.slike_bez_alt, self.naslovi = [], set(), 0, 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.idovi.add(a["id"])
        if tag == "a" and "href" in a:
            self.linkovi.append(a["href"])
        if tag == "h1":
            self.h1 += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.naslovi.append(int(tag[1]))
        if tag == "img" and "alt" not in a:
            self.slike_bez_alt += 1


def proveri_linkove():
    strane = {}
    for ime in os.listdir(DIST):
        if ime.endswith(".html"):
            c = Citac()
            with open(os.path.join(DIST, ime), encoding="utf-8") as f:
                c.feed(f.read())
            strane[ime] = c
    greske = []
    for ime, c in sorted(strane.items()):
        if c.h1 != 1:
            greske.append(f"{ime}: {c.h1} наслова h1 (треба тачно један)")
        if c.slike_bez_alt:
            greske.append(f"{ime}: {c.slike_bez_alt} слика без alt текста")
        for pre, posle in zip(c.naslovi, c.naslovi[1:]):
            if posle > pre + 1:
                greske.append(f"{ime}: прескочен ниво наслова (h{pre} па h{posle})")
                break
        for href in c.linkovi:
            if href.startswith(("http:", "https:", "mailto:", "tel:", "webcal:")):
                continue
            putanja, _, sidro = href.partition("#")
            cilj = urllib.parse.unquote(putanja).lstrip("/") or ime   # /vesti.xml: од корена сајта
            if cilj not in strane and not os.path.exists(os.path.join(DIST, cilj)):
                greske.append(f"{ime}: мртав линк {href}")
            elif sidro and cilj in strane and sidro not in strane[cilj].idovi:
                greske.append(f"{ime}: нема сидра #{sidro} на {cilj}")
    return strane, greske


AXE_SKRIPTA = r"""
const {chromium} = require('playwright');
const fs = require('fs');
(async () => {
  const [dist, strane] = [process.argv[2], JSON.parse(process.argv[3])];
  const axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
  const b = await chromium.launch();
  const out = [];
  for (const s of strane) for (const [w, h, tema] of [[1280, 900, 'light'], [1280, 900, 'dark'], [390, 844, 'light']]) {
    const p = await b.newPage({viewport: {width: w, height: h}, colorScheme: tema});
    await p.goto('file://' + dist + '/' + s);
    await p.addScriptTag({content: axe});
    const r = await p.evaluate(() => axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice']}));
    const sirina = await p.evaluate(() => document.documentElement.scrollWidth);
    if (sirina > w) out.push(`${s} (${w}px): страница је шира од екрана (${sirina}px)`);
    for (const v of r.violations) out.push(`${s} (${w}px, ${tema}): ${v.id} – ${v.help} [${v.nodes.length}] ${v.nodes.slice(0, 2).map(n => n.target.join(' ')).join(' | ')}`);
    await p.close();
  }
  /* Панел „Приказ и приступачност”: отворен, па режими који мењају боје и величину (prikaz.py, css/prikaz.css) */
  for (const s of strane.filter(x => ['index.html', 'en.html', 'kontakt.html', 'biolosko-lecenje.html'].includes(x))) for (const [w, tema] of [[1280, 'light'], [390, 'dark']]) {
    const p = await b.newPage({viewport: {width: w, height: 900}, colorScheme: tema});
    await p.goto('file://' + dist + '/' + s);
    await p.click('.prikaz-dugme-podnozje');
    for (const [opis, klase] of [['панел', ''], ['висок контраст', 'visok-kontrast'], ['слабији вид', 'najveci-tekst visok-kontrast istaknuti-linkovi mirno'],
                                 ['дислексија', 'disleksija razmak levo mirno'], ['читање', 'rezim-citanja bez-slika mirno'],
                                 ['руке', 'velike-mete veliki-kursor mirno'], ['старије особе', 'veci-tekst citljiv-font razmak istaknuti-linkovi veliki-kursor mirno'],
                                 ['највећа, наглас, појмови', 'najveci-tekst ogroman-tekst naglas pojmovi-otvoreni maska-ukljucena mirno']]) {
      await p.evaluate(k => { const h = document.documentElement; if (k) { h.classList.add(...k.split(' ')); ['ri-velicina', 'ri-naglas', 'ri-pojmovi'].forEach(d => document.dispatchEvent(new CustomEvent(d))); } }, klase);
      if (klase) await p.evaluate(() => document.getElementById('prikaz-prozor').close());
      /* клик на дугме у подножју спусти страницу: враћа се на врх и чека да се заврши улазак садржаја при скролу */
      await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(900);
      await p.addScriptTag({content: axe});
      const r = await p.evaluate(() => axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice']}));
      const sirina = await p.evaluate(() => document.documentElement.scrollWidth);
      if (sirina > w) out.push(`${s} (${w}px, ${opis}): страница је шира од екрана (${sirina}px)`);
      for (const v of r.violations) out.push(`${s} (${w}px, ${tema}, ${opis}): ${v.id} – ${v.help} [${v.nodes.length}] ${v.nodes.slice(0, 2).map(n => n.target.join(' ')).join(' | ')}`);
      if (klase) await p.evaluate(k => { document.documentElement.classList.remove(...k.split(' ')); ['ri-velicina', 'ri-naglas', 'ri-pojmovi'].forEach(d => document.dispatchEvent(new CustomEvent(d))); }, klase);
    }
    await p.close();
  }
  await b.close();
  console.log(JSON.stringify(out));
})();
"""


def proveri_axe(strane):
    alati = os.path.dirname(os.path.abspath(__file__))
    skripta = os.path.join(alati, ".axe-provera.cjs")
    with open(skripta, "w", encoding="utf-8") as f:
        f.write(AXE_SKRIPTA)
    try:
        r = subprocess.run(["node", skripta, DIST, json.dumps(sorted(strane))], cwd=alati,
                           capture_output=True, text=True, timeout=600)
    finally:
        os.remove(skripta)
    if r.returncode != 0:
        return [f"axe се није покренуо: {r.stderr.strip()[-400:]}"]
    return json.loads(r.stdout.strip().splitlines()[-1])


TASTATURA_SKRIPTA = r"""
const {chromium} = require('playwright');
(async () => {
  const [dist, strane] = [process.argv[2], JSON.parse(process.argv[3])];
  const b = await chromium.launch();
  const out = [];
  const opis = h => h.replace(/\s+/g, ' ').slice(0, 70);
  for (const s of strane) for (const [w, h] of [[1280, 900], [390, 844]]) {
    const gde = `${s} (${w}px)`;
    const p = await b.newPage({viewport: {width: w, height: h}, reducedMotion: 'reduce'});
    await p.goto('file://' + dist + '/' + s);
    await p.waitForTimeout(150);
    /* шта би тастатура требало да достигне: видљиви линкови, дугмад и поља; изглед сваког пре фокуса */
    const ocekivano = await p.evaluate(() => {
      const sel = 'a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';
      const stil = el => { const c = getComputedStyle(el); return [c.outlineStyle, c.outlineWidth, c.outlineColor, c.boxShadow, c.backgroundColor, c.borderColor, c.textDecorationLine, c.color].join('|'); };
      let i = 0;
      return [...document.querySelectorAll(sel)].filter(el => {
        if (el.tabIndex < 0 || el.closest('[inert], dialog:not([open]), [hidden]')) return false;
        const d = el.closest('details:not([open])'); if (d && el.parentElement !== d) return false;   // у затвореном <details> (подножје на телефону)
        const r = el.getBoundingClientRect(), c = getComputedStyle(el);
        return r.width > 0 && r.height > 0 && c.visibility !== 'hidden';
      }).map(el => { el.dataset.kt = ++i; el.dataset.ktStil = stil(el); return {i, opis: (el.tagName + ' ' + (el.getAttribute('aria-label') || el.textContent || el.name || '')).trim()}; });
    });
    const posecene = new Set();
    let prvi = null;
    for (let k = 0; k < ocekivano.length + 15; k++) {
      await p.keyboard.press('Tab');
      const f = await p.evaluate(() => {
        const el = document.activeElement;
        if (!el || el === document.body) return {telo: true};
        const r = el.getBoundingClientRect(), c = getComputedStyle(el);
        const stil = [c.outlineStyle, c.outlineWidth, c.outlineColor, c.boxShadow, c.backgroundColor, c.borderColor, c.textDecorationLine, c.color].join('|');
        const vidljiv = c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0 || c.boxShadow !== 'none' || (el.dataset.ktStil && el.dataset.ktStil !== stil);
        /* да ли је средина елемента покривена нечим другим (лепљиво заглавље, банер) */
        let pokriven = false;
        if (r.height > 0 && r.top >= 0 && r.bottom <= innerHeight) {
          const t = document.elementFromPoint(Math.min(Math.max(r.left + r.width / 2, 0), innerWidth - 1), r.top + r.height / 2);
          pokriven = !!t && !el.contains(t) && !t.contains(el) && !(el.labels && [...el.labels].some(l => l.contains(t)));
        }
        return {kt: el.dataset.kt || null, opis: (el.tagName + ' ' + (el.getAttribute('aria-label') || el.textContent || '')).trim(),
                skip: el.classList.contains('skip'), velicina: r.width > 0 && r.height > 0, vidljiv, pokriven,
                vanEkrana: r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth};
      });
      if (k === 0 && !f.skip) out.push(`${gde}: први Tab није „Пређи на садржај” (${opis(f.opis || 'body')})`);
      if (f.telo) { if (k > 0) break; else continue; }
      const kljuc = f.kt || f.opis;
      if (prvi === null) prvi = kljuc; else if (kljuc === prvi) break;   // фокус се вратио на почетак: прошли смо целу страницу
      if (posecene.has(kljuc)) continue;
      posecene.add(kljuc);
      if (!f.velicina || f.vanEkrana) out.push(`${gde}: фокус је на елементу који се не види (${opis(f.opis)})`);
      else if (!f.vidljiv) out.push(`${gde}: не види се где је фокус (${opis(f.opis)})`);
      else if (f.pokriven) out.push(`${gde}: фокусирани елемент је покривен (${opis(f.opis)})`);
    }
    for (const o of ocekivano) if (!posecene.has(String(o.i))) out.push(`${gde}: Tab не стиже до ${opis(o.opis)}`);

    /* „Пређи на садржај”: Enter премешта фокус у <main> */
    await p.goto('file://' + dist + '/' + s); await p.waitForTimeout(100);
    await p.keyboard.press('Tab'); await p.keyboard.press('Enter');
    if (!await p.evaluate(() => { const m = document.getElementById('sadrzaj'); return !!m && m.contains(document.activeElement); }))
      out.push(`${gde}: „Пређи на садржај” не помера фокус на садржај`);

    if (w > 900) {
      /* падајући подменији: Enter отвара, Tab улази у подмени, Esc затвара и враћа фокус на дугме */
      const n = await p.locator('#glavna-navigacija button[aria-controls]').count();
      for (let i = 0; i < n; i++) {
        const d = p.locator('#glavna-navigacija button[aria-controls]').nth(i);
        if (!await d.isVisible()) continue;
        await d.focus(); await p.keyboard.press('Enter');
        const id = await d.getAttribute('aria-controls');
        if (await d.getAttribute('aria-expanded') !== 'true' || !await p.locator('#' + id).isVisible()) { out.push(`${gde}: Enter не отвара подмени ${id}`); continue; }
        await p.keyboard.press('Tab');
        if (!await p.evaluate(id => document.getElementById(id).contains(document.activeElement), id)) out.push(`${gde}: Tab после отварања не улази у подмени ${id}`);
        await p.keyboard.press('Escape');
        if (await d.getAttribute('aria-expanded') !== 'false' || await p.locator('#' + id).isVisible()) out.push(`${gde}: Esc не затвара подмени ${id}`);
        if (!await p.evaluate(id => document.activeElement === document.querySelector(`[aria-controls="${id}"]`), id)) out.push(`${gde}: после Esc фокус није на дугмету подменија ${id}`);
      }
    } else {
      /* мени на телефону: Enter отвара, Esc затвара и враћа фокус на дугме */
      const t = p.locator('.nav-toggle');
      if (await t.isVisible()) {
        await t.focus(); await p.keyboard.press('Enter');
        if (await t.getAttribute('aria-expanded') !== 'true' || !await p.locator('#glavna-navigacija').isVisible()) out.push(`${gde}: Enter не отвара мени`);
        else {
          await p.keyboard.press('Escape');
          if (await t.getAttribute('aria-expanded') !== 'false') out.push(`${gde}: Esc не затвара мени`);
          if (!await p.evaluate(() => document.activeElement === document.querySelector('.nav-toggle'))) out.push(`${gde}: после Esc фокус није на дугмету „Мени”`);
        }
      }
    }

    /* панел „Приказ”: отвара се тастатуром, фокус остаје у прозору, Esc га затвара и враћа фокус */
    const dugme = p.locator('.prikaz-dugme-podnozje');
    if (await dugme.count() && await dugme.isVisible()) {
      await dugme.focus(); await p.keyboard.press('Enter'); await p.waitForTimeout(100);
      if (!await p.evaluate(() => document.getElementById('prikaz-prozor').open)) out.push(`${gde}: Enter не отвара панел „Приказ”`);
      else {
        for (let k = 0; k < 40; k++) await p.keyboard.press('Tab');
        if (!await p.evaluate(() => document.getElementById('prikaz-prozor').contains(document.activeElement))) out.push(`${gde}: фокус излази из отвореног панела „Приказ”`);
        await p.keyboard.press('Escape'); await p.waitForTimeout(400);
        if (await p.evaluate(() => document.getElementById('prikaz-prozor').open)) out.push(`${gde}: Esc не затвара панел „Приказ”`);
        else if (!await p.evaluate(() => document.activeElement && document.activeElement.classList.contains('prikaz-dugme-podnozje'))) out.push(`${gde}: после затварања панела фокус се не враћа на дугме`);
      }
    }
    await p.close();
  }
  await b.close();
  console.log(JSON.stringify(out));
})();
"""


def proveri_tastaturu(strane):
    alati = os.path.dirname(os.path.abspath(__file__))
    skripta = os.path.join(alati, ".tastatura-provera.cjs")
    with open(skripta, "w", encoding="utf-8") as f:
        f.write(TASTATURA_SKRIPTA)
    try:
        r = subprocess.run(["node", skripta, DIST, json.dumps(sorted(strane))], cwd=alati,
                           capture_output=True, text=True, timeout=1200)
    finally:
        os.remove(skripta)
    if r.returncode != 0:
        return [f"провера тастатуре се није покренула: {r.stderr.strip()[-400:]}"]
    return json.loads(r.stdout.strip().splitlines()[-1])


def proveri_preusmerenja(strane):
    """Свака страница старог WordPress сајта (alati/stari-sajt/stranice.json) има 301 на постојећу нову страницу
    (и сидро, ако га има), а dist/_redirects је у границама Cloudflare-а (2000 сталних и 100 правила са *)."""
    greske = []
    with open(os.path.join(KOREN, "src", "podaci", "preusmerenja.json"), encoding="utf-8") as f:
        mapa = json.load(f)["stranice"]
    with open(os.path.join(KOREN, "alati", "stari-sajt", "stranice.json"), encoding="utf-8") as f:
        stare = json.load(f)
    for s in stare:
        putanja = urllib.parse.unquote(urllib.parse.urlsplit(s["link"]).path).strip("/")
        if putanja and putanja not in mapa and urllib.parse.unquote(s["slug"]) not in mapa:
            greske.append(f"preusmerenja.json: нема нове адресе за стару страницу /{putanja}/")
    for stara, nova in mapa.items():
        cilj, _, sidro = nova.partition("#")
        ime = cilj + ".html"
        if ime not in strane:
            greske.append(f"preusmerenja.json: {stara} води на {nova}, а те странице нема")
        elif sidro and sidro not in strane[ime].idovi:
            greske.append(f"preusmerenja.json: {stara} води на {nova}, а нема сидра #{sidro}")
    with open(os.path.join(DIST, "_redirects"), encoding="utf-8") as f:
        redovi = [r for r in f.read().splitlines() if r.strip() and not r.startswith("#")]
    dinamicka = sum(1 for r in redovi if "*" in r.split()[0] or ":" in r.split()[0])
    if len(redovi) - dinamicka > 2000 or dinamicka > 100:
        greske.append(f"_redirects: {len(redovi) - dinamicka} сталних и {dinamicka} динамичких (Cloudflare прима 2000 и 100)")
    return greske


def proveri_agente():
    """llms.txt и ARD манифест по правилима које проверава Lighthouse (категорија Agentic Browsing)."""
    import re
    greske = []
    try:
        with open(os.path.join(DIST, "llms.txt"), encoding="utf-8") as f:
            t = f.read()
        if not re.search(r"^[^\S\r\n]*#[^\S\r\n]+.+", t, re.M):
            greske.append("llms.txt: нема наслова H1")
        if not re.search(r"\[[^\[\]\r\n]+\]\([^)\r\n]+\)", t):
            greske.append("llms.txt: нема линкова")
        for url in re.findall(r"\]\((https?://[^)\s]+)\)", t):
            put = urllib.parse.urlsplit(url).path.lstrip("/")
            if put.endswith((".md", ".txt", ".json", ".xml")) and not os.path.exists(os.path.join(DIST, put)):
                greske.append(f"llms.txt: нема фајла {put}")
    except OSError:
        greske.append("нема dist/llms.txt")
    try:
        with open(os.path.join(DIST, ".well-known", "ard.json"), encoding="utf-8") as f:
            ard = json.load(f)
        urn = re.compile(r"^urn:air:[a-zA-Z0-9.-]+:[^:]+(:[^:]+)?$")
        for i, s in enumerate(ard.get("entries") or [None]):
            if not isinstance(s, dict):
                greske.append("ard.json: нема ставки (entries)")
                continue
            for polje in ("identifier", "displayName", "type"):
                if not s.get(polje):
                    greske.append(f"ard.json, ставка {i}: нема {polje}")
            if not urn.match(s.get("identifier", "")):
                greske.append(f"ard.json, ставка {i}: identifier није urn:air:<домен>:<назив>")
            if ("url" in s) == ("data" in s):
                greske.append(f"ard.json, ставка {i}: треба тачно једно од url/data")
            if not 2 <= len(s.get("representativeQueries") or []) <= 5:
                greske.append(f"ard.json, ставка {i}: representativeQueries треба 2–5")
    except (OSError, ValueError) as g:
        greske.append(f"ard.json: {g}")
    return greske


def main():
    if not os.path.isdir(DIST):
        sys.exit("Прво покрените python3 build.py")
    strane, greske = proveri_linkove()
    greske += proveri_agente()
    greske += proveri_preusmerenja(strane)
    if "--axe" in sys.argv:
        greske += proveri_axe(strane)
    if "--tastatura" in sys.argv:
        greske += proveri_tastaturu(strane)
    for g in greske:
        print("✗", g)
    if greske:
        sys.exit(f"\nПронађено проблема: {len(greske)}")
    print(f"У реду. Проверено страница: {len(strane)}.")


if __name__ == "__main__":
    main()
