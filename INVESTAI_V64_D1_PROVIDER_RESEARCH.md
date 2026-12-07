# InvestAI V6.4 – D1: išbrauktų įmonių kainų tiekėjų tyrimas

**Būsena: D1 NEIŠSPRĘSTAS.**
- Nė vieno tiekėjo aprėptis mūsų visatai nepatikrinta realiais duomenimis.
- Pirkimų, prenumeratų ir mokamų API užklausų nebuvo.
- Tyrimas atliktas 2026-12-07; kainos ir sąlygos keičiasi, todėl prieš bet kokį sprendimą būtina patikrinti iš naujo.

## 1. Ko reikia (D1 reikalavimai)

- **Aprėptis:** JAV įmonės, išėjusios iš biržos 2012–2026 m. Tai 2012–2021 m. kohortos su 12–60 mėn. langais:
  - 36 mėn. langai: 5 306 išėjimai, iš jų 3 472 įsigijimai, 609 bankrotai, 915 kiti (V6.3);
  - 60 mėn. langai: 8 030 išėjimų.
- **Duomenys:**
  - kainos iki išėjimo;
  - delistingo grąža arba galutinė išmoka;
  - skaidymai ir dividendai (bendra grąža);
  - tickerių keitimai;
  - stabilus identifikatorius, susiejamas su SEC CIK.
- **Vartai (nekeičiami):**
  - bendra aprėptis ≥ 90 %, bankrutavusių ≥ 80 %;
  - matuojama atskirai pagal tipą (delisted_other / acquired / bankrupt), kohortos metus ir dydžio grupę – `v6/d1_gate.py`.

## 2. Jau turimas realus įrodymas

**EODHD auditas (V5, 2026-12-05, paleidimas 47446468130):**
- išbrauktų aprėptis **59,3 %**, bankrutavusių – **22,4 %** → vartai nepraeina;
- dalinis rinkinys būtų įtraukęs ~74 % įsigytų ir tik ~22 % bankrutavusių įmonių, t. y. **padidinęs** šališkumą;
- šaltinis: `INVESTAI_V5_IMPLEMENTATION_REPORT.md`, `INVESTAI_V5_STAGE4_DATA_READINESS.md`.

Tai vienintelis išmatuotas tiekėjo rezultatas. **Visi kiti teiginiai žemiau – tiekėjų dokumentacija ar trečiųjų šalių aprašymai, ne mūsų patikra.**

## 3. Tiekėjų palyginimas

| Tiekėjas | Išbrauktos | Bankrotai / įsigijimai | Delistingo grąža | ID / CIK | Istorija | API | Licencija | Kaina (vieša) |
|---|---|---|---|---|---|---|---|---|
| **CRSP** (per WRDS) | Taip – delistingo informacija ir priežastis | Delistingo kodai | **Taip** (DLRET) | PERMNO / PERMCO; CIK – per Compustat ryšį | NYSE nuo 1925 m.; NYSE, NYSE American, NASDAQ, Arca | WRDS / Python | Akademinė ar institucinė; draudžia perduoti, platinti, komerciškai naudoti | Neskelbiama; WRDS – „susisiekite“. Individualiems investuotojams nepritaikyta |
| **Norgate Data** (US Stocks Platinum / Diamond) | Taip; žymima simboliu su priesaga, pvz. `ALOG-201806` | Visi išbraukti; į OTC perkeltos **ne**laikomos išbrauktomis (lieka „dabartinės“) | Ne (tik paskutinė kaina) | Tickeris su priesaga; CIK – nėra (reikia susieti) | Platinum – nuo 1990 m., Diamond – nuo 1950 m. | Windows atnaujinimo programa + Python | Asmeninis naudojimas (patikrinti) | Platinum 12 mėn. **USD 630**; bandomasis 21 d., tik 2 m. istorija |
| **Sharadar** (Nasdaq Data Link) | Taip (aktyvūs ir išbraukti) | Patvirtinti | Patvirtinti | `permaticker`; CIK – patvirtinti | Kainos nuo 1998 m. | REST / lentelės | Asmeninė, neperduodama; profesionalams – per Nasdaq Data Link | Dabartinė kaina nežinoma (2017 m. – nuo $50/mėn.) |
| **EODHD** | Taip; `_old` žymėjimas pakartotinai naudojamiems tickeriams | **Išmatuota: 22,4 % bankrutavusių** | Ne | Tickeris; CIK – fundamentaliuose duomenyse (patikrinti) | Iki 2018 m. išbrauktoms – tik dienos kainos | REST | Asmeninis; komercinis – nuo $499/mėn. | Dienos kainos ~$19,99/mėn. |
| **Massive** (buv. Polygon) | Taip: `active=false`, `delisted_utc` | Patvirtinti | Ne | Tickeris + įvykiai; CIK – patvirtinti | Basic 2 m., Starter 5 m., Developer 10 m., **Advanced 20+ m.** | REST + failai | Individualus, ne profesionalams; verslui – atskirai | Advanced $199/mėn. (individualus) |
| **Tiingo** | Tik tickeriams, **kurie dar nepanaudoti iš naujo** | Patvirtinti | Ne | Tickeris | – | REST | Patvirtinti | Patvirtinti |
| **FirstRate Data** (Stocks Complete) | > 7 000 išbrauktų akcijų | Patvirtinti | Ne | Tickeris | 2000-01 – 2026-07 | Failai | Patvirtinti | Atnaujinimai $59,95/mėn. (paketo kaina – patvirtinti) |
| **QuantConnect US Equity Security Master** | Taip (be išlikimo šališkumo) | Patvirtinti | Patvirtinti | QC simbolika | – | Tik LEAN / QC | QC sąlygos | Security Master $600/m. (Quant Researcher); kainos atskirai |
| **Premium Data** (Norgate giminingas) | **Nebeparduoda** išbrauktų istorijos | – | – | – | – | – | Asmeninis | – |

**Šaltiniai (patikrinta 2026-12-07):**
- **CRSP:**
  - https://www.crsp.org/subscription-information/
  - https://datacenter.safe-frankfurt.de/_tutorials/slides/Introduction_CRSP_Stock_Market_Database.pdf
  - https://library.novasbe.unl.pt/databases/crsp-us-stock
  - https://licenses.library.ubc.ca/CenterForResearchInSecurityPrices_CRSPMultipleDatabases
  - https://wrds-www.wharton.upenn.edu/pages/about/what-wrds/
- **Norgate:**
  - https://norgatedata.com/stockmarketpackages.php
  - https://norgatedata.com/data-content-tables.php
  - https://norgatedata.com/subscribe/freetrial.php
- **Sharadar:**
  - https://quantrocket.com/pricing/data/sharadar
  - https://docs-2-5--quantrocket.netlify.app/data
  - https://www.waterstechnology.com/node/2382777
- **EODHD:**
  - https://eodhd.com/financial-apis/delisted-stock-companies-data
  - https://eodhd.com/financial-apis/review-delisted-stock-companies-data
  - https://eodhd.com/pricing
  - https://eodhd.com/commercial-pricing
- **Massive:**
  - https://massive.com/knowledge-base/article/what-does-massive-do-with-delisted-tickers
  - https://massive.com/pricing
  - https://massive.com/stocks
  - https://www.massive.com/blog/understanding-professional-status
  - https://stonkscapital.substack.com/p/massive-problems-part-1 (trečioji šalis – ne visi neaktyvūs tickeriai turi `delisted_utc`)
- **Tiingo:** https://api.tiingo.com/documentation/appendix/symbology
- **FirstRate Data:** https://firstratedata.com/b/22/
- **QuantConnect:** https://quantconnect.com/docs/v2/lean-cli/datasets/quantconnect/download-in-bulk/us-equity-coarse-universe
- **Premium Data:** https://mail.premiumdata.net/products/premiumdata/ushistorical.php

## 4. Pagrindiniai apribojimai

1. **Rinkodaros teiginiai ≠ aprėptis.** EODHD skelbia išbrauktų įmonių istoriją, bet mūsų matavimas parodė 22 % bankrutavusių. Tas pats gali būti ir kitiems.
2. **Mažos įmonės ir OTC.**
   - Didelė mūsų visatos dalis – mažos įmonės, kurios prieš bankrotą dažnai pereina į OTC.
   - Norgate tokių nelaiko išbrauktomis.
   - CRSP apima tik biržas – OTC prekybos po išbraukimo nėra, bet DLRET šią spragą iš dalies kompensuoja.
3. **Delistingo grąža.** Tik CRSP turi tiesioginę DLRET. Kitiems reikėtų 4 etapo išėjimų scenarijų (bazinis / konservatyvus / optimistinis).
4. **Identifikatoriai.** CIK ↔ tickeris istoriškai nestabilus (pakartotinai naudojami tickeriai – EODHD `_old`, Tiingo). Reikės susiejimo pagal pavadinimą, datas ir, jei įmanoma, CUSIP. Jo kokybę reikia patikrinti atskirai.
5. **Licencijos.**
   - Visi prieinami variantai yra asmeninio arba nekomercinio naudojimo.
   - InvestAI viešos išvestys (svetainė, Telegram) būtų licencijos pažeidimas be komercinės licencijos (V5 4.4 licencijų auditas).
   - Bet koks naudojimas – tik vidiniams tyrimams.
6. **Bandomosios versijos** (Norgate – 2 m. istorija, Massive Basic – 2 m.) neleidžia patikrinti 2012–2021 m. kohortų.

## 5. Nežinomieji – reikia raštiško tiekėjo patvirtinimo

| Klausimas | Tiekėjai |
|---|---|
| Aprėptis mūsų išėjimų imčiai (CIK, pavadinimas, paskutinis tickeris, išėjimo data, tipas) – % su kainomis iki išėjimo | Visi |
| Bankrutavusių įmonių, perėjusių į OTC, kainos po išbraukimo | Norgate, Sharadar, Massive |
| CIK arba CUSIP laukas istoriniams tickeriams | Sharadar, Massive, Norgate |
| Delistingo grąža ar galutinė išmoka įsigijimuose | Visi, išskyrus CRSP |
| Licencija: vidinis tyrimas, išvestiniai rezultatai, viešos agreguotos išvados | Visi |
| CRSP prieiga be universiteto (individuali ar mažos įmonės licencija) ir kaina | CRSP / WRDS |
| Dabartinė Sharadar kaina ir istorinis gylis | Sharadar |

## 6. Rekomendacija (be pirkimo – reikia savininko patvirtinimo)

1. **Sudaryti patikros imtį** iš V6.3 duomenų – ne daugiau kaip 300 išėjusių įmonių, stratifikuotų pagal tipą, metus ir dydį. Laukai: CIK, pavadinimas iš SEC, paskutinis tickeris, išėjimo data. Nemokama, deterministiška, nieko nesiunčiama.
2. **Pateikti imtį su raštišku užklausimu** Norgate, Sharadar ir CRSP/WRDS. Tai pigiausi kandidatai su aiškiai deklaruotomis išbrauktomis įmonėmis; CRSP – kokybės etalonas. Paprašyti aprėpties šiai imčiai ir licencijos sąlygų.
3. **Tik gavus įrodymą** svarstyti pirkimą ir prieš integraciją paleisti `v6/d1_gate.py` su realiu tiekėjo failu. Pirkimas ir integracija – atskiri savininko sprendimai.
4. **Atsarginis variantas,** jei vartai nepraeina: C šeima lieka užblokuota, o grąžų tyrimai – tik perspektyvūs (snapshot'ai nuo patvirtinimo datos).

**D1 – NEIŠSPRĘSTAS. Nė vienas tiekėjas nepatvirtintas.**
