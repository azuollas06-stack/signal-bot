# INVESTAI – D1 identifikatorių praturtinimo ataskaita (nemokami SEC šaltiniai)

- **Data:** 2026-12-10 (duomenų gavimo data).
- **Kodas:** `v6/audit_d1_enrich.py`.
- **Vykdymas:**
  - 1 paleidimas 48620004476 nepavyko: mano originalų patikros klaida (pandas 3 NaN palyginimas); rezultatai neįrašyti;
  - 2 paleidimas – pavyko.
- **Rezultatai:** `out_audit/d1_enrichment/d1_sample_enriched.csv`, `d1_enrichment_summary.json`.
- **Ko nedaryta:** tiekėjams nesikreipta, nieko nepirkta, mokamų šaltinių nenaudota.

## 1. Metodas

**Imtis:** 300 įmonių (`out_v6/stage5/d1_sample.csv`).
- **Originalūs laukai nepakeisti:** `originals_unchanged: true`, tikrinta `assert_frame_equal`.
- **Eilučių neatmesta:** `rows_dropped: 0`. Imties svoriai ir strata nepakito.

**Šaltiniai kiekvienai įmonei:**
- SEC submissions JSON (pagrindinis ir papildomi puslapiai): ankstesni pavadinimai su datomis (`formerNames`), dabartiniai tickeriai, 8-A12B ir 25 / 25-NSE pateikimų datos;
- iki 3 periodinių ataskaitų prieš išėjimą (paskutinė, ~1 m. ir ~3 m. iki išėjimo): XBRL instancijos `dei:TradingSymbol`, `dei:SecurityExchangeName`;
- kiekvienam stebėjimui įrašoma `accession`, forma, pateikimo data ir failas (`enr_xbrl_sources`).

**Patikimumo lygiai** (nustatyti kode prieš paleidimą):

| Lygis | Taisyklė | Priimta automatiškai |
|---|---|---|
| HIGH | XBRL tickeris ataskaitoje ≤ 548 d. iki išėjimo; viena ir nuosekli reikšmė | Taip |
| MEDIUM | XBRL tickeris senesnėje ataskaitoje arba kelios reikšmės (klasės, pirmenybinės akcijos, varantai) | Ne (`enr_requires_review`) |
| LOW | Tik dabartinis SEC tickeris (gali būti pakartotinai panaudotas) | Ne |
| NONE | Nerasta | – |

## 2. Rezultatai (patvirtinta)

| | HIGH | MEDIUM | LOW | NONE |
|---|---|---|---|---|
| **Iš viso (300)** | **150** | 57 | 4 | 89 |
| acquired (90) | 52 | 10 | 0 | 28 |
| bankrupt (90) | 43 | 15 | 0 | 32 |
| delisted_other (75) | 28 | 28 | 4 | 15 |
| went_private (30) | 19 | 1 | 0 | 10 |
| unknown (15) | 8 | 3 | 0 | 4 |
| Išėjimai 2013–15 | 27 | 4 | 3 | 38 |
| 2016–18 | 32 | 6 | 1 | 33 |
| 2019–21 | 31 | 21 | 0 | 15 |
| 2022–26 | 60 | 26 | 0 | 3 |

- **Su bet kokiu XBRL tickeriu:** 207 įmonės. Iki praturtinimo SEC tickerį turėjo tik 43.
- **Ankstesnių pavadinimų** su datomis: 175 įmonės. **8-A12B / 25** įrašų: 298.
- **Klaidų:** 0.
- **NONE** susitelkę senesniuose išėjimuose: iki ~2019 m. `dei:TradingSymbol` dažnai nežymėtas, o 38 ataskaitos neturi XBRL instancijos.

**Pavyzdžiai (HIGH, atsitiktinė imtis):**
- Covia Holdings → CVIA (bankrotas 2020);
- Five Prime Therapeutics → FPRX (įsigyta 2021);
- Shiloh Industries → SHLO;
- Gardner Denver → GDI.

## 3. Svarbūs radiniai

1. **Dabartinis SEC tickeris nepatikimas istoriniam susiejimui.** 39 įmonėse yra ir dabartinis SEC, ir istorinis XBRL tickeris. Pirmasis dabartinis sutampa su geriausiu istoriniu tik 16 atvejų. Patvirtina, kad dabartinis tickeris dažnai pakeistas arba pakartotinai panaudotas.
2. **Dalis imties „išėjimų“ – tebeveikiančios įmonės.** 39 iš 300 įmonių turi dabartinį tickerį ir SEC pateikimų 2026-06…12 (`delisted_other` – 29 iš 75). Pavyzdžiai: D.R. Horton (DHI, „acquired“ 2023), KKR („acquired“ 2023), Jefferies, PPL, TETRA Technologies („delisted_other“ 2013–2014).
   - **Hipotezė:** išėjimų klasifikatorius (V2 visata pagal 8-A12B / 25) kai kada priskiria įmonės išėjimą vertybinio popieriaus klasės išbraukimui (obligacijos, pirmenybinės akcijos), perkėlimui į kitą biržą, reorganizacijai ar perėjimui į OTC.
   - Dalis gali būti tikri išėjimai iš nacionalinės biržos (pvz., į OTC). **Būtina rankinė peržiūra.**
   - Tai paveiktų ir D1 imties, ir V6.3 `exit_in_window` būsenų kokybę. Pastarųjų poveikis g12 etiketėms ribotas: išėjimo būsena taikoma tik tada, kai etiketės duomenų nėra (`v6/targets_v6.py` `_state_missing`).
3. **Kelių klasių ir varantų tickeriai** (52 įmonės; pvz., „ARES|ARES.PRA“, „LTCH|LTCHW“) – reikia pasirinkti paprastųjų akcijų tickerį. Rasta ir netaisyklingų reikšmių (`CK0001046880`, „GOOG, GOOGL“) – MEDIUM lygis jas teisingai sulaiko.

## 4. Ko tai neįrodo

- **Jokios tiekėjo aprėpties.** Tickerio sutapimas ≠ kainų istorija iki išėjimo ≠ delistingo grąža.
- **CUSIP nerasta** – nemokamuose SEC šaltiniuose patikimai negaunamas.

## 5. Rekomendacijos

1. Rankinė peržiūra:
   - 57 MEDIUM – pasirinkti paprastųjų akcijų tickerį;
   - 39 „tebeveikiančių“ – patvirtinti arba pataisyti išėjimo tipą.
   - Tai **ne svorių keitimas**: jei įmonė ne išėjusi, imtis papildoma pagal tą pačią stratifikaciją, o pakeitimas dokumentuojamas.
2. NONE (89): papildomi nemokami šaltiniai – 8-A12B ar 25 dokumentų tekstas (tickeris kartais nurodomas), ataskaitų viršeliai iki 2019 m. HTML formatu. Atskiras darbas.
3. Tiekėjų patikrai naudoti tik HIGH (+ peržiūrėtus MEDIUM). Aprėptį skaičiuoti svertiniu metodu (`INVESTAI_D1_VENDOR_SCORECARD.md` 3.4) ir atskirai raportuoti susiejimo lygius.
