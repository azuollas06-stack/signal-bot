# INVESTAI – saugumo taisymo planas (auditas tik skaitant; produkcija nekeista)

- **Data:** 2026-12-10.
- **Apimtis:**
  - `origin/main` (`b1102fa`) – tik `git show` / `git log`;
  - visa repozitorijos istorija (311 commit'ų, visos šakos; ne dalinis klonas).
- **Ribojimai:**
  - jokie raktai netikrinti „gyvai“;
  - nieko nerotuota;
  - paslapčių reikšmių šiame dokumente nėra.

## 1. Paslapčių paieška istorijoje (patvirtinta)

**Komanda:** `git log --all -E -G<šablonas>` – tik commit'ai ir failų keliai, reikšmės nespausdintos.

| Šablonas | Rezultatas |
|---|---|
| Telegram boto raktas (`\d{8,10}:[A-Za-z0-9_-]{35}`) | 0 commit'ų |
| Anthropic (`sk-ant-…`) | 0 |
| GitHub tokenas (`gh[pousr]_…`) | 0 |
| AWS (`AKIA…`) | 8 – **klaidingi atitikmenys**: tik `public/signals.enc.json` (base64 šifrograma) |
| Alpaca rakto formatas (`PK…`) | 77 – **klaidingi atitikmenys**: tik `public/signals.enc.json` |
| Bendras `token/key/password = "…"` | 1 – `README.md` (`2de75b7`): **šablono tekstas** („tavo_tokenas“), ne paslaptis |
| `.env`, `secrets*`, `*credentials*` failai | Nėra |

**Išvada: atvirų paslapčių git istorijoje nerasta.** Rotuoti dėl istorijos nereikia.

Apribojimas: šablonai neaptinka visų formatų (pvz., 32 simbolių FRED raktas be konteksto).

## 2. Patvirtintos pažeidžiamybės (faktai)

| # | Problema | Įrodymas | Sunkumas |
|---|---|---|---|
| V1 | **Vieša repozitorija** su produkcijos kodu ir **visa šifruotų signalų istorija**: `signals.enc.json` – 71 versija, `radar*.enc.json` – 6 | `gh api repos/{owner}/{repo}` → public; `git log origin/main -- public/signals.enc.json` | Vidutinis |
| V2 | **Vienas bendras slaptažodis** (`SITE_PASSWORD`) visiems svetainės naudotojams. PBKDF2-SHA256 250 000 iter. → AES-GCM. Jokios naudotojo autentifikacijos, prieigos atšaukimo; slaptažodžio keitimas neapsaugo senų versijų (V1) | `origin/main:export.py` 17–28 | Vidutinis (didelis, jei slaptažodis silpnas – **nežinoma**) |
| V3 | **AI serverio raktas statinis:** `X-Bot-Key` = SHA-256(„investai-bot\|“ + Telegram tokenas). Rotuojamas tik kartu su Telegram tokenu; galiojimo pabaigos nėra | `origin/main:export.py` 85–88; naudojamas `export.py` 106, 132; `commands.py` 112; `memes.py` 47 | Vidutinis |
| V4 | **Worker'io kodo repo nėra** → autentifikacija, ribojimai, kaštų limitai ir žurnalai nepatikrinami. `commands.py` sako, kad `/token` naudoja ir svetainės „Fomo“ puslapis – tikėtinas **viešas** endpoint'as naršyklei | `origin/main:commands.py` 105–112 | **Nežinoma** (galimai didelis kaštų rizika) |

## 3. Galimos pažeidžiamybės (neįrodyta)

- **P1.** Worker'io endpoint'ai be ribojimo leistų išnaudoti AI kaštus (Anthropic raktas worker'yje). Patikrinti worker'io kode ir Cloudflare nustatymuose.
- **P2.** `--keyhash` režimas spausdina SHA-256(bot_key) į **viešus** Actions žurnalus (`origin/main:run.py` 291–294). Jei worker'is tikrina būtent šią maišą, ji pati nėra raktas (reikia preimage) – maža rizika. Bet viešas žurnalas su autentifikacijos patikros reikšme – nereikalingas. Patikrinti worker'io logiką.
- **P3.** Actions talpykla (`actions/cache`, raktas `bot-`) – būsenos vientisumas. Fork'ų PR į talpyklą nerašo, o `bot.yml` paleidžiamas tik grafiku ar rankiniu būdu – maža rizika.
- **P4.** Repo Actions ir aplinkų nustatymų (pvz., kas gali paleisti workflow, šakų apsauga) patikrinti nepavyko: proxy atmetė (403). **Nežinoma.**

## 4. Kas veikia gerai (patvirtinta)

- Paslaptys – tik per GitHub Secrets (`origin/main:.github/workflows/bot.yml`). Tyrimų Anthropic raktas atskirtas (`V5_ANTHROPIC_API_KEY`).
- Telegram klaidos neišveda URL su tokenu: `requests` klaidos perrašomos be URL (`origin/main:telegram.py` 37–45).
- Alpaca – tik `paper-api` (treniruočių sąskaita; `origin/main:paper.py` 112).
- Workflow'ai naudoja tik GitHub savo veiksmus (`actions/checkout`, `setup-python`, `cache`).

## 5. Veiksmai (savininkui; nieko neatlikta)

| Prioritetas | Veiksmas | Prieš |
|---|---|---|
| 1 | Peržiūrėti Cloudflare Worker'io kodą: kurie endpoint'ai be rakto; užklausų ribojimas pagal IP ir raktą; dienos Anthropic biudžetas; žurnalai be asmens duomenų | Privačią beta |
| 2 | Atskirti worker'io raktą nuo Telegram tokeno (atskira paslaptis su rotacijos planu, pvz., kas 90 d.) | Privačią beta |
| 3 | Svetainės prieiga – individualūs prisijungimai (pvz., Cloudflare Access) vietoje bendro slaptažodžio; šifruotų duomenų failus laikyti ne viešoje repo | Viešą paleidimą |
| 4 | Padaryti produkcijos repo privatų arba perkelti `public/*.enc.json` į privačią saugyklą. Vieša istorija lieka – vertinti kaip jau atskleistą šifrogramą | Viešą paleidimą |
| 5 | Jei slaptažodis buvo silpnas arba bendrintas plačiai – pakeisti ir laikyti, kad senos versijos potencialiai iššifruojamos | Nedelsiant, jei taip |
| 6 | Pašalinti `--keyhash` išvestį iš viešų žurnalų (rodyti tik vietoje) | Beta |
| 7 | Šakų apsauga `main` ir rankinio paleidimo teisės – patikrinti GitHub nustatymuose (P4) | Beta |

**Rotacija:** atvirų raktų nerasta, todėl nedelsiant rotuoti nereikia. Rekomenduojama planinė rotacija (2 veiksmas).
