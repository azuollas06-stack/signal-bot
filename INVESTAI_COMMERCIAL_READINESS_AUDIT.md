# INVESTAI – komercinio pasirengimo auditas (tik skaitymas)

- **Data:** 2026-12-10.
- **Apimtis:**
  - produkcijos šaka `origin/main` (tik skaityta per `git show`, nieko nekeista);
  - tyrimų šaka;
  - licencijų registras `v5/data_sources.json`.
- **Teisinių išvadų nedarau.** Kur reikia teisinio vertinimo – **legal review required**.

## 1. Patvirtinti faktai (su šaltiniais)

| # | Faktas | Šaltinis |
|---|---|---|
| F1 | Repozitorija **vieša** (`visibility: public`) | `gh api repos/{owner}/{repo}` |
| F2 | Produkcijos botas veikia GitHub Actions kas 15 min. ir siunčia į Telegram. Svetainės duomenys (`public/signals.enc.json`) commit'inami į **viešą** repo | `origin/main:.github/workflows/bot.yml`; README 16 eil. |
| F3 | Svetainės duomenys šifruojami AES-GCM, raktas – PBKDF2-SHA256 (250 000 iteracijų) iš vieno bendro `SITE_PASSWORD`. Iššifravimas – naršyklėje | `origin/main:export.py` 17–28 |
| F4 | Produkcijos duomenų šaltiniai – „nemokami, be raktų“: Yahoo Finance (yfinance), Binance, ApeWisdom, SEC | `origin/main:README.md` 61; `requirements.txt` |
| F5 | Yahoo registre – `PERSONAL_USE`, „INTERNAL_RESEARCH_ONLY_REQUIRES_REVIEW“, „nelaikyti patvirtintu komerciniu šaltiniu“ | `v5/data_sources.json` (`yahoo_yfinance`) |
| F6 | EODHD – asmeninis planas, `NOT_APPROVED_FOR_OUTPUTS`: „negalima dalintis duomenimis ar jų išvestiniais rezultatais; viešos svetainės / botai nepadengiami“ | `v5/data_sources.json` (`eodhd_personal`) |
| F7 | SEC – `APPROVED_INTERNAL_RESEARCH`; komercinio naudojimo teisinis patvirtinimas – atskirai; fair access ≤ 10 užklausų / s, deklaruotas User-Agent | `v5/data_sources.json` (`sec_companyfacts`) |
| F8 | AI tekstas: produkcija kviečia Cloudflare Worker `investai-ai.azuollas06.workers.dev` (`/thesis`, `/memes`, `/token`) su antrašte `X-Bot-Key` = SHA-256(„investai-bot\|“ + Telegram tokenas). Atsarginis variantas – tiesiai Anthropic API su `ANTHROPIC_API_KEY` | `origin/main:export.py` 85–88, 100–110; `config.py` 62–66 |
| F9 | AI „tezės“ turinys: „kodėl šis kandidatas gali kilti“, „kam šis sandoris tinka (pvz. trumpalaikis)“ | `origin/main:export.py` ~100 |
| F10 | Anthropic registre – `UNCERTAIN`: nėra dokumento, kurios sąlygos taikomos viešoms ir komercinėms AI išvestims; finansinių rekomendacijų reguliavimas – atskira peržiūra | `v5/data_sources.json` (`anthropic_api`) |
| F11 | Worker'io šaltinio kodo repo nėra. Jo autentifikacija, užklausų ribojimas ir kaštų kontrolė – **nežinomi** | `git ls-tree origin/main` (nėra `.js` / wrangler) |
| F12 | Boto būsena (JSON, `signals_log.csv`) saugoma tik `actions/cache` (raktas `bot-*`). Atsarginių kopijų mechanizmo nėra | `bot.yml` |
| F13 | Alpaca – tik `paper-api.alpaca.markets` (treniruočių sąskaita, ne tikri sandoriai) | `origin/main:paper.py` 112 |
| F14 | Paslaptys – tik per GitHub Secrets. Tyrimuose Anthropic raktas atskirtas (`V5_ANTHROPIC_API_KEY`) | `bot.yml`; `CLAUDE.md` |

## 2. Skaičiavimai ir išvados iš faktų

- **F1 + F2 + F3:**
  - kiekviena šifruoto failo versija yra viešoje git istorijoje;
  - slaptažodžio pakeitimas senų versijų neapsaugo;
  - bendras slaptažodis ir jokios vartotojų autentifikacijos – prieigos atšaukti konkrečiam asmeniui negalima;
  - PBKDF2 250 000 iteracijų saugo tik nuo silpnų slaptažodžių atakų ribotai. Saugumas priklauso nuo slaptažodžio stiprumo – **nežinoma**.
- **F8 + F11:**
  - `X-Bot-Key` statinis ir nesikeičia, kol nesikeičia Telegram tokenas;
  - jei worker'is neturi užklausų ribojimo, rakto nutekėjimas = neribotos AI kaštų sąnaudos (**nežinoma**).
- **F12:** GitHub šalina nenaudojamus talpyklos įrašus po 7 d. ir viršijus 10 GB. Būsenos praradimas – realus. Atkūrimo procedūros nėra.

## 3. Hipotezės (neįrodyta)

- **H1.** Viešai prieinamas (net šifruotas) signalų / reitingų srautas iš Yahoo duomenų gali būti laikomas išvestinių duomenų platinimu. **Legal review required.**
- **H2.** AI tezės („kodėl gali kilti“, „kam tinka sandoris“) komercinėje paslaugoje gali būti vertinamos kaip investicinė rekomendacija. **Legal review required** (jurisdikcija: LT / ES ir, jei vartotojai JAV, – JAV).

## 4. Nežinomieji

- Worker'io kodas, ribojimai, žurnalai, Anthropic sąlygų tipas.
- Svetainės slaptažodžio stiprumas ir kas jį žino.
- Ar Telegram kanalas viešas ar privatus.
- Ar yra mokančių vartotojų.
- Duomenų tvarkymo (GDPR) mastas – ar renkami vartotojų duomenys (Telegram ID, el. paštai).

## 5. Blokatorių sąrašas

### 5.1 Būtina išspręsti prieš privačią beta versiją

| # | Blokatorius | Įrodymas | Siūlomas veiksmas |
|---|---|---|---|
| P1 | Duomenų licencijos išvestims (Yahoo – asmeninis) | F4, F5 | Legal review; kitaip beta – tik be Yahoo išvestinių reitingų |
| P2 | AI išvesčių teisinis statusas (Anthropic sąlygos, investicinė rekomendacija) | F9, F10 | Legal review; aiškus atsakomybės apribojimas; AI tik faktų santraukai, be „kodėl kils“ |
| P3 | Worker'io kaštų ir prieigos kontrolė | F8, F11 | Peržiūrėti worker'io kodą; užklausų ribojimas ir dienos limitas; rakto rotacija |
| P4 | Būsenos atsarginės kopijos | F12 | Periodinis būsenos eksportas (pvz., šifruotas artefaktas ilgesniam laikui) ir atkūrimo testas |
| P5 | Prieiga beta vartotojams | F3 | Individualūs prisijungimai arba bent kiekvienam atskiri raktai; atšaukimo galimybė |

### 5.2 Būtina prieš viešą paleidimą

| # | Blokatorius | Įrodymas |
|---|---|---|
| L1 | Vieša repo su produkcijos kodu ir šifruotų duomenų istorija → atskirti produkcijos duomenis nuo viešos repo arba padaryti repo privatų | F1, F2 |
| L2 | Modelio validacija: V6 – tik tyrimas; H1 nebaigtas (E3 NO-GO); investicinė vertė neįrodyta (V7) | `INVESTAI_H1_E3_REPORT.md`, `INVESTAI_V7_RESEARCH_SPEC_DRAFT.md` |
| L3 | Stebėsena ir įspėjimai (workflow klaidos, duomenų šaltinių gedimai – pvz., Yahoo dingusios eilutės, A1) | `out_audit/a1_sec_diag.json` |
| L4 | Privatumo politika ir GDPR (jei renkami vartotojų duomenys) | Nežinoma – 4 sk. |
| L5 | Naudojimo sąlygos ir atsakomybės ribojimas | – |

### 5.3 Būtina prieš komercinį duomenų naudojimą

| # | Blokatorius | Įrodymas |
|---|---|---|
| C1 | Komercinė duomenų licencija kainoms (Yahoo / EODHD asmeniniai netinka) | F5, F6 |
| C2 | SEC duomenų komercinio naudojimo patvirtinimas (registras: „atskirai“) | F7 |
| C3 | D1 (išbrauktos įmonės) – be jo grąžų teiginiai neleidžiami | `INVESTAI_D1_VENDOR_SCORECARD.md` |
| C4 | Anthropic komercinės sąlygos AI išvestims | F10 |

### 5.4 Galima atidėti

- Infrastruktūros perkėlimas iš GitHub Actions (kol apkrova maža ir repo – vieša, minutės nemokamos).
- Formalus SLA.
- Mastelio didinimas.

## 6. Rekomendacijos

1. **Pirmas veiksmas be kaštų:** peržiūrėti worker'io kodą ir įvesti užklausų ribojimą bei dienos biudžetą (P3) – didžiausia finansinė rizika. Produkcijos keitimas – tik su savininko leidimu.
2. Užsakyti **legal review** P1, P2 ir C1–C4 vienu paketu.
3. Kol V6 / V7 nėra validuoti ir licencijos neišspręstos – **jokio komercinio paleidimo**. Šis auditas patvirtina ankstesnes projekto išvadas: produkcija – asmeninis įrankis.
