# Надзор сајта и бројање посета

## Шта ради само

| Када | Шта | Где се види |
|---|---|---|
| Сваког сата | Да ли сајт ради (12 главних адреса, време одговора, HTTPS сертификат) | Ако не ради, отвара се issue **„Сајт не ради”** и GitHub шаље имејл. Кад проради, issue се сам затвара. |
| Понедељком у 7 (зими; лети у 8) | Недељни извештај: доступност, **сви линкови** са свих страница (унутрашњи, PDF-ови, спољни сајтови) и посећеност за 7 дана | Нови issue **„Недељни извештај о сајту, датум”** (претходни се затвара). Неисправни линкови су у наслову. |

Алат: `alati/nadzor.py`, покреће га `.github/workflows/nadzor.yml`. Ручно: **Actions › Nadzor sajta › Run workflow**.
Локално: `SAJT_ADRESA=https://reumatologija.stefanbaleksic.com python3 alati/nadzor.py --dostupnost --linkovi`.

- **Неисправни линкови** (404, непостојећи домен, унутрашњи линк који не ради) треба поправити у CMS-у.
- **Проверити ручно**: спољни сајтови који одбијају аутоматске провере (403, 429, истекло време). Често раде у прегледачу.
- GitHub гаси заказане провере у јавном репоу после 60 дана без иједног commit-а. Измене из CMS-а се рачунају.

## Бројање посета (Cloudflare Web Analytics)

Без колачића и без localStorage-а; не учитава се кад посетилац има укључено „Не прати ме” или Global Privacy Control.
Скрипта се укључује само на правом сајту (не на нацрту ни у прегледу PR-а), и тек кад постоји токен. Без токена
CSP остаје `'self'` и ништа се не учитава са других сервера. Опис за посетиоце: страница `privatnost.html`.

### Једном у Cloudflare-у

1. **Web Analytics › Add a site**, упиши `reumatologija.stefanbaleksic.com` (касније и `reumatologija.org.rs`).
   Изабери ручно постављање (**Enable with JS Snippet installation**), не аутоматско.
2. Из приказаног кода (`data-cf-beacon='{"token": "…"}'`) копирај **токен** (32 знака).
   **Site tag** је у адреси странице сајта у Web Analytics-у (`…/web-analytics/sites/<site tag>/…`).
3. Зона `stefanbaleksic.com` већ има аутоматско убацивање Web Analytics-а за све поддомене. Да се посете не би
   бројале двапут: Web Analytics › сајт `stefanbaleksic.com` › **Manage site › Rules › Add rule**:
   host `reumatologija.stefanbaleksic.com`, путање `*`, **Exclude**.
4. За недељни извештај: **My Profile › API Tokens › Create Token › Custom**, дозвола **Account › Account Analytics › Read**,
   само за свој налог.

### Једном у GitHub-у (Settings › Secrets and variables › Actions)

| Врста | Име | Вредност |
|---|---|---|
| Variable | `CF_ANALITIKA_TOKEN` | токен из корака 2 (иде у HTML, није тајна) |
| Variable | `CF_ANALITIKA_SITE_TAG` | site tag из корака 2 |
| Secret | `CF_ANALITIKA_API_TOKEN` | API токен из корака 4 |

`CLOUDFLARE_ACCOUNT_ID` већ постоји (за објаву). После тога покрени **Objava sajta** (или сачекај прву измену) да би
сајт добио скрипту, а недељни извештај добија одељак „Посећеност”.

### При преласку на reumatologija.org.rs

- Нови сајт у Web Analytics-у за `reumatologija.org.rs` и нови `CF_ANALITIKA_TOKEN` / `CF_ANALITIKA_SITE_TAG`
  (ако је домен у Cloudflare налогу Института, и нови API токен).
- `SAJT_ADRESA` у `.github/workflows/nadzor.yml` (исто као у `objava.yml`).
