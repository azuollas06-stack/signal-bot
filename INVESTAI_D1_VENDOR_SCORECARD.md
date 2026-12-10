# INVESTAI – D1 tiekėjų vertinimo kortelė ir patikros metodika

- **Data:** 2026-12-10.
- **Statusas: D1 NEIŠSPRĘSTAS.** Nė vienas tiekėjas nepatvirtintas realiais duomenimis.
- **Šioje sesijoje:**
  - nieko nepirkta;
  - tiekėjams nerašyta;
  - nauji tiekėjų teiginiai internete netikrinti.
- **Šaltiniai:**
  - `INVESTAI_V64_D1_PROVIDER_RESEARCH.md` (2026-12-07);
  - `INVESTAI_V65_D1_SAMPLE.md`;
  - `v6/d1_gate.py`, `v6/d1_sample.py`;
  - `out_v6/stage5/d1_sample.csv`.

## 1. Ko trūksta C šeimai (grąžų validacijai)

| Poreikis | Kodėl būtinas | Dabartinė būklė |
|---|---|---|
| Kainos iki išėjimo visoms išėjusioms įmonėms | Be jų – išlikimo šališkumas | Yahoo neturi daugumos išbrauktų. EODHD išmatuota: 59,3 % visų, 22,4 % bankrutavusių (V5, run 47446468130) |
| Delistingo grąža arba galutinė išmoka | Paskutinė kaina ≠ investuotojo rezultatas (bankrotas, įsigijimas grynaisiais / akcijomis) | Tik CRSP (DLRET) – tiekėjo dokumentacija; nepatikrinta |
| Prekyba OTC po išbraukimo | Daug mažų įmonių prieš bankrotą pereina į OTC | Norgate į OTC perkeltų nelaiko išbrauktomis (tiekėjo dokumentacija) |
| Stabilus identifikatorius ↔ SEC CIK | Susiejimas su mūsų visata | **Imtyje tik 43 iš 300 įmonių turi tickerį SEC duomenyse** (`INVESTAI_V65_D1_SAMPLE.md` 2 sk.). CUSIP imtyje nėra |
| Aprėptis pagal metus, tipą, dydį | Vartai `v6/d1_gate.py`: ≥ 90 % visų, ≥ 80 % bankrutavusių | Neišmatuota nė vienam tiekėjui, išskyrus EODHD |
| Licencija vidiniam tyrimui ir išvestiniams rezultatams | Viešos išvestys = komercinis naudojimas | Visi prieinami variantai – asmeniniai arba akademiniai (tiekėjų sąlygos, 2026-12-07) |

**Svarbus naujas radinys (identifikatoriai):**
- Patikros imtis turi tik dabartinius SEC tickerius. Išbrauktos įmonės jų dažniausiai nebeturi.
- Be istorinio tickerio arba CUSIP tiekėjo failo neįmanoma patikimai susieti su imtimi.
- **Prieš siunčiant imtį** reikia ją papildyti istoriniais identifikatoriais iš nemokamų SEC šaltinių (3.3 sk.). Kitaip net geras tiekėjas gaus žemą „aprėptį“ dėl susiejimo, o ne dėl duomenų trūkumo.

## 2. Vertinimo kortelė

**Žymėjimas:**
- **F** – patvirtintas faktas (mūsų matavimas);
- **T** – tiekėjo teiginys (jo dokumentacija);
- **D** – trečiųjų šalių dokumentas;
- **?** – nežinoma.

| Kriterijus (reikiamas įrodymas) | CRSP / WRDS | Norgate | Sharadar | Massive | FirstRate | QuantConnect | EODHD |
|---|---|---|---|---|---|---|---|
| **Bankrotai** (istoriniai bankrutavusių vertybinių popierių duomenys) | T: delistingo kodai | T: visi išbraukti | T / ? | T / ?; D: ne visi neaktyvūs turi `delisted_utc` | T: > 7 000 išbrauktų | T: be išlikimo šališkumo | **F: 22,4 %** |
| **Įsigijimai** (galutinis atlygis) | T: DLRET apima | ? (tik paskutinė kaina) | ? | ? | ? | ? | ? (≈ 74 % įsigytų – F, V5) |
| **Delistingo grąža** (tikra) | T: DLRET | T: nėra | ? | T: nėra | T: nėra | ? | T: nėra |
| **OTC tęstinumas** | T: tik biržos (DLRET kompensuoja) | T: OTC perkeltų nelaiko išbrauktomis | ? | ? | ? | ? | ? |
| **Identifikatoriai** (CIK, CUSIP, tickerių istorija) | T: PERMNO; CIK per Compustat; CUSIP | T: tickeris su priesaga; CIK – nėra | T: `permaticker`; CIK – ? | T: tickeris + įvykiai; CIK – ? | T: tickeris | T: QC simboliai | T: `_old`; CIK fundamentaliuose – ? |
| **Aprėptis** (pagal metus, tipą, dydį) | ? | ? | ? | ? | ? | ? | **F: 59,3 % / 22,4 % – NO-GO** |
| **Licencija** (tyrimas ir komercinės teisės) | T: akademinė; draudžia platinti ir komerciškai | T: asmeninis (patikrinti) | T: asmeninė, neperduodama | T: individualus, ne profesionalams | ? | T: QC sąlygos | T: asmeninis; komercinė – atskirai |
| **Kaina** (patikrinta dabartinė) | ? („susisiekite“) | T: ~USD 630 / 12 mėn. (2026-12-07) | ? | T: USD 199 / mėn. (Advanced, individualus) | T: USD 59,95 / mėn. atnaujinimai | T: USD 600 / m. | T: ~USD 19,99 / mėn. |
| **Bandomoji versija** tinka 2012–2021 patikrai | ? | T: 2 m. istorija – **netinka** | ? | T: Basic 2 m. – **netinka** | ? | ? | – |
| **Išvada** | Kokybės etalonas; prieinamumas individualiam projektui – ? | Kandidatas | Kandidatas | Kandidatas (OTC / ID – ?) | Kandidatas (ID – ?) | Tik QC aplinkoje | **Atmesta (F)** |

**Kainos** – iš 2026-12-07 tyrimo. Šioje sesijoje jos nepatikrintos iš naujo ir **negali būti laikomos dabartinėmis**.

**Ar kuris nors tiekėjas atitinka vartus: NEŽINOMA.** Tai neįrodyta nė vienam.

## 3. Patikros metodika (paruošta, nevykdyta)

### 3.1 Minimali patikros imtis

**Bazė:** esama 300 įmonių imtis (`out_v6/stage5/d1_sample.csv`), deterministinė, stratifikuota.

| Tipas | Imtis | Populiacija |
|---|---|---|
| bankrupt | 90 | 335 |
| acquired | 90 | 1 744 |
| delisted_other | 75 | 396 |
| went_private | 30 | 161 |
| unknown | 15 | 18 |

**Statistinis pakankamumas:**
- Su 90 bankrutavusių 95 % Wilson intervalas prie 80 % aprėpties yra [0,706; 0,870] (≈ −9 / +7 p. p.). Vadinasi, 80 % vartas, vertinant apatine riba, patvirtinamas tik tada, kai stebima ≥ 80 / 90 = 0,889. Skaičiavimas – 3.4 sk.
- Jei reikia tikslesnio sprendimo: išplėsti bankrutavusių imtį iki visos populiacijos (335). Kitų tipų imtis lieka.

**Papildyti prieš siunčiant** (nemokami SEC šaltiniai):
- istoriniai tickeriai iš `dei:TradingSymbol` (XBRL, nuo ~2019) ir iš ataskaitų viršelių;
- vertybinio popieriaus klasė;
- birža prieš išėjimą (8-A12B / 25-NSE);
- pavadinimų istorija (`formerNames`).

CUSIP iš nemokamų SEC šaltinių patikimai negaunamas – **?**.

### 3.2 Aprėpties patikros scenarijaus specifikacija (`d1_verify`, neįgyvendinta)

**Įvestys:**
- imtis (CIK, identifikatoriai, išėjimo data ir tipas, paskutinė kohorta, dydis);
- tiekėjo failas (identifikatorius, datos, kainos, korporaciniai veiksmai, delistingo įvykiai).

**Žingsniai:**
1. Susiejimas pagal 3.3 sk.; kiekvienai įmonei įrašomas susiejimo lygis.
2. Kainų aprėptis – `v6/d1_gate.covered()`: pirmas stebėjimas ≤ kohortos data, paskutinis ≥ išėjimo data − 45 d.
3. Papildomai:
   - **delistingo įvykis** – ar yra delistingo data / kodas ±10 d. nuo SEC išėjimo datos;
   - **galutinė vertė** – ar yra delistingo grąža arba galutinis atlygis; įsigijimams sutikrinti su SEC DEFM14A / 8-K 2.01 (rankinė 20 įmonių imtis);
   - **OTC** – ar yra stebėjimų po išbraukimo.
4. Agregavimas (svoriai – 3.4 sk.):
   - pagal tipą, metų grupę, dydį;
   - bendra populiacijos svertinė aprėptis su Wilson PI.

**Išvestis:**
- `d1_verify_<tiekėjas>.json` – tik agreguoti skaičiai, be tiekėjo duomenų perdavimo;
- licencijos pastaba.

**Deterministiška, be tinklo.** Vertina tik pateiktą failą.

### 3.3 CIK / CUSIP susiejimo validacija

| Lygis | Taisyklė | Laikomas susietu |
|---|---|---|
| L1 | Tiekėjas pateikia CIK arba CUSIP, sutampantį su SEC | Taip |
| L2 | Istorinis tickeris (pagal datas) + pavadinimo panašumas ≥ 0,9 (normalizuotas) + išėjimo data ±10 d. | Taip |
| L3 | Tik pavadinimas + datos | Ne (tik rankinei peržiūrai) |
| L0 | Nerasta | Ne |

**Kontrolės:**
- **rankinė patikra:** atsitiktinai 20 L2 susiejimų;
- **klaidingi susiejimai:** pakartotinai naudoti tickeriai – vienas tickeris, dvi įmonės skirtingais laikotarpiais;
- **riba:** L2 klaidų > 5 % → L2 nenaudojamas, aprėptis skaičiuojama tik su L1.

### 3.4 Svertinė aprėpties metodika

Imtis stratifikuota ne proporcingai (pvz., įsigijimų – 90 iš 1 744). Todėl:

- **Sluoksnio svoris:** wₕ = Nₕ / nₕ (populiacija / imtis sluoksnyje: tipas × metų grupė × dydis).
- **Svertinė aprėptis:** Ĉ = Σ wₕ · covₕ / Σ wₕ · nₕ.
- **PI:** stratifikuotas bootstrap (2 000) arba Wilson su efektyviu imties dydžiu nₑ = (Σw)² / Σw².
- **Vartai** (`v6/d1_gate.py`, nekeičiami):
  - bendra svertinė ≥ 90 %;
  - bankrutavusių ≥ 80 %;
  - **apatinė PI riba** naudojama kaip konservatyvus sprendimas; taškinis įvertis – tik informacinis. Šią taisyklę reikia užfiksuoti prieš matavimą – savininko sprendimas.
- **Pavyzdys (skaičiavimas):** n = 90, stebima 0,80 → Wilson 95 % PI [0,706; 0,870]. Mažiausia stebėta aprėptis, kurios apatinė riba ≥ 0,80, – 80 / 90 = 0,889 (riba 0,807).

### 3.5 D1 GO / NO-GO ataskaitos šablonas

1. Tiekėjas, produkto pavadinimas, duomenų failo data ir SHA-256, licencijos tekstas (citata ir nuoroda).
2. Susiejimas: L1 / L2 / L0 dalys pagal tipą; rankinės patikros klaidų dalis.
3. Kainų aprėptis: svertinė ir nesvertinė; pagal tipą, metų grupę, dydį; Wilson PI.
4. Delistingo grąža ir galutinis atlygis: dalis su reikšme; sutikrinimas su SEC (20 įmonių).
5. OTC tęstinumas: dalis.
6. Vartų sprendimas (≥ 90 % / ≥ 80 %, apatinė PI riba): **GO / NO-GO**.
7. Licencija: vidinis tyrimas / išvestiniai rezultatai / viešos agreguotos išvados – leidžiama / draudžiama / **legal review required**.
8. Kaina ir terminai (patikrinti iš tiekėjo, data).
9. Likusios rizikos.

## 4. Nežinomieji ir rizikos

**Nežinomieji:**
- tikra aprėptis;
- CIK ar CUSIP prieinamumas;
- delistingo grąža (išskyrus CRSP);
- OTC tęstinumas;
- licencijos išvestiniams rezultatams;
- dabartinės kainos;
- CRSP prieinamumas individualiam projektui.

**Rizikos:**
- **Susiejimas:** tiekėjo „aprėptis“ gali būti sumažinta dėl susiejimo, o ne duomenų trūkumo (1 sk. radinys).
- **Bandomosios versijos:** trumpos (2 m.) – 2012–2021 nepatikrinamos.
- **Licencija:** asmeninė licencija neleidžia viešų išvesčių.

## 5. Rekomendacijos (savininko sprendimui)

1. **Pirmiausia** (nemokama, be tiekėjų): papildyti imtį istoriniais SEC identifikatoriais (3.1 sk.). Tai kodo darbas – reikia leidimo.
2. Užfiksuoti 3.4 sk. sprendimo taisyklę (apatinė PI riba) **prieš** bet kokį matavimą.
3. Tik po to – savininko sprendimas dėl užklausų (Norgate, Sharadar, CRSP / WRDS) pagal `INVESTAI_V65_D1_PROVIDER_INQUIRIES.md`.
4. Kol D1 neišspręstas – C šeima ir V7 grąžų išvados lieka blokuotos. Perspektyvinis V7.1 snapshot'as nuo D1 nepriklauso.
