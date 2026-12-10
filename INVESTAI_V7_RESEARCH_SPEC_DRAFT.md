# INVESTAI V7 – tyrimo specifikacijos JUODRAŠTIS (tik planas, neįgyvendinama)

- **Data:** 2026-12-10. Savininko užklausa – 2026-12-10.
- **Statusas: JUODRAŠTIS; kryptis patvirtinta (G0, 2026-12-10 17:59)** su sąlyga patikslinti, kad EV/Sales ir atvirkštinis DCF yra rinkos lūkesčių **aproksimacijos** (žr. 2.3). Joks įgyvendinimas, mokymas, duomenų pirkimas, mokami API ar tiekėjų kontaktai be atskiro savininko leidimo.
- **V7 atskirtas nuo V6/H1.** V7 neliečia V6 modelių, požymių, tikslų, H1 registracijos (E1 `4920ebd`) ir H1 užantspauduotų failų.

## 1. Kodėl V7

V6 parodė (tiriamuoju lygiu, turimų etikečių imtyje), kad galima **numatyti įmonės pajamų augimą** geriau nei paprasti etalonai. Tačiau tai neatsako į investavimo klausimą.

| # | Problema | Kodėl svarbu |
|---|---|---|
| P1 | Ryšys tarp verslo augimo prognozės ir akcijų grąžos | Augimas ≠ grąža. Laukiamas augimas dažnai jau įkainotas |
| P2 | Papildoma vertė prieš paprastą augimo tęstinumą ir rinkos lūkesčius | V6 signalas daugiausia remiasi praeities augimu ir 8-K įvykiais, kurie gerai žinomi rinkai |
| P3 | D1: išbrauktos įmonės, bankrotai, įsigijimai | Be jų grąžos analizė turi išlikimo šališkumą. V6 rodė, kad aukšto balo įmonės dažniau neturi etiketės |
| P4 | Tikrai perspektyvinis testas | Visi retrospektyvūs holdout'ai (įskaitant H1) nėra „akli“ žinių lygmeniu |

## 2. Architektūra

### 2.1 Atskyrimas
- **Atskiros vietos:** kodas `v7/`, rezultatai `out_v7/`, eksperimentų žurnalas `out_v7/experiment_log_v7.jsonl`, registras `out_v7/registry_v7.json`.
- **V6 artefaktai V7 tik skaitomi**, prisegti per SHA: požymių rinkinys, tikslai, E2 užšaldyti modeliai (kai bus).
- **H1 apsauga** (`v6/h1_guard.py`) V7 galioja pilnai. V7 negali naudoti 2023–2024 kohortų rezultatų nei kūrimui, nei atrankai, kol H1 neatvertas (E4).
- **Po E4** H1 kohortas V7 kūrime galima naudoti tik pažymėjus, kad jos nebėra testo imtis.

### 2.2 Sluoksniai

| Sluoksnis | Paskirtis | Pagrindiniai elementai |
|---|---|---|
| L0 | Duomenys be išlikimo šališkumo | Kainos (įskaitant išbrauktas), korporaciniai veiksmai, delistingo grąža / išmoka, bankrotų ir įsigijimų baigtys, likvidumas (apyvarta) |
| L1 | Rinkos lūkesčių aproksimacijos | Iš kainos išvestos **aproksimacijos** (ne tiesioginės rinkos prognozės): EV/Sales, EV/EBIT, atvirkštinės DCF implikuotas augimas, 12–1 mėn. momentum; (pasirinktinai) analitikų konsensusas |
| L2 | Signalai (užšaldyti) | V6 `g12` balas iš E2 modelio (≤ 2021; nekeičiamas); paprastas augimo tęstinumo signalas; etalonai |
| L3 | Grąžos tikslai | 12 mėn. bendra grąža (su delistingo grąža); perteklinė grąža prieš rinką ir prieš charakteristikomis suderintą etaloną (dydis × vertė × momentum); „augimo staigmena“ = faktinis augimas − atvirkštinės DCF implikuotas augimas (aproksimacija) |
| L4 | Vertinimas | Kohortų skerspjūvio testai (5 sk.) |
| L5 | Perspektyvinis registras | Užšaldyto balo snapshot'as datai t, SHA ir git įrašas prieš bet kokią ateities informaciją; rezultatai įvertinami vėliau |

### 2.3 Pagrindinė idėja P2 be mokamų konsensuso duomenų
Rinkos lūkesčiai nestebimi tiesiogiai. V7 juos **aproksimuoja** iš kainos:

- **EV/Sales (ir EV/EBIT)** – santykinio įvertinimo rodikliai. Aukštas EV/Sales *suderinamas* su aukštais augimo lūkesčiais, bet taip pat atspindi maržas, riziką (diskonto normą), kapitalo grąžą, sektorių ir rinkos nuotaiką. Tai **ne** rinkos augimo prognozė.
- **Atvirkštinė DCF** – augimas, kuris *pagal pasirinktą modelį* (diskonto norma, marža, horizontas, galutinis augimas) pateisintų dabartinę kainą. Rezultatas priklauso nuo šių prielaidų. Tai **modelio išvestinė aproksimacija, ne tiesioginė rinkos prognozė**.
- **Pasekmės:** prielaidos registruojamos iš anksto; rezultatai pateikiami su jautrumu prielaidoms (pvz., kelios diskonto normos ir maržos); išvados formuluojamos kaip „palyginti su kainos implikuotomis lūkesčių aproksimacijomis“, ne „palyginti su rinkos lūkesčiais“. Jei analitikų konsensusas kada nors bus licencijuotas, jis – tiesioginis (nors irgi netobulas) lūkesčių matas ir palyginimas su juo atskiras.

Tikrinama:
1. Ar modelio balas prognozuoja **augimo staigmeną** (faktinis augimas − atvirkštinės DCF implikuotas augimas; aproksimacija), o ne tik patį augimą.
2. Ar balas paaiškina grąžą, kontroliuojant augimo tęstinumą, vertę, momentum ir kitus veiksnius.

## 3. Duomenų šaltiniai ir licencijos

Licencijų vertinimas – pagal vidinį registrą (`v5/data_sources.json`) ir V6.4 tyrimą (`INVESTAI_V64_D1_PROVIDER_RESEARCH.md`). **Ne teisinė išvada.** Kainos – iš V6.4 viešų šaltinių; prieš bet kokį sprendimą jas reikia patikrinti.

| Šaltinis | Kam | Išbrauktos / D1 | Licencija (vidinis tyrimas) | Kaina | Statusas |
|---|---|---|---|---|---|
| SEC EDGAR (companyfacts, submissions, FS&Notes, 8-K) | Fundamentai, išėjimų įvykiai (8-K 1.03 bankrotas, 2.01 įsigijimas), susijungimų dokumentai (DEFM14A, S-4) | Išėjimo tipas ir data; įsigijimų atlygis – iš dokumentų (rankinis ar pusiau automatinis ištraukimas) | PUBLIC; vidiniam tyrimui APPROVED | Nemokama | Naudojama |
| Yahoo Finance (yfinance) | Esamų įmonių kainos | Išbrauktų nėra | PERSONAL_USE; vidiniam tyrimui REQUIRES_REVIEW | Nemokama | **Rizika** – netinka D1; licencija neaiški |
| CRSP (per WRDS) | Kokybės etalonas: kainos, DLRET, delistingo kodai | **Taip, su DLRET** | Akademinė / institucinė; draudžia platinti ir komerciškai naudoti | Neskelbiama; individualiems – netinka | UNKNOWN prieiga |
| Norgate Data US Stocks Platinum | Kainos nuo 1990 m., išbrauktos | Taip; be DLRET; į OTC perkeltos neišbrauktos | Asmeninis naudojimas (patikrinti) | ~USD 630 / 12 mėn. (V6.4) | Kandidatas |
| Sharadar (Nasdaq Data Link) | Kainos nuo 1998 m., aktyvios ir išbrauktos, korporaciniai veiksmai | Taip (patvirtinti) | Asmeninė, neperduodama (patvirtinti) | Nežinoma | Kandidatas |
| EODHD | Kainos | **Netinka**: V5 auditas – 22,4 % bankrutavusių | Asmeninis | – | Atmesta |
| Massive (buv. Polygon), FirstRate, QuantConnect | Kainos | Iš dalies | Įvairi | V6.4 lentelė | Atsarginiai |
| Kenneth French Data Library | Rinkos ir veiksnių grąžos (MKT, SMB, HML, MOM, RMW, CMA) | – | Nemokama; tyrimams (sąlygas patikrinti) | Nemokama | Siūloma |
| FRED | Makro, nerizikinga palūkanų norma | – | Vieša; kai kurios eilutės ribotos | Nemokama | Naudojama V6.2 |
| Analitikų konsensusas (I/B/E/S per WRDS, Zacks, FactSet, Visible Alpha ir kt.) | Tiesioginiai lūkesčiai | – | **UNKNOWN** – nepatikrinta | Mokama (tikėtina) | Pasirinktinai, ne būtina |
| UCLA-LoPucki BRD ir kitos bankrotų duomenų bazės | Bankrotų baigtys | Didelės įmonės | **UNKNOWN** | – | Pasirinktinai |

**Rekomendacija:**
- Bazinis V7 kelias – tik SEC + vienas D1 kainų tiekėjas + Kenneth French.
- Analitikų konsensusas ne būtinas: lūkesčiai pirmiausia aproksimuojami iš kainos (2.3) – tai aproksimacija, ne tiesioginis lūkesčių matas.
- D1 tiekėjo pasirinkimas, kontaktai ir pirkimas – tik savininko sprendimas. Imtis ir juodraščiai paruošti V6.5 (`INVESTAI_V65_D1_*`).

## 4. Tikslai ir imtys

- **Kohortos:**
  - kūrimas – 2012–2021 (kaip V6);
  - H1 2023–2024 – tik po E4 ir tik kaip ribota validacija;
  - perspektyva – nuo 2026-12-31.
- **Grąžos tikslai (L3):**
  - 12 mėn. bendra grąža nuo t + 1 prekybos dienos;
  - perteklinė prieš rinką (MKT) ir prieš charakteristikomis suderintą portfelį (dydžio × B/M × momentum kvintiliai);
  - delistingo grąža – iš D1. Be DLRET taikomi scenarijai:
    - bankrotas: −100 % / −30 % / paskutinė kaina (literatūrinė orientacinė reikšmė – patikrinti);
    - įsigijimas: atlygis iš dokumentų / paskutinė kaina.
- **Augimo staigmena:** faktinis `g12` augimas − atvirkštinės DCF implikuotas augimas datai t (aproksimacija; prielaidos registruojamos iš anksto, jautrumas joms – privalomas).
- **Likvidumas:** kaina ≥ USD 1–5 ir apyvartos slenkstis (registruojama prieš paleidimą). Rezultatai pateikiami ir likvidžiai imčiai.

## 5. Testavimo metodika

### 5.1 Retrospektyvus (kūrimo) vertinimas – P1, P2, P3
- **Rangų IC:** Spearman koreliacija tarp balo ir 12 mėn. perteklinės grąžos kiekvienoje kohortoje.
  - Pagrindinis rodiklis – metų vidurkis.
  - PI – blokinis bootstrap pagal kohortas + įmonių klasterių jautrumas.
- **Fama–MacBeth regresija:** grąža ~ balas + kontrolės (augimo tęstinumas, EV/Sales, dydis, B/M, 12–1 momentum, pelningumas, investicijos).
  - Koeficientų laiko eilutės vidurkis; HAC paklaidos.
  - Pagrindinis klausimas – **balo koeficientas su kontrolėmis**.
- **Kvintilių skirtumas:** viršutinis − apatinis kvintilis (lygiaverčiai ir pagal kapitalizaciją svertiniai); pasiskirstymas pagal metus; be 2020–2021 m.
- **Staigmenos testas:** ar balas prognozuoja augimo staigmeną (AUC / IC).
- **D1 ribos:** visi rezultatai su delistingo scenarijais. Išvada turi išlikti visuose scenarijuose.
- **Ekonominė reikšmė:** perteklinė grąža po prielaidinių sandorių kaštų (pvz., 50–100 b. p. per apyvartą; registruojama iš anksto) ir likvidžioje imtyje.
- **Daugkartiniai testai:** iš anksto registruota šeima, Holm. Kaip V6: registracija prieš paleidimą, nekeičiama po rezultatų.

### 5.2 Etalonai

| Etalonas | Aprašymas |
|---|---|
| B0 | Rinka (MKT) ir atsitiktinis |
| B1 | Augimo tęstinumas (`last_growth` rangas) – **pirminis** |
| B2 | Kainos lūkesčių aproksimacijos: EV/Sales ir atvirkštinės DCF implikuotas augimas (atvirkščias rangas – vertė) |
| B3 | Standartiniai veiksniai: dydis, vertė, momentum, pelningumas, investicijos |
| B4 | Paprastas derinys „augimas už protingą kainą“: B1 rangas − B2 rangas |
| B5 | (Pasirinktinai) analitikų konsensusas ir jo revizijos – tik jei licencijuota |

**Pagrindinis klausimas – ar V6 balas prideda vertės prie B1–B4, ne ar lenkia B0.**

### 5.3 Perspektyvinis testas – P4
- **Modelis:** **E2 užšaldytas V6 modelis** (≤ 2021), be jokio pakeitimo. Atskiras V7 permokytas modelis – tik vėliau ir tik po H1 E4.
- **Snapshot'as:** kohorta 2026-12-31.
  - Požymiai su `filed ≤ t`; balai, SHA, kodo versija; git commit su laiko žyma.
  - Sukuriama **iki 2027-03-31**, kol 2027 m. ketvirčių ataskaitos dar neatskleidė rezultatų.
- **Vienas snapshot'as tarnauja abiem tikslams:**

  | Tikslas | Rezultatas žinomas |
  |---|---|
  | Verslas (`g12`) | ~2028-04-30 |
  | Grąža (12 mėn.) | ~2028-01 |

- **Vėlesni snapshot'ai:** kiekvienų metų 12-31 – kaupiama perspektyvinė imtis.
- **Registracija:** perspektyvinio vertinimo kriterijai registruojami **prieš** pirmą snapshot'ą. Rezultatai vertinami vieną kartą kiekvienai kohortai.
- **Apribojimas:** pirmas perspektyvinis rezultatas – tik 2028 m.; statistinė galia bus maža, kol nesukaups ≥ 3–4 kohortų (2030–2031 m.).

## 6. GO / NO-GO kriterijai

| Vartai | GO, jei | NO-GO, jei |
|---|---|---|
| **G0 – V7 planas** | **Patvirtinta (kryptis), 2026-12-10 17:59** | – |
| **G1 – perspektyvinis snapshot'as** | E2 užšaldyti modeliai (SHA); snapshot'o kodas testuotas; PIT patikros praėjo; snapshot'as sukurtas iki 2027-03-31 ir įrašytas į git | E2 nepadarytas laiku → 2026 kohorta prarandama; pradėti nuo 2027-12-31 |
| **G2 – D1 duomenys** | Pasirinktas tiekėjas atitinka `v6/d1_gate.py` (aprėptis ≥ 0,90 / 0,80, 45 d. galas) su V6.5 300 įmonių imtimi; licencija leidžia vidinį tyrimą | Neatitinka → grąžos analizė tik „išlikusiųjų“ imtyje kaip **viršutinė riba**, be investavimo išvadų |
| **G3 – grąžos ryšys (kūrimas)** | Visi: (a) balo Fama–MacBeth koeficientas su B1–B3 kontrolėmis > 0, PI apatinė riba > 0, Holm; (b) papildomas IC prieš B1 ir B4 > 0 su PI; (c) kvintilių skirtumas > 0 ≥ 70 % kohortų ir ne tik 2020–2021; (d) išvada nekinta visuose D1 scenarijuose; (e) išlieka likvidžioje imtyje po kaštų | Bet kuris neįvykdytas → **„investicinės vertės neįrodyta“**: modelis lieka tik verslo atrankos įrankiu; grąžos šaka uždaroma (ne derinama) |
| **G4 – perspektyvinis įvertinimas** | Iš anksto registruoti kriterijai įvykdyti ≥ 3 perspektyvinėse kohortose | Nepakankama imtis → INSUFFICIENT; neigiamas → NOT PROVEN |

**Stabdymo taisyklė.** Jei G3 nepavyksta, V7 nekuria naujų grąžos modelių tam pačiam signalui (jokio derinimo pagal rezultatus). Galimas tik naujas, iš anksto registruotas klausimas.

## 7. Etapai ir prioritetai

| Prioritetas | Etapas | Kas | Priklausomybės | Terminas | Kaštai |
|---|---|---|---|---|---|
| **1** | **V7.1 Perspektyvinio snapshot'o protokolas** | Registracija, snapshot'o kodas, PIT patikros, 2026-12-31 balų užfiksavimas | H1 E2 (užšaldyti modeliai) – savininko leidimas; `v62-panel` galioja iki ~2027-01-05 | Kodas – 2026-12; snapshot'as – iki 2027-03-31 | Nemokama (SEC) |
| **2** | **V7.2 D1 sprendimas** | Savininkas renkasi tiekėją ir leidžia kontaktą; aprėpties patikra su 300 imtimi | Savininko leidimas; licencija | Kuo greičiau – blokuoja P1–P3 | ~USD 630 / m. (Norgate) ar kiti – patikrinti |
| **3** | **V7.3 Lūkesčių aproksimacijų sluoksnis (L1)** | EV/Sales, atvirkštinės DCF implikuotas augimas (prielaidų jautrumas), momentum; Kenneth French veiksniai | Kainos (G2) | Po G2 | Nemokama, išskyrus kainas |
| **4** | **V7.4 Grąžos ryšio tyrimas (kūrimas, 2012–2021)** | 5.1 metodika, etalonai, D1 scenarijai → G3 | G2, V7.3; registracija prieš paleidimą | Po V7.3 | – |
| **5** | **V7.5 Perspektyvinis vertinimas** | Kasmetiniai snapshot'ai; pirmas įvertinimas 2028 m. | V7.1 | 2028+ | – |
| Atidėta | Analitikų konsensusas, ketvirtinės kohortos, naujas V7 modelis | Tik jei G3 teigiamas | Licencijos, H1 E4 | – | Mokama |

**Kodėl V7.1 pirmas:** laikas – vienintelis resursas, kurio negalima nupirkti. Jei 2026-12-31 snapshot'as nebus užfiksuotas iki 2027 m. pavasario, pirmas perspektyvinis rezultatas nusikels metais.

## 8. Rizikos

| Rizika | Valdymas |
|---|---|
| Augimo signalas jau įkainotas → G3 nepavyks | Tai legitimus rezultatas; stabdymo taisyklė, ne derinimas |
| D1 tiekėjo aprėptis ar licencija netinka | G2; išlikusiųjų analizė tik kaip riba |
| Yahoo licencija (PERSONAL_USE) perspektyvinei grąžai | Perspektyvinei grąžai reikalingas licencijuotas kainų šaltinis (G2) |
| Mažos įmonės, nelikvidumas, kaštai | Likvidumo filtras ir kaštų scenarijai iš anksto |
| Maža galia (≈ 10 kohortų; perspektyvoje – 1 per metus) | HAC, kohortų bootstrap; ACCEPTED tik ≥ 3 perspektyvinėms kohortoms |
| H1 kontaminacija | V7 nenaudoja 2023–2024 rezultatų iki E4 (apsauga) |
| Projektavimo šališkumas (autoriaus žinios) | Perspektyvinis testas – vienintelis tikrai aklas |

## 9. Ką reikia patvirtinti

1. ~~G0~~ – kryptis patvirtinta 2026-12-10 17:59 (aproksimacijų patikslinimas atliktas).
2. ~~H1 E2~~ – patvirtinta 2026-12-10 17:59 (vykdoma atskirai nuo V7).
3. **V7.1** – perspektyvinio snapshot'o registracijos ir kodo parengimas.
4. **V7.2** – D1 tiekėjo pasirinkimas ir leidimas kontaktuoti / pirkti.
5. **Kainų licencijos sprendimas** perspektyvinei grąžai.

**Jokio įgyvendinimo be atskiro leidimo.**
