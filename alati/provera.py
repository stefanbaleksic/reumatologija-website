#!/usr/bin/env python3
"""Провера сајта пре објаве (покреће се после python3 build.py).

  python3 alati/provera.py          мртви унутрашњи линкови и сидра, наслови, alt текст, llms.txt и ARD манифест
  python3 alati/provera.py --axe    + провера приступачности (axe-core) у светлој и тамној теми, на рачунару и телефону

За --axe једном у фолдеру alati/: npm install axe-core@4.10.2 playwright@1.49.1 && npx playwright install chromium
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
            if href.startswith(("http:", "https:", "mailto:", "tel:")):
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
    if "--axe" in sys.argv:
        greske += proveri_axe(strane)
    for g in greske:
        print("✗", g)
    if greske:
        sys.exit(f"\nПронађено проблема: {len(greske)}")
    print(f"У реду. Проверено страница: {len(strane)}.")


if __name__ == "__main__":
    main()
