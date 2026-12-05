# InvestAI V5 – 4.4 etapas: 10-K skaidytuvo rankinė nesėkmių peržiūra

Duomenys:
- rankinės peržiūros įrašai – `out_v5/stage44/manual_review_10k.json`;
- dokumentų skeletai: prieš pataisymus `out_v5/stage44/tenk_manual/*.json.gz`, po – `tenk_manual_after/`;
- pakartotinė patikra – `out_v5/stage44/parser_audit_after.json` (paleidimas 47578566105, ta pati 80 dokumentų imtis ir sėkla kaip 4.3).

## 1. Metodas

Rankiniu būdu peržiūrėti **26 dokumentai**:
- visi 11 su ne-ok dalimi 4.3 pabaigoje;
- 5 pataisyti 4.3 metu (ALIS, HOUR, GNLN, IVF, VNOM);
- 10 kontrolinių su „ok“ iš dažniausių pateikimo agentų (Donnelley, Workiva, Toppan Merrill, Broadridge).

Kiekvienam dokumentui įrašytas skeletas: visos trumpos pastraipos (antraštės, turinys, puslapiai) pilnai, ilgų – pradžia ir ilgis, parinktos skaidymo ribos su visais kandidatais ir parašų / auditoriaus / priedų žymių vietos. Peržiūrėtos antraštės, ribos ir ar skyriaus viduje yra kito punkto antraščių.

## 2. Rezultatai pagal dokumentą

| Tickeris | Accession | Pateikta | Agentas | Tikėtini skyriai | Rezultatas 4.3 | Nesėkmės tipas | Priežastis | Tikrai nėra ar skaidymo klaida | Po 4.4 |
|---|---|---|---|---|---|---|---|---|---|
| CDNL | 0001193125-26-120014 | 2026-03-23 | Donnelley | 1, 1A, 7 | missing / short / short | išretintos antraštės | „It em 1. Business.“, „Ite m 1A.“ – raidės atskiruose HTML span'uose | skaidymo klaida | ok |
| NB | 0001193125-26-402806 | 2026-09-25 | Donnelley | 1, 1A, 7 | short ×3 (tik turinys) | išretintos ir įlietos antraštės | „PA RT I ITEM 1. B USINESS Introdu ction“, „ITEM 1A. R ISK FACTORS Our business…“ | skaidymo klaida | ok |
| RCKT | 0001193125-26-076551 | 2026-02-26 | Donnelley | 1, 1A, 7 | missing / short / short | įlietos; dvi antraštės vienoje pastraipoje | „Item 6. Re served Item 7. Management’s …“ | skaidymo klaida | ok |
| OSW | 0001193125-26-062456 | 2026-02-23 | Donnelley | 1A | 1A short; **1 „ok“, bet apėmė 1A** | ribos klaida | „I TEM 1A. RISK FACTORS“ neatpažinta | skaidymo klaida (klaidingas „ok“) | ok |
| TIPT | 0001393726-26-000009 | 2026-03-09 | savarankiškai | 1A | 1A short; **1 „ok“, bet apėmė 1A** | ribos klaida | „Ite m 1A. Risk Factors“ | skaidymo klaida (klaidingas „ok“) | ok |
| HCSG | 0000731012-26-000009 | 2026-02-13 | savarankiškai | 1 | missing | romėniškas skaitmuo | kūne „Item I. Business.“ | skaidymo klaida | ok |
| BCTX | 0001493152-26-049041 | 2026-10-28 | M2 Compliance | 8 | cross_reference | auditoriaus antraštė dviem pastraipomis | „REPORT“ + „OF INDEPENDENT REGISTERED …“; F puslapiai neprijungti | skaidymo klaida | ok |
| CXW | 0001193125-26-060669 | 2026-02-20 | Donnelley | 7 | suspect_assignment | euristika | MD&A ribos teisingos (iki 7A); išretintas tekstas („OVERV IEW“) – raktažodžiai nerandami | **euristikos klaida** (skaidymas teisingas) | suspect_assignment (žinoma, neperrašyta) |
| GLRE | 0001385613-26-000010 | 2026-03-09 | savarankiškai | 7 | contaminated | euristika | MD&A tekste nuoroda „(see “Report of Independent Registered Public Accounting Firm” in the Exhibits)“ – ne įterpta išvada | **euristikos klaida** (skaidymas teisingas) | ok (taisyklė tikslinta, žr. 3 p.) |
| CHCI | 0001628280-26-018409 | 2026-03-17 | Workiva | 1A | missing | skyriaus nėra | 1A nėra nei turinyje, nei tekste (mažesnė įmonė) | **tikrai nėra** | not_present |
| GJH | 0001999371-26-007173 | 2026-03-30 | kitas | 1, 1A, 7, 8 | short ×4 | „Not Applicable“ | trust sertifikatų 10-K | **tikrai nėra** | not_applicable |
| ALIS, HOUR, GNLN, IVF | 0001493152-… | 2026 | M2 Compliance | 1, 1A, 7 | (4.3 pataisyta) | „Item“ / „1.“ / „Business“ skirtingose ląstelėse | 4.3 pataisa patikrinta – ribos teisingos | – | ok |
| VNOM | 0002074176-26-000010 | 2026-02-25 | savarankiškai | 1 | (4.3 pataisyta) | „ITEMS 1 and 2“ | patikrinta – teisinga | – | ok |
| 10 kontrolinių (CWCO, DWSN, FND, HCC, JCAP, MGEE, PLUS, PSNL, SNX, TLF) | – | 2026 | įvairūs | 1, 1A, 7, 8 | ok | – | ribos teisingos, kitų punktų antraščių viduje nėra; parašai ir auditoriaus išvada už 1, 1A, 7 ribų | – | ok |

Papildomai pakartotinė patikra rado:
- **MMED:** neapdorota išimtis dėl „Item 8C“ – pataisyta.
- **OSW ir WKC:** F puslapiai tęsėsi per „Item 16“ – pataisyta.

## 3. Pataisymai (tik su dokumentų pavyzdžiais)

| # | Pataisymas | Pavyzdžiai |
|---|---|---|
| 1 | `normalize_headings`: antraštės atpažįstamos lyginant be tarpų ir tik jei po numerio eina **to punkto standartinis pavadinimas**. Įlieta antraštė atskiriama nuo teksto; sakinio tęsinys („Item 1A. Risk Factors, of this report…“) nelaikomas antrašte | CDNL, NB, RCKT, OSW, TIPT, CXW |
| 2 | „Item I.“ (romėniškas) = 1, tik su pavadinimu „Business“ | HCSG |
| 3 | Auditoriaus antraštė per dvi pastraipas | BCTX |
| 4 | `ITEM_RE`: pridėtas 16 punktas; nežinomi kodai („8C“) ignoruojami | MMED, OSW |
| 5 | F puslapių atsarginis kelias baigiasi ties vėlesnio punkto antrašte | OSW, WKC |
| 6 | **INSUFFICIENT_DATA:** jei skyriaus viduje lieka kito punkto antraštė (ribos neaiškios), skyrius pažymimas `uncertain` ir tekstas tyrimų varikliui neperduodamas | saugiklis; testas su išjungta normalizacija |
| 7 | Patikroje skiriami tikrai nesantys skyriai: `not_applicable` („Not Applicable“ / „None“), `not_present` (punkto nėra nei turinyje, nei tekste, nors kitų ≥ 8 punktų antraštės rastos) | GJH, CHCI |
| 8 | Patikros užteršimo žymė „Report of Independent Registered Public Accounting Firm“ – tik pastraipos pradžioje | GLRE (rankiniu būdu patvirtinta, kad tai nuoroda, ne įterpta išvada) |
| 9 | `boundary_leak` patikra atpažįsta ir išretintas antraštes | būtent ji parodė OSW / WKC F puslapių problemą |

Kokybės reikalavimai nesumažinti:
- trumpų skyrių riba (2 000 simb.), raktažodžių reikalavimai ir užteršimo žymės (išskyrus 8 punkto pakeitimą, pagrįstą rankine patikra) nekeisti;
- „missing“ be kitų antraščių lieka skaidymo klaida, ne „nėra“.

Variklio versija: `v5-research-engine-1.14`. Užšaldytos tyrimų ataskaitos neperskaičiuotos.

## 4. Prieš ir po (ta pati 80 dokumentų imtis)

| Dalis | ok 4.3 pradžia | ok 4.3 pabaiga | ok 4.4 | Tikrai nėra 4.4 | Skaidymo / euristikos problema 4.4 |
|---|---|---|---|---|---|
| Item 1 | 70 | 75 | **79** | 1 (GJH) | 0 |
| Item 1A | 68 | 73 | **78** | 2 (CHCI, GJH) | 0 |
| Item 7 | 69 | 74 | **78** | 1 (GJH) | 1 (CXW – euristika, skaidymas teisingas) |
| Item 8 | 77 | 78 | **79** | 1 (GJH) | 0 |
| Visos 4 dalys ok | 64 | 69 | **77** | – | – |
| Visos 4 dalys ok arba tikrai nėra | 64 | 69 | **79** | – | 1 |

- 4.3 pabaigos „ok“ skaičiai buvo šiek tiek per optimistiški: OSW ir TIPT 1 punktas apėmė 1A, o CDNL 4.3 tarpiniame variante 16 punktas buvo pažymėtas „ok“ kaip 1 punktas.
- Imtis buvo naudota pataisymams kurti, todėl rezultatas joje yra optimistiškas – **tai ne nepriklausomas vertinimas**. Bendrų teiginių apie visus 10-K daryti negalima. Rekomenduojama nauja, kita sėkla imtis.

## 5. Regresiniai testai

Fiksturos – tikrų SEC 10-K skeletai (13 dokumentų, `tests/fixtures/tenk/*.json.gz`): trumpos pastraipos pilnai, ilgos – pirmi 80 simbolių ir ilgis. Testai `tests/test_v5_stage44.py`:
- išretintos ir įlietos antraštės (Donnelley; CDNL, NB, RCKT, OSW, TIPT) ir 1 → 1A ribos;
- romėniškas skaitmuo (HCSG), antraštė skirtingose ląstelėse (ALIS), „Items 1 and 2“ (VNOM), išretintas pavadinimas (CXW);
- auditoriaus antraštė per dvi pastraipas (BCTX);
- parašų ir auditoriaus išvados nėra 1, 1A, 7 skyriuose (12 dokumentų);
- tikrai nesantys skyriai (CHCI, GJH) ir „missing“, kai kitų antraščių nėra;
- sakinio nuoroda ≠ antraštė; neaiškios ribos → tekstas neperduodamas;
- įdėtos HTML lentelės (sintetinis HTML);
- nežinomi punktų kodai ir F puslapių pabaiga ties 16 punktu;
- užteršimo žymė neatpažįsta nuorodos kabutėse.

## 6. Kas lieka

- CXW 7: euristikos klaidinga žyma (išretintas tekstas) – skaidymas teisingas, patikros euristika nekeista.
- Įlietose antraštėse sakinio tęsinys lieka nesuskaidytas, jei pavadinimas nesutampa su standartiniu (pvz., labai neįprasti pavadinimai).
- Imties nepriklausomumas: reikia naujos sėklos imties.
