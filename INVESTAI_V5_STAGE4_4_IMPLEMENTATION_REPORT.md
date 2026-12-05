# InvestAI V5 – 4.4 etapas: duomenų vientisumo ir validacijos auditas (įgyvendinimo ataskaita)

Šaka: `investai-v5-hybrid-intelligence` (patikrinta prieš pradedant; šakos nekeista).

Paleidimai (GitHub Actions, rankiniai, tik V5 šakoje):

| Paleidimas | Turinys | Pastaba |
|---|---|---|
| 47570537667 | pirmasis auditas | SIC darbas nutrauktas dėl lėtumo; kiti rezultatai išsaugoti kaip `*_run1_*` |
| 47577517385 | 13F perskaičiavimas su pataisymais, pagrindinis auditas, istorinis SIC, 13F sąjunga, 10-K medžiaga | – |
| 47578566105 | galutinė 10-K pakartotinė patikra | – |

Duomenys: tik nemokami SEC duomenys (savininko leidimas 2026-12-05) ir esama Yahoo grandinė (kaip 4.3). Jokių mokamų API, AI užklausų ar naujų teikėjų.

Duomenų versija: `v5s44-v4-d01cd16b41ff42ff-740ed45b`. Yahoo kainų maiša tarp paleidimų skiriasi; survival rezultatai sutapo.

## 1. Ataskaitos

1. `INVESTAI_V5_STAGE4_4_IMPLEMENTATION_REPORT.md` – ši
2. `INVESTAI_V5_STAGE4_4_SURVIVAL_BIAS_AUDIT.md`
3. `INVESTAI_V5_STAGE4_4_10K_MANUAL_AUDIT.md`
4. `INVESTAI_V5_STAGE4_4_13F_MAPPING_AUDIT.md`
5. `INVESTAI_V5_STAGE4_4_SIC_CLASSIFICATION_AUDIT.md`
6. `INVESTAI_V5_STAGE4_4_LICENSING_AUDIT.md`

Rezultatų failai – tik naujame aplanke `out_v5/stage44/` (versijuoti; pirmojo paleidimo kopijos `*_run1_47570537667.json`). 4.3 ir ankstesni rezultatai neperrašyti.

## 2. Svarbiausios išvados

1. **„Su kainomis“ ≈ „išliko iki šiandien“** (AUC 0,982). Visa survival visata padalyta pagal ateities informaciją.
2. **S2 įmonėms su kainomis daugiausia nėra finansinis žlugimas:**
   - 95 % šių eilučių įmonių šiandien listinguotos;
   - 434 iš 511 – biržų keitimai arba išbraukimai be nurodytos priežasties;
   - didžiausių įmonių kvintilyje – 298 iš 303.
3. Tikram žlugimui (bankrotas ar 8-K 3.01) išlikusiose įmonėse esamas modelis įgūdžių neturi: AUC 0,543 [0,447; 0,630]. Bankrotų tarp jų per mažai (5) bet kokiai išvadai.
4. **13F: konvertuojamosios obligacijos buvo skaičiuojamos kaip akcijos.** Pataisyta: pašalinta 155 336 pozicijų; įtartinų > 150 % sumažėjo nuo 96 iki 33.
5. **10-K skaidytuvas:** Donnelley išretintos ir įlietos antraštės. Visos 4 dalys tinkamos arba tikrai nėra: **79 iš 80** (buvo 69 / 80). Tačiau imtis naudota pataisymams kurti, todėl rezultatas optimistiškas.
6. **Istorinis SIC:** ~7 % įmonių-metų dabartinis SIC netikslus; bankų / draudikų išskyrimui įtaka maža (~2 %).
7. **Bankų pajamų „trūkumas“ 2012–2017 m.** – žymų pasirinkimo ir ASC 606 taksonomijos pasekmė, ne trūkstama atskaitomybė.
8. **Licencijų registras:**
   - Anthropic nebėra „COMMERCIAL_LICENSED“;
   - teisės išskaidytos į 6 rūšis;
   - APPROVED tik su dokumentiniu įrodymu;
   - pridėtas CUSIP įrašas.

## 3. Pakeisti ir nauji failai (V5 šaka)

Nauji:
- `v5/exit_semantics.py` (išėjimų semantika v2);
- `v5/run_stage44.py` (pagrindinis auditas);
- `v5/sic_hist.py` (istorinis SIC);
- `v5/f13_union.py` (13F sąjunga);
- `v5/tenk_manual.py` (10-K rankinės peržiūros medžiaga);
- `v5/report_stage44.py` (lentelių pagalbinės funkcijos);
- `.github/workflows/v5_stage44.yml`;
- `tests/test_v5_stage44.py`, `tests/fixtures/tenk/*.json.gz` (13 tikrų 10-K skeletų).

Pakeisti:
- `v5/research/evidence.py`:
  - antraščių normalizavimas;
  - „Item I“;
  - Item 16;
  - auditoriaus antraštė per dvi pastraipas;
  - F puslapių pabaiga;
  - `split_items_detail`;
  - INSUFFICIENT_DATA;
- `v5/research/report.py` – variklio versija `v5-research-engine-1.14`;
- `v5/parser_audit.py` – būsenos `not_applicable`, `not_present`, `insufficient_data`; boundary_leak su išretintomis antraštėmis; užteršimo žymė tik pastraipos pradžioje;
- `v5/f13.py` – skolos emisijų kodai atmetami, santrumpos, `cusips_by_company` (core tik be exact), `MAPPING_VERSION`;
- `v5/run_13f.py` – atmestų pozicijų skaičius diagnostikoje;
- `v5/data_sources.json`, `v5/data_sources.py` – registro schema v2;
- `v5/report_stage4.py` – 4.3 lentelė skaito `legacy_v1` laukus;
- `tests/test_v5_stage3.py` – tik variklio versijos eilutė 1.12 → 1.14;
- `tests/test_v5_stage4.py` – registro testas perkeltas į v2 laukus (tos pačios sąlygos).

Nekeista:
- `main`, produkcinės darbo eigos (`bot.yml` ir kt.), Telegram botas, svetainė (`public/`);
- V1–V4 rezultatai, 4.3 rezultatai ir ataskaitos (`out_v5/stage4_*`, `INVESTAI_V5_STAGE4_*` be „4_4“), `research_registry/` – `git diff` tuščias;
- V2 listingo / išėjimų logika (`v2/universe.py`) – nustatyta problema tik dokumentuota.

## 4. Testai

| Rodiklis | Reikšmė |
|---|---|
| Testų prieš (4.3 pabaiga) | 173 |
| Testų po | 191 |
| Praėjo / nepavyko / praleista | 191 / 0 / 0 |
| Nauji regresiniai testai | 18 (`tests/test_v5_stage44.py`) |
| Pakeisti esami | 2 (versijos eilutė; registro schema – sąlygos nesusilpnintos) |
| Ištrinti | 0 |
| Trukmė | ~49 s (lokaliai), ~68 s (GitHub) |

Apsaugos:
- jokio užpildymo nuliu („nesusieta niekada nelaikoma 0“ – patikra paleidime);
- nėra ateities duomenų: walk-forward su 3 m. embargo; istorinis SIC – tik ≤ t antraštės; 13F PIT kaip 4.3;
- nedeterministiškumo nėra: fiksuotos sėklos; Yahoo duomenys parsiunčiami iš naujo, maiša užfiksuota.

## 5. Galutinė suvestinė

| Sritis | Būsena | Įrodymai | Likusi rizika |
|---|---|---|---|
| Survival šališkumas | **FAIL** | Kainų buvimas ≈ išlikimas (AUC 0,982); bendras AUC 0,694 – dviejų pagal ateitį atrinktų grupių mišinys | Be išlikimo šališkumo neturinčio kainų šaltinio patikimai įvertinti negalima (licencijavimas, D1) |
| S2 etiketės kokybė | **FAIL** (su kainomis) / **PARTIAL** (be kainų) | 95 % S2 su kainomis – listinguotos šiandien; versijuotas aprašomasis `distress36_v2_desc`, `exit_detail_v2` | V2 listingo logika (8-A12B prieš Form 25) ir vertybinių popierių klasių išbraukimai – nepataisyti (užšaldyta); priežastis „biržos išbraukimas be priežasties“ – nežinoma |
| 10-K skaidytuvas | **PARTIAL** | 79 / 80 ok arba tikrai nėra; 26 dokumentai peržiūrėti rankiniu būdu; 13 fiksturų | Imtis naudota pataisymams (optimistiška); reikia nepriklausomos imties; CXW euristika |
| 13F susiejimas | **PARTIAL** | Obligacijų klaida pataisyta (96 → 33 įtartini); 135 susiejimų + 96 įrašų rankinė peržiūra; sąjunga ≈ max (90 % ≤ +4 %) | Susiejimas pagal pavadinimą be laiko; „core“ (~23 % klaidų imtyje); 33 įtartini; CUSIP teisės |
| Istorinis SIC | **PARTIAL** | 5 017 įmonių, 12 874 antraštės; 9 % keitė SIC; jautrumas bankams / draudikams ~2 % | Istorinis SIC dar neprijungtas prie visatos; 6324 sprendimas – savininko |
| Licencijavimas | **PARTIAL** | Registras v2 nuoseklus (`problems() == []`); niekas neviešinama; produkcinis kodas V5 neimportuoja | Teisinės peržiūros nėra (SEC komercinis, Anthropic, CUSIP, Yahoo V3 produkcijoje) |
| Testai | **PASS** | 191 / 191; 18 naujų; nesusilpninta | Fiksturos – skeletai, ne pilni dokumentai |

## 6. Ką saugu naudoti ir kas turi likti išjungta

**Saugu (tik vidiniams, aprašomiesiems tyrimams):**
- 10-K skyrių ištraukimas (variklis 1.14), kai skyrius `ok` ir `confidence = ok`;
- 13F turėtojų skaičius įmonėms su exact susiejimu, be žymos > 150 %;
- bankų ir draudikų išskyrimas pagal dabartinį SIC (su ~2 % paklaida);
- `exit_detail_v2` kaip aprašomoji kategorija.

**Turi likti išjungta / nenaudojama:**
- Financial Survival modelis ir jo bendras AUC kaip kokybės įrodymas; S2 kaip žlugimo etiketė įmonėms su kainomis;
- bet kokie reitingai, Hidden Gems atranka, signalai, kainų tikslai, grąžos teiginiai;
- 13F kaip analitikų aprėptis, grąžos prognozuotojas ar atrankos požymis;
- bankų pajamų rodikliai;
- Yahoo / yfinance ir EODHD duomenys bei jų išvestiniai rezultatai viešai;
- bet kokie V5 rezultatai svetainėje ar Telegram.

## 7. Patvirtinimai

- Dirbta tik `investai-v5-hybrid-intelligence` šakoje.
- `main` nekeista: paskutiniai commit'ai yra automatiniai produkcinio boto „Signalai svetainei“.
- Produkcija, svetainė ir Telegram nekeisti; nieko nediegta ir nesujungta.
- Mokamų API ar AI užklausų nebuvo; naujų duomenų nepirkta.
- Užšaldyti rezultatai ir ataskaitos nepakeisti.
- 4.5 etapas nepradėtas – laukiama patvirtinimo.
