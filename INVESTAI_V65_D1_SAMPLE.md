# INVESTAI V6.5 – D1 imtis (išbrauktų įmonių patikros imtis)

Data: 2026-12-07. Kodas: `v6/d1_sample.py` (commit `e882a57`), paleidimas 47838902478.
Rezultatai: `out_v6/stage5/d1_sample.csv` (300 eilučių), `out_v6/stage5/d1_sample_meta.json`.
**Statusas: D1 NEIŠSPRĘSTAS.** Imtis paruošta tik tiekėjų aprėpčiai patikrinti; jokių užklausų neišsiųsta, nieko nepirkta.

## 1. Metodika

**Šaltiniai (nemokami, jau naudoti):**
- V6.2 lentelė `v62-panel`, SHA `133511da…efe9`;
- SEC `submissions.zip` (Last-Modified 2026-12-05);
- V2 visatos klasifikatorius `UV.classify_all` (nacionalinės biržos).

**Populiacija.** Įmonė patenka, jei:
- jos paskutinė V6.2 kohorta (2012–2021) priklauso listingo intervalui;
- tas intervalas baigiasi po kohortos datos ir turi išėjimo tipą.

Iš viso 2 654 įmonės.

**Stratifikacija:** išėjimo tipas × išėjimo metų grupė × dydis.

- **Išėjimo tipo kvotos (iš anksto užfiksuotos kode):**

  | Tipas | Kvota |
  |---|---|
  | bankrupt | 90 |
  | acquired | 90 |
  | delisted_other | 75 |
  | went_private | 30 |
  | unknown | 15 |

  Įsigijimų imtyje mažiau nei populiacijoje (66 %): D1 rizika didžiausia bankrotams ir kitiems išbraukimams.
- **Metų grupės:** 2013–15, 2016–18, 2019–21, 2022–26.
- **Dydis:** pagal V6.2 PF kvintilį paskutinėje kohortoje.
  - 0–1 – small;
  - 2–3 – mid;
  - 4 – large;
  - NaN – unknown.
- **Paskirstymas tipo viduje:** lygios kvotos per (metų grupė × dydis) langelius. Langeliui pritrūkus įmonių, likutis perskirstomas kitiems.
- **Determinizmas:** fiksuota sėkla `investai-v65a-d1-sample-2026-12-07`. Testas `test_d1_sample_cap_allocation_and_determinism` tikrina ribą (≤ 300), kvotas ir determinizmą.

**Laukai:**
- identifikatoriai – `sample_id`, `cik`, `name`, `former_names` (3 paskutiniai);
- tickeriai ir biržos – `sec_tickers`, `sec_exchanges`, `yahoo_ticker`;
- įmonės duomenys – `sic`, `state_of_incorporation`;
- išėjimas – `exit_date`, `exit_year`, `exit_type`, `exit_end_conf` (document / approx);
- dydis – `size_group`, `public_float_usd`;
- kohorta ir strata – `last_cohort`, `priced_at_last_cohort`, `stratum`.

## 2. Populiacija ir imtis

| Išėjimo tipas | Populiacija | Imtis | Su tickeriu | Kaina paskutinėje kohortoje | Data apytikrė |
|---|---|---|---|---|---|
| acquired | 1 744 | 90 | 5 | 5 | 0 |
| bankrupt | 335 | 90 | 5 | 4 | 2 |
| delisted_other | 396 | 75 | 31 | 31 | 0 |
| went_private | 161 | 30 | 0 | 0 | 0 |
| unknown | 18 | 15 | 2 | 2 | 15 |
| **Iš viso** | **2 654** | **300** | **43** | **42** | **17** |

**Imtis pagal metų grupę:**

| Grupė | Įmonių | Iš jų su tickeriu |
|---|---|---|
| 2013–15 | 72 | 5 |
| 2016–18 | 72 | 6 |
| 2019–21 | 67 | 8 |
| 2022–26 | 89 | 24 |

**Imtis pagal dydį:** small 117, mid 105, large 69, unknown 9.

**Kai kurie langeliai populiacijoje maži:** pvz., bankrupt × large – 9 įmonės per visus metus. Todėl kvotos ne visur lygios; tai užfiksuota `by_cell`.

**Imties SHA-256:** `9a87583c…583fc`.

## 3. Aprėptis – patvirtinti faktai

- **Tickerių beveik nėra.** Tik 43 iš 300 įmonių (14 %) turi tickerį iš SEC; 42 – Yahoo tickerį.
  - SEC `submissions` saugo tik dabartinius tickerius, todėl išbrauktoms įmonėms jie dažniausiai tušti.
  - Sutapdinimas su tiekėjais turės remtis CIK ir pavadinimu (įskaitant buvusius pavadinimus).
- **Išėjimo datos:** 283 – iš dokumentų (15-12, 25-NSE, 8-K ir kt.), 17 – apytikrės.
  - Visos 15 `unknown` turi apytikrę datą.
- **CUSIP ir PERMNO imtyje nėra:** SEC jų nepateikia. Tai pagrindinis klausimas tiekėjams.

## 4. Apribojimai

1. **Public float klaidos.** Pvz., AMBIENT CORP turi PF $17,3 mlrd. – greičiausiai XBRL mastelio klaida. Dydžio grupė kai kuriems įrašams gali būti klaidinga.
   - Imties sudarymui tai nesvarbu: dydis naudotas tik stratifikacijai.
2. **Išėjimo tipas** – mūsų V2 klasifikatoriaus rezultatas, ne patvirtintas faktas.
   - Ypač `acquired` (iš 8-K / DEFM14A) ir `delisted_other`.
   - Klasifikacijos klaidos persikeltų į tiekėjų aprėpties vertinimą.
3. **Imtis neatspindi populiacijos proporcijų.** Aprėpties įverčiai bendram skaičiui turi būti perskaičiuojami su svoriais (populiacija ÷ imtis kiekviename langelyje).
4. **2022–26 išėjimai** po V6.2 laikotarpio – svarbu C šeimos 36/60 mėn. langams, bet ne 2012–2021 kohortų pradžiai.
5. **OTC ir ne nacionalinių biržų** išėjimai į populiaciją nepatenka (V2 visatos apibrėžimas).

## 5. Neišspręsti klausimai (savininkui ir tiekėjams)

1. Ar tiekėjas gali sutapdinti pagal CIK ar pavadinimą (be tickerio)? Kokia CIK ↔ jų ID atitikmenų aprėptis?
2. Ar bankrotų išbraukimai turi kainas iki pat išbraukimo, ir ar yra delisting return (CRSP DLRET analogas)?
3. Ar įsigijimams žinoma atlygio forma ir suma (cash / stock)? Be to `acquired_unknown` lieka.
4. Ar istoriniai tickeriai ir CUSIP pateikiami su galiojimo intervalais?
5. Licencija: ar leidžiama naudoti vidiniams tyrimams, saugoti išvestinius rodiklius ir atlikti aprėpties patikrą su mūsų imtimi prieš pirkimą?
6. **Hipotezė (netikrinta):** tickerius galima būtų atkurti iš `dei:TradingSymbol` XBRL viršelio duomenų. Tai nemokamas SEC šaltinis, bet nauja integracija – reikia atskiro patvirtinimo.

**Tiekėjų užklausų juodraščiai:** `INVESTAI_V65_D1_PROVIDER_INQUIRIES.md` (NESIŲSTI; gavėjus tvirtina savininkas).

**Kitas žingsnis (tik po patvirtinimo):** perduoti imtį (CIK, pavadinimas, išėjimo data ir tipas – be jokių vidinių rodiklių) pasirinktiems tiekėjams. Gautą aprėptį vertinti `v6/d1_gate.py` (riba 0,90 / 0,80; 45 d. galas).
