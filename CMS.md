# Уређивање сајта (Pages CMS) и објава

Садржај сајта се уређује у прегледачу, кроз обрасце, на **reumatologija-cms.stefanbaleksic.com**
(сопствена инсталација Pages CMS-а, исто као за ORS; репозиторијум `stefanbaleksic/reumatologija-cms`).
Подешавање образаца је у `.pages.yml`.

## Како тече измена

1. Уредник у CMS-у ради на грани **nacrt**. Свака сачувана измена је commit на тој грани.
2. GitHub Actions (`objava.yml`) направи сајт, провери га и објави на пробну адресу
   (Worker `reumatologija-sajt-nacrt`, не индексира се, вести са будућим датумом се виде одмах).
3. Кад је све у реду, дугме **„Објави нацрт на сајт“** у бочном менију CMS-а покреће
   `objavi-nacrt.yml`: `nacrt` се спаја у `main` и сајт се објављује на `reumatologija.stefanbaleksic.com`.
4. Ако провера пронађе грешку (мртав линк, проблем приступачности), сајт се **не** објављује,
   а у GitHub Actions пише шта треба поправити.

## Шта се уређује

- **Почетна страница**: наслов, четири брза линка, телефони, картице „Јавност рада“.
- **Вести и обавештења**: нова вест = „Add an entry“. Адреса (slug) латиницом, нпр. `prijem-gradjana`.
  Празан датум значи стално обавештење, будући датум заказану објаву (сајт се сваке ноћи прави поново).
  „Истакни на почетној“ ставља вест у оквир упозорења на врху почетне (највише три).
- **Странице**: свака има заглавље (наслов, увод, ознаке, фотографија), блокове садржаја и бочну колону.
  Блокови се додају, бришу и померају. Оквир „На овој страници“ сам наводи наслове који имају сидро и
  попуњено поље „Текст у оквиру“.
- **Подешавања**: мени, подножје, адреса и телефони у заглављу; фотографије са Unsplash-а.

CMS брише из фајла свако поље које није описано у `.pages.yml`. Кад се у `build.py` дода ново поље,
мора се додати и тамо.

## Фотографије

1. На unsplash.com отворите фотографију. ID је крај адресе (`unsplash.com/photos/naziv-DnBtFBnqlRc` → `DnBtFBnqlRc`).
2. CMS › Подешавања › Фотографије са Unsplash-а › нова ставка: кратко име (`hodnik`), ID, аутор, опис.
3. После чувања `slike.yml` преузме фотографију (1200 и 640 px), упише димензије и сачува их у репозиторијум.
4. На страници у поље „Фотографија у заглављу“ упишите кратко име.

## Подешавање (једном)

### Сајт (овај репозиторијум)

1. Направити грану `nacrt` од `main` (у CMS-у се ради на њој).
2. Settings › Secrets and variables › Actions:
   - тајне `CLOUDFLARE_API_TOKEN` (дозвола *Workers Scripts: Edit* и *Workers Routes / Custom Domains*)
     и `CLOUDFLARE_ACCOUNT_ID`;
   - променљива `OBJAVA_UKLJUCENA` = `da`. Док је нема, Actions само прави и проверава сајт.
3. Settings › Actions › General › Workflow permissions: *Read and write* (за `slike.yml` и `objavi-nacrt.yml`).
4. Покренути **Actions › Fotografije › Run workflow** да се преузму прве четири фотографије.
5. Домен `reumatologija.stefanbaleksic.com` Worker добија сам (`objava/wrangler.jsonc`, `custom_domain`),
   ако је зона `stefanbaleksic.com` на истом Cloudflare налогу. Пробна адреса је
   `reumatologija-sajt-nacrt.<налог>.workers.dev`.

### CMS (`reumatologija-cms`)

Иста поставка као `ors-cms`: Pages CMS као Cloudflare Worker са D1 базом, на
`reumatologija-cms.stefanbaleksic.com`, са сопственом GitHub апликацијом која има приступ само овом
репозиторијуму. Корак по корак: README у `reumatologija-cms`.

## Уредници

Уредник не мора да има GitHub налог: позива се из CMS-а (Settings › Collaborators) мејлом и приступа
само овом сајту.
