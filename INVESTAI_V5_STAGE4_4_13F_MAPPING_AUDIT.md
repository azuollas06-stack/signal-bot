# InvestAI V5 – 4.4 etapas: SEC 13F CUSIP susiejimo ir duomenų kokybės auditas

Duomenys:
- prieš pataisymus – `out_v5/stage44/results_run1_47570537667.json` (4.3 13F duomenys);
- po pataisymų – `out_v5/stage44/results.json` (13F perskaičiuoti paleidime 47577517385);
- rankinė peržiūra – `out_v5/stage44/manual_review_13f.json`;
- sąjunga – `out_v5/stage44/f13_union*.json`.

> 13F institucinių turėtojų skaičius **lieka tik aprašomasis rodiklis**. Tai ne analitikų aprėptis, ne patvirtintas grąžos prognozuotojas, ne Hidden Gems reitingo požymis ir ne pirkimo ar pardavimo signalas.

## 1. Rasta ir pataisyta

| # | Problema | Įrodymas | Pataisymas |
|---|---|---|---|
| 1 | **Konvertuojamos obligacijos skaičiuotos kaip akcijos.** Obligacijos turi tą patį emitento CUSIP6, kai kurie valdytojai jas žymi „SH“, o pavadinimų filtras nepagauna „DBCV“, „SDCV“ ir pan. | 96 eilutės > 150 % – daugiausia žinomi konvertuojamųjų obligacijų emitentai 2013–2017 m. (CACI 403 %, Booking 318 %, WESCO 325 %, Lam, Huron, VeriSign, Omnicare, Iconix, PHH, GenCorp, Ciena) | Atmetamos pozicijos, kurių CUSIP 7–8 simboliai (emisijos kodas) – ne skaitmenys. Pašalinta **155 336** ne nuosavybės pozicijų |
| 2 | Santrumpos 13F pavadinimuose | Rankinė peržiūra: „DIGITAL RIV“, „PHYSICIANS RLTY TR“, „CBL & ASSOC PPTYS“, „ELEPHANT TALK COMM“ – teisingos įmonės liko nesusietos | Papildytas santrumpų žodynas (PPTYS, RLTY, TR, COMM, RIV, PETE, ASSOC, MGMT, RES, INDS, LABS ir kt.) |
| 3 | „Core“ (be teisinių priesagų) atitikmenys priskiria kitą juridinį asmenį | Rankinė peržiūra: 7 iš 30 „core“ – kitas asmuo (Mylan N.V. → Mylan Inc., Biofrontera AG → Biofrontera Inc., SPAC „Independence Holdings“ → Independence Holding Co., Crosstex Inc → LP, istorinis Upjohn → Viatris ir kt.) | „Core“ atitikmenys neimami, jei įmonė turi bent vieną tikslų (exact) atitikmenį |

Susiejimo versija: `f13-mapping-v3`. Regresiniai testai:
- `test_13f_drops_debt_issue_codes_under_issuer_cusip6`;
- `test_13f_cusips_by_company_prefers_exact_and_abbreviations`.

## 2. Prieš ir po

| Rodiklis | Prieš (4.3) | Po (4.4) |
|---|---|---|
| CUSIP6 būsenos: exact / core / ambiguous / minority / none | 6 318 / 619 / 172 / 5 266 / 28 461 | 6 221 / 585 / 146 / 4 531 / 24 081 |
| Susietų įmonių | 4 133 | 4 298 |
| Nesusietos įmonės-metų eilutės (2013–2021) | 4 313 | 3 433 |
| Nesusietų įmonių | 846 | 688 |
| Tikras nulis (susieta, niekas neturi) | 1 314 | 1 090 |
| > 150 % (įtartina) | 96 | 33 |
| Eilutės su reikšme (ok) | 19 282 | 20 225 |

Po pataisymo CUSIP6 sumažėjo, nes atmestos ne nuosavybės emisijos.

## 3. Nesusietų priežastys (3.1, po pataisymų)

| Priežastis | Įmonių | Eilučių |
|---|---|---|
| Įmonės pavadinimas CUSIP6 sudaro < 50 % įrašų („minority“) | 558 | 2 832 |
| Tas pats pavadinimas keliems CIK (pirmtakas / įpėdinis) | 84 | 409 |
| Dalinis pavadinimo neatitikimas (pirmas žodis sutampa) | 32 | 152 |
| Nė vieno 13F pavadinimo atitikmens (galimai nelaikoma 13F valdytojų) | 10 | 26 |
| Kita | 4 | 14 |
| Tuščias emitento pavadinimas 13F | 0 eilučių | – |

- Susieta tik per buvusį pavadinimą: 192 įmonės.
- **CUSIP pakartotinis naudojimas netestuojamas:** 13F pavadinimai agreguoti be datų. Pakartotinis naudojimas matomas tik kaip „ambiguous“ arba kaip klaidingas susiejimas su istoriniu pavadinimu (pvz., Moody's ← „Dun & Bradstreet“, žr. 4 sk.).

## 4. Rankinė peržiūra (≥ 100 atvejų; 4.3 susiejimo versija)

| Imtis | n | Rezultatas |
|---|---|---|
| Exact | 30 | 30 teisingi (1 pastaba: JPMorgan Chase Financial Co. LLC – ETN emitentas, patekęs į visatą) |
| Core | 30 | 22 teisingi, 7 neteisingi (kitas juridinis asmuo), 1 abejotinas (Marvell pirmtakas → įpėdinis) |
| Ambiguous | 20 | 20 teisingai nesusieti (tas pats pavadinimas pirmtakui ir įpėdiniui: Match Group, Waste Connections, Steris, Perrigo, Allergan, Liberty Media, Biglari ir kt.) |
| Minority | 15 | 9 teisingai nesusieti (fondai, užsienio emitentai, obligacijos, įmonės ne visatoje), 6 klaidingai nesusieti (santrumpos – pataisyta 2 punktu) |
| Nesusietos įmonės | 20 | Priežastys patvirtintos; dažniausios – santrumpos ir įpėdiniai |
| Įtartini > 150 % | 96 | Visi peržiūrėti; dominuoja konvertuojamosios obligacijos (pataisyta 1 punktu) |

Iš viso peržiūrėta 135 susiejimų ir 96 įtartini įrašai. Po pataisymų neteisingi „core“ atitikmenys įmonėms, turinčioms exact atitikmenį, nebenaudojami. Įmonėms, turinčioms tik „core“, rizika lieka (~23 % klaidų peržiūros imtyje).

## 5. Likę 33 įrašai > 150 % (3.2, po pataisymų)

Visi peržiūrėti. Reikšmės **nenukirptos**; būsena `suspicious_ownership_gt_150pct`, neapdorota reikšmė išsaugoma.

| Priežastis | Pavyzdžiai |
|---|---|
| Vardiklis – dukterinės įmonės nominalios akcijos (100 / 1 000 vnt.) po įsigijimo, o skaitiklis – buvusios biržinės įmonės akcijos | Allergan Finance LLC (buv. Actavis), KKR Financial Holdings LLC, Protective Life Corp |
| Akcijų skaičiaus šuolis (atvirkštinis skaidymas, akcijų emisija) – skaitiklis ir vardiklis iš skirtingų laikų | Berry Global 2014 (vardiklis 118), HighPoint Resources 2020, Callon 2019, LeMaitre 2019, Cogent / Unum 2020, Regulus 2018 |
| Kitas juridinis asmuo per istorinį pavadinimą | Moody's ← „Dun & Bradstreet Holdings“ („core“, kai įmonė neturi exact), Noble Corp (kelios Noble įmonės), Mr. Cooper / WMIH |
| Kelios vertybinių popierių klasės / ADS | Freescale, Howmet (Alcoa / Arconic), Spark Networks SE (ADS) |
| SPAC vienetai ir akcijos | ROI Acquisition Corp. II |
| Nepaaiškinta (dvigubas pateikimas, vardiklio vėlavimas) | Capital Southwest, Olin, Central Garden, Perma-Fix, Power Solutions, Antero, WidePoint, Abraxas, SWK, Isramco, Peabody, Adeptus, Affirm |

## 6. Keli CUSIP6 vienai įmonei (3.3)

**Tikslus skaičiavimas:** atskiras darbas `v5/f13_union.py` atsisiunčia metų pabaigų 13F rinkinius ir suskaičiuoja skirtingų valdytojų sąjungą tarp visų įmonės CUSIP6. Metų pabaigos 2013–2021 m.:

| Rodiklis | Prieš (4.3 susiejimas) | Po (4.4) |
|---|---|---|
| Eilučių su ≥ 2 turimais CUSIP6 | 2 385 | 2 106 |
| Sąjunga / didžiausia reikšmė – mediana | 1,007 | 1,007 |
| Sąjunga / didžiausia reikšmė – 75 / 90 / 99 procentilis | 1,019 / 1,040 / 1,809 | 1,018 / 1,039 / 1,442 |
| Sąjunga > didžiausia reikšmė + 10 % | 3,9 % | 2,5 % |
| Suma / sąjunga – mediana / 99 procentilis | 1,000 / 1,188 | 1,000 / 1,095 |

Visada galioja: didžiausia reikšmė ≤ sąjunga ≤ suma.

**Pasirinkimas:**
- Teisingas apibrėžimas – **skirtingų valdytojų sąjunga** (be dvigubo skaičiavimo).
- Esama didžiausios reikšmės taisyklė yra apatinė riba: 90 % eilučių ji ne daugiau kaip 4 % mažesnė už sąjungą.
- Suma netinka – kelias klases turintys valdytojai būtų skaičiuojami dukart.
- Kol sąjunga neįtraukta į pagrindinį tinklelį (reikia valdytojų lygio duomenų kiekvienai datai), naudojama didžiausia reikšmė su šia dokumentuota paklaida.

## 7. Nulis ≠ trūksta (3.4) – patikrinta

| Būsena | Reikšmė | Patikra |
|---|---|---|
| Iki 13F duomenų (iki 2013-09-30) | None (`before_13f_data`) | ✅ |
| Nesusieta | None (`unmapped`) – niekada ne 0 | ✅ apsauga `13F: nesusieta niekada nelaikoma 0` |
| Susieta, pateikimų yra, niekas neturi | 0 | ✅ tik kai susieta |
| Įtartina | reikšmė + žyma `suspicious_ownership_gt_150pct` | ✅ nenukirpta |

Pastaba: įmonė, kurios niekas iš 13F valdytojų neturi, 13F pavadinimuose nepasirodo ir dažnai lieka nesusieta. Tada ji turi būseną „trūksta“, nors tikroji reikšmė gali būti 0. Tai konservatyvu (nėra klaidingo nulio), bet sumažina aprėptį.

## 8. Ką saugu naudoti

- **Naudotina tik aprašomajai analizei:** po pataisymų turėtojų skaičius įmonėms su exact susiejimu.
- **Nenaudoti:**
  - įrašų su žyma > 150 %;
  - įmonių, susietų tik per „core“ (~23 % klaidų imtyje), be papildomos patikros;
  - jokiems reitingams ar signalams.
- CUSIP duomenų teisės – REQUIRES_REVIEW (žr. licencijų auditą).
- Lieka neišspręsta:
  - pavadinimo susiejimas be laiko (pirmtakai / įpėdiniai, CUSIP pakartotinis naudojimas);
  - vardiklio datos atitikimas;
  - sąjungos įtraukimas į tinklelį.
