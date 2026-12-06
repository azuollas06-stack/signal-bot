# InvestAI V6.2 – Form 4 ir FRED šaltinių, licencijų ir aprėpties ataskaita

**Būsena:**
- Abu šaltiniai naudoti **tik vidiniam V6.2 profiliavimui**, kaip patvirtino savininkas 2026-12-06.
- Nė vienas požymis neįtrauktas į modelių rinkinius: statusas `profiling_only`, taisyklė E6.
- Viešų ar komercinių išvesčių nėra.

Registras – `v6/data_sources_v6.json`. Jis atitinka V5 registro schemą v2 (`problems()` = tuščia). `public_display` = NOT_APPROVED, `redistribution` = NOT_APPROVED.

## 1. SEC Form 3/4/5 (Insider Transactions Data Sets)

| Laukas | Reikšmė |
|---|---|
| Šaltinis | `https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{YYYY}q{Q}_form345.zip` |
| Teisės | SEC – vieša informacija; prieigos taisyklės: deklaruotas User-Agent, ≤ 10 užklausų/s. Vidiniai tyrimai – APPROVED (savininko sprendimas). Komercinis naudojimas ir išvestiniai rezultatai – REQUIRES_REVIEW; viešas rodymas ir platinimas – NOT_APPROVED |
| Atsisiųsta | 48 / 48 ketvirčiai (2010 Q1 – 2021 Q4), 0 nepavykusių; 2026-12-06 11:29–11:30 UTC |
| Kilmė | Kiekvienam ketvirčiui – URL, atsisiuntimo laikas, HTTP Last-Modified, dydis, SHA-256 (`out_v6/stage2/form345_provenance.json`). Pvz., 2010 Q1: 13 765 513 B, SHA-256 `bd7c7eaf…2849`, Last-Modified 2022-09-02 |
| Pranešimų (3/4/5 ir /A) | 2 541 197 |
| Sandorių (P/S, direktoriai ir vadovai, be pataisymų) | 1 302 972 (pirkimų 311 981, pardavimų 990 991) |
| PIT taisyklė | Tik `FILING_DATE ≤ t` (ne sandorio data); testas – 0 skirtumų |
| Trūkumas | Iki t nėra nė vieno Form 3/4/5 nuo 2010 Q1 → NaN; kitaip 0 sandorių – tikras nulis |

**Aprėptis** (eilutės su žinoma reikšme; `f4_buy_n_12m`):

| Pjūvis | Aprėptis |
|---|---|
| Visos (2012–2021) | 99,5 % |
| Su kainomis / be kainų | 99,6 % / 99,3 % |
| Public float kvintiliai Q1–Q5 | 99,0 % / 99,6 % / 99,7 % / 99,7 % / 99,4 % |
| Metai | 99,2–99,6 % kiekvienais metais |
| `f4_net_value_pf_12m` (reikia public float) | 93,6–97,3 % pagal metus |

- **Sandorių dažnis:** eilutės su bent vienu pirkimu per 12 mėn. – 46,6 %; su pardavimu – 73,9 %.

**Kokybė ir apribojimai:**
- **Kam taikoma:** tik direktoriai ir vadovai (`RPTOWNER_RELATIONSHIP` turi „Director“ arba „Officer“). 10 % savininkai be šių pareigų neįtraukti.
- **Pataisymai (4/A, 5/A):** skaičiuojami kaip pranešimai, bet jų sandoriai neįtraukiami, kad nebūtų dvigubo skaičiavimo. Jei pataisymas iš tikrųjų pakeitė sandorio duomenis, naudojamas originalas.
- **Sandorio vertė** = akcijos × kaina. Kaina kartais nenurodyta → vertė NaN, bet sandoris skaičiuojamas.
- **Atrankos zondas:** pardavimų skaičius ir pranešimų dažnis atskiria „listinguota šiandien“ tarp kainuotų įmonių (0,70–0,71). Tikėtina, kad tai dydžio ir likvidumo atspindys. Žr. atrankos ataskaitą.
- **Rinkinio failai paskelbti 2022-09-02 (Last-Modified):** SEC galėjo vėliau atnaujinti archyvą. PIT užtikrina pranešimo data, ne failo data.

## 2. FRED / ALFRED

| Serija | Pirminis šaltinis | Teisių žyma (patikrinta) | Kaip patikrinta | PIT | Vintažai |
|---|---|---|---|---|---|
| `DGS10` – 10 m. iždo pajamingumas | Board of Governors of the Federal Reserve System (H.15) | **Public Domain: Citation Requested** | FRED serijos puslapis (žyma tekste) | ALFRED vintažas kiekvienai kohortos datai | 10 / 10 |
| `DGS3MO` – 3 mėn. iždo pajamingumas | Board of Governors (H.15) | **Public Domain: Citation Requested** | Tas pats | Tas pats | 10 / 10 |
| `UNRATE` – nedarbo lygis | U.S. Bureau of Labor Statistics | **Public Domain: Citation Requested** | Tas pats | Tas pats (perskaičiuojama serija – vintažai būtini) | 10 / 10 |

**Gavimas ir PIT:**
- **Be API rakto:** `FRED_API_KEY` paslapties nėra. Naudoti oficialūs CSV atsisiuntimai: `fredgraph.csv` (naujausia versija – tik informacijai) ir `alfredgraph.csv?id=…&vintage_date=YYYY-12-31` kiekvienai 2012–2021 m. kohortos datai.
- **Vintažo patikra:** kiekvienas vintažo CSV priimtas tik tada, kai paskutinis jo stebėjimas ne vėlesnis nei vintažo data. Tai rodo, kad gauta to meto versija, ne naujausia. Kiekvienai serijai ir datai įrašytas atsakymo SHA-256 (`fred_meta.json` → `vintage_log`).
- **PIT reikšmė datai t:** naujausias stebėjimas vintaže, galiojusiame t, kai stebėjimo data ≤ t (H.15 – t − 1 d., skelbiama kitą darbo dieną).
  - Pavyzdys 2015-12-31: DGS10 – 2015-12-30 stebėjimas; UNRATE – 2015 m. lapkričio reikšmė (gruodžio duomenys paskelbti 2016-01-08).
- **Patikra:** 0 pažeidimų (vintažas ir stebėjimas ≤ t).
- **Gauta:** 2026-12-06 11:29 UTC. Aprėptis – 100 % visoms kohortos datoms.

**Reikšmės** (vienodos visoms įmonėms datoje):

| Data | 10 m. | 3 mėn. | Nuolydis | Nedarbas | Nedarbo pokytis per 12 mėn. |
|---|---|---|---|---|---|
| 2012-12-31 | 1,73 | 0,01 | 1,72 | 7,7 | −1,0 |
| 2013-12-31 | 2,99 | 0,07 | 2,92 | 7,0 | −0,8 |
| 2014-12-31 | 2,20 | 0,03 | 2,17 | 5,8 | −1,2 |
| 2015-12-31 | 2,31 | 0,21 | 2,10 | 5,0 | −0,8 |

Visos 10 datų – `results.json` → `fred.values_by_date`.

**Nenaudota, priežastys:**
- **Moody's serijos (BAA10Y, AAA)** – autorių teisių saugomos (Copyrighted).
- **USREC (NBER recesijos)** – datos paskelbiamos po kelių mėnesių, todėl tai ateities informacija.

**FRED apribojimai:**
- **Naudojimo sąlygos:** FRED Services Terms of Use leidžia nekomercinį naudojimą ir duomenų atsisiuntimą, bet draudžia masinį kopijavimą. Automatizuotai naudoti reikėtų FRED API pagal jo atskiras sąlygas.
- **Šiame etape:** atsisiųsta 3 puslapiai + 33 CSV failai. Ateičiai rekomenduojamas nemokamas FRED API raktas (`FRED_API_KEY`) – tada teisių žyma tikrinama per API (`/fred/series/tags`), o ne iš puslapio teksto.
- **Sertifikavimas:** „Public Domain“ žyma nustatyta iš serijos puslapio teksto. Tai mechaninis tikrinimas, ne teisinė išvada.
- **Konstanta skerspjūvyje:** makro požymiai vienodi visoms įmonėms kohortoje. Jie gali padėti tik sąveikose (C šeima), o su 10 kohortų perdėto pritaikymo rizika labai didelė.

## 3. Ką reikėtų nuspręsti prieš naudojant modeliuose (ne šiame etape)

1. Ar Form 4 požymiai gali tapti C šeimos kandidatais (taip pat A/B – įmonėms be kainų jie prieinami)?
2. Ar FRED makro požymiai iš viso reikalingi, turint tik 10 kohortų datų?
3. FRED API raktas (nemokamas) – jei makro bus naudojamas toliau.
