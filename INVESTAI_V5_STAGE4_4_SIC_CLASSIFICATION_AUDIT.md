# InvestAI V5 – 4.4 etapas: istorinio SIC ir finansų institucijų klasifikacijos auditas

Duomenys: `out_v5/stage44/sic_hist.json` (paleidimas 47577517385), `out_v5/stage44/results_run1_47570537667.json` (skyrius `sic_audit`). Šaltiniai – tik SEC.

## 1. Istorinis SIC (4.1)

**Metodas.**
- Kiekvienos visatos įmonės (5 017) pirmojo ir paskutinio 2012–2022 m. 10-K pateikimo antraštėje (`.hdr.sgml`) nuskaitytas laukas `ASSIGNED-SIC` – tai SIC pateikimo metu.
- Jei pirmasis ir paskutinis SIC skiriasi, nuskaitytos ir visos tarpinės 10-K antraštės.
- Iš viso 12 874 SEC užklausos (≤ 8 per sekundę), 70 pakartojimų, klaidų nėra.

| Rodiklis | Reikšmė |
|---|---|
| Įmonių | 5 017 |
| SIC nesikeitė 2012–2022 m. | 4 556 (90,8 %) |
| SIC keitėsi 2012–2022 m. | 457 (9,1 %) |
| Be antraštės SIC | 4 įmonės (18 antraščių be SIC lauko) |
| Pirmasis istorinis SIC ≠ dabartinis (įskaitant pokyčius po 2022 m.) | 549 (10,9 %) |
| Įmonių-metų, kuriuose istorinis SIC ≠ dabartinis (apytikslis įvertis) | 2 391 iš 35 366 (6,8 %) |

Skirtumų dalis mažėja artėjant prie dabarties: 2012 m. – 335, 2021 m. – 121 įmonės-metai.

**Jautrumas finansų institucijų išskyrimui.** Apytiksliai įmonės-metai (10-K finansiniai metai):

| Pokytis | Įmonių-metų |
|---|---|
| Istoriškai bankas / draudikas, pagal dabartinį SIC – ne (dabar klaidingai įtraukiama) | 28 |
| Istoriškai ne bankas / draudikas, pagal dabartinį SIC – taip (dabar klaidingai išskiriama) | 24 |
| Iš viso bankų / draudikų įmonių-metų: istoriškai / pagal dabartinį SIC | 2 553 / 2 549 |

Klasių perėjimų pavyzdžiai:
- CIK 40729: 6172 → 6022 2019 m. (finansų bendrovė tapo banko holdingu);
- CIK 38984: 6022 → 5063 2013 m.;
- CIK 315858 ir 921768: 6035 (taupymo įstaiga) → 6500 (NT);
- SPAC 6770 → draudikas / bankas po susijungimo (CIK 1668428, 1725872, 1828105);
- CIK 1784535: 6770 → 7372 (programinė įranga), o dabar 6321 (draudikas).

**Išvada:**
- Dabartinis SIC skiriasi nuo istorinio ~7 % įmonių-metų.
- Bankų ir draudikų išskyrimui įtaka maža: ~52 įmonės-metai iš ~2 550, ~2 %.
- Kitiems sektoriams (pvz., „Kasyba“, „Paslaugos“) įtaka didesnė.

**Kas pakeista:** nieko. Istorinis SIC dar neprijungtas prie visatos – tai būtų pakeitimas kodo, kurį naudoja užšaldyti 4.3 rezultatai. Klasifikacija pagal dabartinį SIC šioje ataskaitoje laikoma „istoriškai neužtikrinta“; duomenyse atskiro požymio dar nėra.

**Rekomendacija kitam etapui:** naudoti antraštės SIC, galiojusį datai t (PIT), ir pakartoti tinkamumo skaičiavimus.

Apribojimai:
- Įvertis įmonių-metų lygiu apytikslis: metai nustatyti pagal 10-K pateikimo datas, ne pagal tikslią visatos narystę.
- Antraštės SIC – SEC darbuotojų priskirtas kodas pateikimo metu; jis gali vėluoti po veiklos pokyčio.

## 2. SIC 6324 – sveikatos planai (managed care) (4.2)

| Rodiklis | Reikšmė |
|---|---|
| Eilučių / įmonių | 89 / 15 |
| Su kainomis | 59 eilutės |
| Įmonės | Aetna, Amerigroup, Alignment Healthcare, Centene, Coventry, Cigna (2 CIK), Elevance, Health Net, Humana, Molina, Trupanion, UnitedHealth, Universal American, WellCare |

Tinkamumas, jei 6324 būtų laikomi ne finansų įmonėmis (dabar visos 89 eilutės – INELIGIBLE):

| Strategija | ELIGIBLE | INELIGIBLE | INSUFFICIENT_EVIDENCE |
|---|---|---|---|
| HG 1–3 m. | 6 | 53 | 30 |
| HG 3–10 m. | 8 | 51 | 30 |
| QV 1–3 m. | 57 | 2 | 30 |
| QV 3–10 m. | 57 | 2 | 30 |

**Argumentai:**
- *Palikti tarp draudikų.* Šios įmonės prisiima draudimo riziką. Jas reguliuoja draudimo priežiūros institucijos (rizikos kapitalo reikalavimai). Medicininių išlaidų koeficientas (MLR), rezervai ir nuosavybės pertekliaus (statutory) reikalavimai yra būdingi draudikams.
- *Įtraukti.* Pajamos ir pelningumo rodikliai (pajamos, veiklos marža, FCF) jiems reikšmingesni nei bankams. Didžiausių sveikatos planų analitikai dažnai vertina kaip paslaugų bendroves.

**Sprendimas:** klasifikacija **nekeista** (6324 lieka „draudikas“, neįtraukiama). Įtaka daugiausia QV strategijoms (57 eilutės). Sprendimas paliekamas savininkui.

Trupanion (gyvūnų sveikatos draudimas) taip pat priskirtas 6324 – tai tikras draudikas.

## 3. Bankų pajamų aprėptis 2012–2017 m. (4.3)

Bankai (SIC banko intervalai) listingo visatoje – 716 CIK. Bankų, turinčių bent vieną 10-K faktą su atitinkama XBRL žyma, skaičius pagal finansinius metus (companyfacts):

| FM | Assets | Revenues | ASC 606 (RevenueFromContract…) | InterestAndDividendIncomeOperating | NoninterestIncome | Bankų V5 visatoje |
|---|---|---|---|---|---|---|
| 2012 | 466 | 28 | – | 439 | 452 | 17 |
| 2013 | 453 | 31 | – | 427 | 445 | 23 |
| 2014 | 445 | 31 | – | 422 | 437 | 29 |
| 2015 | 429 | 33 | – | 407 | 425 | 30 |
| 2016 | 412 | 31 | – | 394 | 408 | 32 |
| 2017 | 396 | 34 | – | 379 | 393 | 29 |
| 2018 | 402 | 41 | 46 | 385 | 400 | 83 |
| 2019 | 389 | 44 | 63 | 371 | 387 | 124 |
| 2020 | 379 | 41 | 69 | 361 | 376 | 125 |
| 2021 | 367 | 38 | 67 | 350 | 364 | 118 |

**Priežastis** – žymų pasirinkimas ir XBRL taksonomijos pokytis, ne trūkstama atskaitomybė:
- V3 pajamų žymų sąraše yra tik bendrosios pajamų žymos (`Revenues`, `RevenueFromContractWithCustomer…`, `SalesRevenueNet` ir kt.).
- Bankai pajamas ataskaitose rodo kaip palūkanų pajamas ir nepalūkanines pajamas: `InterestAndDividendIncomeOperating` ir `NoninterestIncome` turi ~95 % bankų kasmet.
- Nuo 2018 m. (ASC 606) dalis bankų pradėjo žymėti `RevenueFromContractWithCustomer…` (nepalūkanines pajamas). Todėl bankai „atsiranda“ visatoje, o jų „pajamos“ dažnai yra tik dalis tikrųjų.

**Pasekmės:**
- Bankų eilučių 2012–2017 m. mažai.
- Nuo 2018 m. bankų „pajamos“ gali būti neišsamios (tik mokesčių pajamos).
- Bankai iš strategijų išskirti (D5), todėl tiesioginės įtakos strategijoms nėra. Tačiau bankų pajamų rodikliai V5 duomenyse yra **nepatikimi**.
- Trūkstamos bankų pajamos neužpildytos jokiais įverčiais (taisyklė „trūksta ≠ 0“).

## 4. Finansų institucijos (4.4)

- Bankai ir draudikai lieka neįtraukti į keturias strategijas.
- Atskiros finansų institucijų strategijos šiame etape nėra.
- Būsimam keliui reikės reguliavimo duomenų (FFIEC Call Reports, NAIC) ir bankams skirtų XBRL žymų (aukščiau) – su licencijų peržiūra.

## 5. Ką saugu naudoti

| Klausimas | Būsena |
|---|---|
| Dabartinis SIC bankų / draudikų išskyrimui | Naudotina su žyma „istoriškai neužtikrinta“ (~2 % įmonių-metų paklaida šioje klasėje) |
| Dabartinis SIC sektorių analizei istoriniais metais | Atsargiai: ~7 % įmonių-metų SIC kitas |
| Bankų pajamų rodikliai | Nenaudoti (žymos neišsamios) |
| 6324 klasifikacija | Nepakeista; sprendimas – savininko |
