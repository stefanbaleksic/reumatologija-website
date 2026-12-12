# Институт за реуматологију: нови сајт

Статички сајт Института за реуматологију (Ресавска 69, Београд), у дизајн систему
[GitLab Pajamas](https://design.gitlab.com), са црвеном и сивом из логотипа. Садржај се уређује у
Pages CMS-у (`reumatologija-cms.stefanbaleksic.com`), а сајт се објављује на Cloudflare
(`reumatologija.stefanbaleksic.com`). Уместо WordPress-а: без базе, без додатака, без админ панела на сајту.

## Покретање

```sh
python3 build.py                     # прави сајт у dist/
python3 -m http.server -d dist 8000  # http://localhost:8000
python3 alati/provera.py             # мртви линкови, сидра, наслови, alt
python3 alati/provera.py --axe       # + приступачност (упутство у самом фајлу)
NACRT=1 python3 build.py             # пробна верзија: noindex, види и вести са будућим датумом
```

`build.py` користи само стандардну Python библиотеку.

## Шта је где

| Путања | Садржај |
| --- | --- |
| `src/podaci/sajt.json` | назив, адреса, телефони у заглављу, мени, подножје |
| `src/podaci/pocetna.json` | почетна: наслов, брзи линкови, телефони, јавност рада |
| `src/podaci/stranice/*.json` | странице од блокова (Пријем, Биолошка терапија, Одељења, О Институту, Контакт) |
| `src/podaci/lekovi/*.json` | биолошки и циљани лекови, сваки са својом страницом (`lek-<slug>.html`); списак на „Биолошко лечење“ (блок `lekovi`) и линкови код болести (блок `lekovi_za_bolest`) праве се сами |
| `src/podaci/vesti/*.json` | вести и обавештења, свака у свом фајлу (`vest-<slug>.html`) |
| `src/podaci/dogadjaji/*.json` | стручни скупови за страницу Календар; `kalendar.py` рачуна датуме (предстоји/одржано, светски дани) и прави `kalendar.ics`, `svetski-dani.ics` и `kalendar/<slug>.ics` |
| `src/podaci/lekari-profili.json` | звање, ужа област и амбуланте лекара на страници „Наши лекари“ (кључ је име без титуле) |
| `src/podaci/slike.json` | фотографије са Unsplash-а (ID, аутор, опис) |
| `src/podaci/preusmerenja.json` | старе адресе WordPress сајта → нове странице (build.py прави `dist/_redirects`) |
| `src/ikone.txt` | иконице (SVG, по једна у реду) |
| `agenti.py` | фајлови за AI агенте, праве се сами из страница: `<страница>.md`, `llms.txt`, `llms-full.txt`, `.well-known/ard.json` (ARD манифест) и упутство за агенте у `.well-known/agent-skills/` |
| `prikaz.py` | панел „Приказ и приступачност” (исте опције као на ОРС сајту) |
| `static/` | CSS, JS, логотип (SVG), преузете фотографије, документи |
| `alati/` | провера сајта и преузимање фотографија |
| `objava/wrangler.jsonc` | Cloudflare Worker за објаву |
| `.pages.yml` | подешавање Pages CMS-а |

## Странице

Почетна, Пријем и заказивање (са радним временом и посетама), Биолошка терапија, Одељења и службе,
О Институту, Контакт, Вести и обавештења (+ страница сваке вести), 404.

## Објава

Види [CMS.md](CMS.md). Укратко: `main` → прави сајт, `nacrt` → пробна адреса; GitHub Actions прави,
проверава (axe) и објављује сајт после сваке измене.

## Надзор и посећеност

Сваког сата провера да ли сајт ради, понедељком недељни извештај (сви линкови, посећеност) као issue;
бројање посета без колачића (Cloudflare Web Analytics). Види [NADZOR.md](NADZOR.md).

## Фотографије

Све фотографије су са [Unsplash-а](https://unsplash.com/license), бесплатне и без обавезног навођења,
али се аутор ипак наводи испод слике. Додају се у CMS-у (Подешавања › Фотографије са Unsplash-а), а преузима их
`.github/workflows/slike.yml`. Док фотографија није преузета, на њеном месту стоји сиво поље.

## Приступачност

Циљ је WCAG 2.2 AA. Шта је проверено и поправљено: [PRISTUPACNOST.md](PRISTUPACNOST.md).
