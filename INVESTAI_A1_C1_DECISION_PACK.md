# INVESTAI – A1 / C1 sprendimų paketas (H1 E3 pakartojimui)

- **Data:** 2026-12-10.
- **Šaka:** `investai-overnight-audit`.
- **Apimtis:** E3 NEVYKDYTAS. Nieko neatverta:
  - H1 etiketės, prognozės ir H1 failai nesukurti ir neskaityti;
  - modeliai nemokyti;
  - E1 / E2 artefaktai nekeisti.
- **Visi skaičiavimai** – kūrimo 2012–2021 duomenys arba užšaldyti modeliai.
- **Įrodymai:** `out_audit/`. Kiekvienas JSON turi `sealed_opened: []`.

## 0. Santrauka

| Klausimas | Atsakymas |
|---|---|
| A1: ar 2021 neatitikimai – kodo klaida? | **Ne.** Visi paaiškinami šaltinių versijomis: Yahoo nebegrąžina 1 įmonės kainų; SEC bulk `submissions` abiejose versijose turi klaidų, kurios nesutampa su kanoniniu EDGAR full-index ir per-CIK API |
| A1: ar griežtas atkuriamumas įmanomas? | **Ne.** Reikėtų atkurti V6.2 duomenų klaidas; 2026-12-06 bulk failai nearchyvuoti |
| A1 rekomendacija | **2 variantas** – kontroliuojamas duomenų versijos nuokrypis su dviem atskirais, vienas kitam neprieštaraujančiais kriterijais (2.2 sk.) |
| C1: ar `n_quarters_hist` pataisą galima naudoti su užšaldytu E2? | **NE (NO-GO).** XGBoost visuose 79 skaidymuose 0 ir NaN siunčia skirtingomis šakomis; mokyme NaN beveik nebuvo; prognozių pokytis iki 0,22 |
| Naujas radinys | **`eq_issue_assets`** (modelio požymis) turi tą patį nutekėjimą **12,7 %** kūrimo eilučių. V6.2 ir E3 PIT patikros jo nepastebėjo (metodinė spraga) |

## 1. A1 – patvirtinti faktai

### 1.1 Trūkstama eilutė (CIK 1847590)

**Įrodymas:** `out_audit/a1_sec_diag.json` → `missing_cik`.

- Įmonė – Bowman Consulting Group (BWMN), Nasdaq listingas nuo 2021-04-28, tebeveikia (SEC submissions).
- V6.2 eilutė: `priced = 1`, `mcap` ≈ 240 mln. USD, `public_float` = NaN.
- **2026-12-10 Yahoo BWMN kainų negrąžina** (`yahoo_now.rows = null`). Be kainų eilutė eina į „be kainų“ kelią (`v5/run_stage2.py` `unpriced_rows`). Ten reikia viešosios akcijų dalies, pateiktos ≤ t. Pirmasis `EntityPublicFloat` faktas pateiktas 2022-03-23 > t → eilutė atmetama.
- **Priežastis:** Yahoo duomenų prieinamumas, ne kodas ir ne SEC.

### 1.2 `pfq` pokyčiai (CIK 1498710: 2 → 3; CIK 1498828: 3 → 2)

- **Hipotezė, stipriai paremta:** simetriškas sukeitimas. `pfq` = `qcut(rank(method="first"))` (`v6/run_v62.py`, papildomų stulpelių blokas). Pašalinus eilutę, keičiasi lygių reikšmių eiliškumas ties kvintilio riba.
- **Būtina patikrinti E3 pakartojime:** ar šių dviejų įmonių `public_float` lygūs.

### 1.3 8-K požymiai

**Įrodymas:** `out_audit/a1_sec_diag.json` → `k8_comparison`. Kanoninis šaltinis – EDGAR quarterly full-index, 2021 m. ketvirčiai pilni.

| CIK | Įmonė | V6.2 (2026-12-06) | E3 (2026-12-10) | EDGAR full-index | Per-CIK API dabar |
|---|---|---|---|---|---|
| 1711269 | Evergy | 3 | 13 | **13** | 13 |
| 1692115 | Southwest Gas Holdings | 11 | 19 | **19** | 19 |
| 1751788 | Dow Inc. | 6 | 11 | **11** | 11 |
| 1733998 | NW Natural Holding | 5 | 13 | **13** | 13 |
| 1273813 | Assured Guaranty Ltd | 12 | 14 | **14** | 14 |
| 1289244 | Assured Guaranty US Holdings | 2 (any_3y = 1) | **any_3y = 0** (tikėtina, total = 0) | 2 | 2 |
| 1260221 | TransDigm | `days_since_listing_deficiency` 4 330 | 2 188 | – (punktų indekse nėra) | = E3 |

`k8_total_365d` vertės lentelėje.

**Išvados:**
- **V6.2 bulk** 5 įmonėms (daugiausia holdingai, teikiantys bendrus 8-K) turėjo per mažai 8-K.
- **E3 bulk** vienai įmonei (1289244) 8-K neturėjo visai.
- **Abi bulk versijos turi klaidų.** EDGAR full-index ir per-CIK API sutampa tarpusavyje.
- E3 vertė `any_3y = 0`, kai kanoniškai yra 2 pranešimai, logiškai įmanoma tik su visais 0. Tai šeštoji `k8_total_365d` neatitikimo eilutė (suvestinėje rodomi tik 5 pavyzdžiai) – **hipotezė**.

### 1.4 Kiek dažnos 8-K šaltinio klaidos mokymo duomenyse

**Įrodymas:** `out_audit/k8_fullindex_dev_v2.json`.
- V6.2 `k8_total_365d` lygintas su EDGAR full-index visoms kūrimo eilutėms.
- **2012 m. negalima vertinti:** SEC 2012 Q2–Q4 `form.idx` failai grąžina ~460 baitų be įrašų (`index_quality`; trys bandymai).
- **2013–2021:** nesutampa 128 iš 23 696 eilučių (**0,54 %**). Lentelėje didesnė vertė – 96 eilutės, mažesnė – 32.
- **Išvada:** mokymo 8-K duomenų triukšmas – mažas, bet nenulinis. Jis nėra vien 2026-12-06 versijos ypatybė.

Pirmoji šio audito versija (`k8_fullindex_dev.json`) neturėjo ketvirčių pilnumo patikros ir klaidingai rodė 2012 m. anomaliją. Pataisyta; ji nebenaudojama.

### 1.5 Skaičiai be dviprasmybių (2021 kohorta)

| Matas | Reikšmė | Dalis |
|---|---|---|
| V6.2 eilučių | 2 987 | – |
| E3 eilučių | 2 986 | – |
| Eilučių aibės skirtumas (trūksta + perteklius) | **1** (1 + 0) | **0,033 %** nuo 2 987 |
| Sutampančios eilutės | 2 986 | – |
| Sutampančios eilutės, kuriose skiriasi bent vienas kritinis požymis | **8–10**: 8-K – 6–8, `pfq` – 2 | **0,27–0,33 %** nuo 2 986 |
| Bitų tikslumu identiškos eilutės | 2 976–2 978 | **99,67–99,73 %** |

Ankstesnėje ataskaitoje „~0,3 %“ (eilutės su požymių skirtumais) buvo parašyta šalia „eilučių aibės skirtumas ≤ 0,1 %“. Tai du **skirtingi** matai: eilučių aibės skirtumas 0,033 % ≤ 0,1 %, o 0,33 % yra požymių skirtumai. Formuluotė buvo neaiški – čia ji atskirta.

## 2. A1 – trys alternatyvos

| | 1. Griežtas atkuriamumas | 2. Kontroliuojamas duomenų versijos nuokrypis | 3. Istorinio SEC snapshot'o atkūrimas |
|---|---|---|---|
| Esmė | 2021 eilutės ir visi kritiniai požymiai \|Δ\| ≤ 1e-9; eilučių aibė identiška | Du atskiri kriterijai (2.2 sk.) + kiekvieno skirtumo priežasties įrodymas | Gauti tiksliai 2026-12-06 bulk failus ir Yahoo kainas |
| Įgyvendinamumas | **Neįgyvendinamas**: Yahoo ir SEC bulk keičiasi; nėra archyvo | Įgyvendinamas dabartiniais įrankiais | **Neįgyvendinamas:** V6.2 workflow neišsaugojo `companyfacts.zip` / `submissions.zip` (run 47643988739 artefaktai – tik lentelė, FS&Notes, Form 4, FRED); SEC istorinių bulk versijų neteikia; Yahoo istorijos neišsaugo |
| Metodinė vertė | Reikalautų atkurti **žinomas V6.2 klaidas** (1.3 sk.) | Atskiria kodo klaidas nuo šaltinio triukšmo | Net atkūrus – būtų atkurtos tos pačios klaidos |
| Rizika | E3 lieka blokuotas | Priima ~0,3–0,5 % šaltinio triukšmą (toks pat jau yra mokyme, 1.4 sk.) | – |

### 2.1 Rekomendacija: 2 variantas

### 2.2 Siūlomi kriterijai (registruoti PRIEŠ E3 pakartojimą; abu privalomi; vienas kito nepakeičia)

**A1-R (eilučių aibė):**
- 2021 eilučių aibės skirtumas ≤ 3 eilutės (≤ 0,1 % nuo 2 987);
- **kiekvienam** skirtumui automatiškai įrodoma šaltinio priežastis:
  - Yahoo negrąžina kainų, o SEC listingas aktyvus; **arba**
  - SEC listingo / faktų pokytis;
- nepaaiškintas skirtumas → kriterijus nepraeina.

**A1-V (požymių vertės sutampančiose eilutėse):**
- eilučių su bet kokiu kritinio požymio skirtumu ≤ 0,5 % (≤ 14 iš ~2 986); **ir**
- kiekvienas skirtumas priskirtas vienai klasei:
  - **(a)** 8-K skaičius, kurio E3 vertė sutampa su EDGAR full-index arba per-CIK API;
  - **(b)** 8-K skaičius, kurio E3 vertė nesutampa (E3 šaltinio klaida) – leidžiama ≤ 0,1 % (≤ 3 eilutės);
  - **(c)** `pfq` / `szq` pokytis, sukeltas A1-R eilutės (patikrinamas perskaičiavus be tos eilutės);
- kitų klasių skirtumų (fundamentinių požymių) **neleidžiama – 0**.

**Kodėl tai neprieštarauja:**
- A1-R matuoja aibę, A1-V – vertes. 99,5 % vertėms neįrodo aibės, todėl A1-R būtinas atskirai.
- Dabartiniai skaičiai (1.5 sk.):
  - A1-R: 1 eilutė, paaiškinta;
  - A1-V: 8–10 eilučių (≤ 14); klasė (b) – 1 eilutė (≤ 3); fundamentinių skirtumų – 0.
- Abu kriterijai praeitų, **bet tai matyta prieš juos registruojant.** Todėl šis papildymas turi būti pažymėtas kaip **sudarytas žinant E3 2021 rezultatus** (ne H1). H1 duomenų tai neliečia.

**Rizikos:**
- **Mokymo ir H1 neatitikimas:** mokymo 8-K požymiai turi ~0,5 % šaltinio triukšmo, o H1 – kitokį (kitos versijos).
- **Yahoo lemia, kurios eilutės patenka į H1.** E3 pakartojime būtina tikrinti, kiek SEC listingą turinčių įmonių prarasta dėl Yahoo (3.3 sk., E-6).

## 3. C1 – `n_quarters_hist`

### 3.1 Logika ir 0 / NaN skirtumas (patvirtinta)

**Kodas:** `v6/features_v6.py` 96 eil., užšaldytas.
- Sąlyga `if Q.get("rev")` tikrina **visą** seriją, įskaitant faktus, pateiktus po t.
- Įmonė be ketvirtinių pajamų faktų iki t, bet su vėlesniais, gauna `0`. Griežtas PIT – `NaN`.

**Prototipas:** `v6/audit_c1.py` `n_quarters_hist_pit()` – ta pati užšaldyta formulė su `truncate_facts(s, t)`; nauja formulė nekuriama.

**Testai:** `tests/test_audit_c1.py` – 7 atvejai:

| Atvejis | Rezultatas |
|---|---|
| Visi pateikti iki t | 2 / 2 |
| Visi po t | **0 / NaN** |
| Duomenų nėra | NaN / NaN |
| Daliniai | 1 / 1 |
| Pateikta = t | 1 / 1 |
| Pateikta t + 1 d. | **0 / NaN** |
| Laikotarpis po t | 1 / 1 |

### 3.2 Poveikis mokymo duomenims (patvirtinta)

**Įrodymas:** `out_audit/a1_sec_diag.json` → `n_quarters_hist_dev`; `out_audit/pit_v4_dev.json`.
- Visose 26 073 kūrimo eilutėse: **53 nuliai (0,20 %)**, visi 53 su griežtu PIT tampa NaN; tinkamose eilutėse – 29.
- NaN kūrime – 28 eilutės (tinkamose – **4**).
- H1 E3 imtyje – 2 / 1 000 (0,2 %) – tas pats reiškinys.
- **Priklausomi požymiai** (`rev_cagr3`, `rev_cagr5`, `rev_consistency` ir kt.) **nepaveikti**: visų kūrimo eilučių patikra (V4 `extra()`, V6 `fund_features()`, V3 `features_fin()`) rado skirtumus tik `n_quarters_hist` (ir `acq_int` – ne modelio požymis; žinomas nuo V5).
- `n_quarters_hist` naudojamas ir C4 pogrupiams (`HIST_BINS`, `v6/experiments_v65b.py` 89, 565): nuliai patenka į „< 3 m.“.

### 3.3 Ar E2 modeliai vienodai apdoroja 0 ir NaN (patvirtinta)

**Įrodymas:** `out_audit/c1_model_equivalence.json`. Užšaldyti modeliai tik skaityti.

| Modelis | Skaidymai su požymiu | 0 ≡ NaN | Pastaba |
|---|---|---|---|
| **XGBoost (pirminis)** | 79 | **0** | NaN visada į „≥ riba“ šaką (ilga istorija), 0 – į „< riba“. Empiriškai prognozės skirtumas iki **0,219** (20 000 sintetinių eilučių prie skaidymo ribų) |
| XGBoost ablacijos (9 su požymiu) | 91–117 | 0 | Tas pats |
| `xgb_ab1_istorija`, `xgb_ab1_new_v6` | – | – | Požymio nenaudoja |
| HGB | 15 | 13 | Neekvivalentu |
| LightGBM | 71 | 71 | `missing_type = None` → NaN traktuojamas kaip 0 |
| CatBoost | 0 ribų | Taip | Požymis nenaudojamas (svarba 0; empiriškai Δ = 0) |
| Parsimoninis logit | – | – | Nenaudoja |
| IPW logit | – | Ne | Tiesinio prediktoriaus Δ = 5,15 (trūkumo indikatorius + mediana 23) |

**Kodėl taip:** mokyme NaN beveik nebuvo (4 tinkamos eilutės). XGBoost trūkstamų reikšmių kryptis nebuvo išmokta – naudojama numatytoji.

### 3.4 Atsakymas

**Ar C1 pataisą galima taikyti užšaldytam E2 modeliui nekeičiant įvesties semantikos? – NE.**
- NaN modeliui yra kita, neapmokyta reikšmė. Pirminio modelio prognozės pasikeistų iki 0,22.
- **C1 kaip pagrindinis variantas – NO-GO.**
- Ankstesnėje E3 ataskaitoje C1 rekomendavau. Ši analizė parodė, kad ta rekomendacija buvo klaidinga – atšaukiu.

### 3.5 Naujas radinys: `eq_issue_assets` (modelio požymis)

**Kodas:** `v4/features_v4.py` 126–127:
```
eqi = FT.at_end(T.get("eq_issue"), re, t, 5)
if eqi is None and T.get("eq_issue") is not None: eqi = 0.0
```
- Jei serija egzistuoja **bet kada** (ir po t), trūkstama vertė virsta 0.
- Su `truncate_facts` (V6.2 ir E3 PIT metodas) serija lieka tuščiu sąrašu, todėl `is not None` tebėra tiesa. **Patikra šio nutekėjimo nemato.**

**Įrodymas:** `out_audit/pit_v4_dev_strict.json` – griežtas apkarpymas, kai tuščios serijos pašalinamos; visos 26 073 kūrimo eilutės.

| Požymis | Nutekėjimo nulių | Dalis | Modelio požymis |
|---|---|---|---|
| `eq_issue_assets` | **3 313** | **12,7 %** | **Taip** (grupė „praskiedimas“) |
| `eq_issue_mcap` | 3 316 | – | Ne |
| `acq_int` | 3 120 | – | Ne (žinomas nuo V5) |
| `n_quarters_hist` | 53 | 0,20 % | Taip |

**Kitų modelio požymių skirtumų nerasta.**

**Modeliai** (`out_audit/c1_model_equivalence_eq_issue_assets.json`):
- **XGBoost:** 18 skaidymų, ekvivalentūs 4. Empiriškai Δp iki 0,040. Pelno (gain) dalis – **0,13 %** (84 vieta iš 105).
- **`n_quarters_hist`:** 0,98 % (18 vieta).
- `xgb_ab1_praskiedimas` šio požymio nenaudoja; `xgb_ab1_istorija` – `n_quarters_hist` nenaudoja.

**Reikšmė:**
- Abu nutekėjimai yra **ir mokyme, ir H1**: H1 požymiai skaičiuojami su faktais iki 2026 m. Retrospektyvus H1 rezultatas gali būti šiek tiek optimistiškesnis nei perspektyvinis.
- Perspektyviniame V7.1 snapshot'e ateities faktų nebus. Šie nuliai virs NaN, o tai **pastumia modelio įvestis** (3.3 sk.).

### 3.6 Variantai (savininko sprendimas)

| Variantas | Esmė | Įvertinimas |
|---|---|---|
| C1 – griežtas PIT kaip pagrindinis | NaN vietoje 0 | **NO-GO** (3.4 sk.) |
| C2 – palikti užšaldytą semantiką | Kaip mokyme | Nuoseklu su modeliu, bet nutekėjimas priimamas be patikros |
| **C3 (rekomenduoju)** | Pagrindinis – užšaldyta semantika (C2). **Privaloma, iš anksto registruota jautrumo analizė** – griežtas PIT abiem požymiams (`n_quarters_hist`, `eq_issue_assets`) | ACCEPTED tik tada, jei sprendimo kriterijai įvykdyti **abiem** variantais. Konservatyvu: jautrumo variantas turi neapmokytą įvesties poslinkį, todėl gali nepraeiti ir be nutekėjimo – priimama kaip konservatyvumo kaina. C6 ablacijos `praskiedimas` ir `istorija` papildomai rodo pranašumą be kiekvieno iš šių požymių |
| C4 | Ištaisyti požymius, nauja požymių versija, pakartoti E2 (nauja E1 versija prieš E4) | Metodiškai švariausias, bet: nauja V6.2 lentelė (nauja duomenų versija), E2 iš naujo, laikas iki 2027-01-05 (`v62-panel`). Didelė apimtis |

**Rekomendacija – C3.** Jei svarbiausias tikslas – švari perspektyvinė validacija, verta svarstyti C4 kartu su V7.1 (naujas modelis tik ateičiai).

## 4. Papildomas PIT auditas (tikslinis)

| Radinys | Sunkumas | Įrodymas | Atkartojimas | Paveikti modeliai | Veiksmas |
|---|---|---|---|---|---|
| P-1 `eq_issue_assets` 0 / NaN nutekėjimas | **Didelis** (12,7 % eilučių; maža svarba) | `out_audit/pit_v4_dev_strict.json`; `v4/features_v4.py` 126–127 | `python -m v6.audit_pit_v4 --strict` | XGBoost ir visos ablacijos, išskyrus `praskiedimas`; IPW | C3 (3.6 sk.) |
| P-2 `n_quarters_hist` 0 / NaN | Vidutinis (0,2 %; 18 vieta svarboje) | `out_audit/pit_v4_dev.json`; `v6/features_v6.py` 96 | `python -m v6.audit_pit_v4` | XGBoost (išskyrus `istorija` / `new_v6`), HGB, IPW | C3 |
| P-3 PIT patikros metodo aklumas (`truncate_facts` palieka tuščias serijas) | Vidutinis (metodinis) | `v5/run_stage2.py` 75–77 + P-1 | Abu režimai | Visi | E3 pakartojime naudoti griežtą apkarpymą |
| P-4 PIT imtys per mažos retiems nutekėjimams (V6.2 – 400 eil.) | Mažas | 53 / 26 073 → tikėtina 0,8 atvejo 400 imtyje | – | – | Visos eilutės (P-1 patikra visoms 26 073 eilutėms truko ~5 min., run 48614467487) |
| P-5 SEC bulk versijų nestabilumas | Mažas (0,54 % eilučių) | `out_audit/k8_fullindex_dev_v2.json`, `a1_sec_diag.json` | – | 8-K grupė | A1-V kriterijai; archyvuoti bulk failus (V7.1) |
| P-6 Yahoo lemia eilučių įtraukimą | Mažas, bet sisteminis | `a1_sec_diag.json` (BWMN) | – | Visi (imtis) | E3 kontrolė E-6 |

**Patikrinta ir problemų nerasta:**
- `fillna(0)` ir forward / backward užpildymas požymių kelyje: V3 / V4 `matrix()` naudojami tik senuose modeliuose, V6 medžiai gauna NaN; `fsn_concentration` `fillna(0)` – tik pagalbiniams stulpeliams;
- skerspjūvio procentiliai – tik tos pačios t eilutės (V6.2 patikra);
- 8-K, FS&Notes, NT – `filing_date ≤ t` (E3 P4–P6, visos H1 eilutės);
- pataisymai (restatements): kiekvienam laikotarpiui imama anksčiausiai pateikta reikšmė (`v3/xbrl.py` 36), o `known()` / `at_end()` naudoja tik `filed ≤ t` (`v3/features.py` 39–61).
- Užšaldyto kodo dokumentacija teigia „Trūksta → None (niekada 0)“ (`v6/features_v6.py` 3–4). P-1 ir P-2 rodo, kad šis principas pažeistas dviejuose modelio požymiuose.

**Nežinoma:** kiek SEC `filed` data skiriasi nuo priėmimo (acceptance) laiko. Metų pabaigos kohortai riba – dienos tikslumu. Vėlyvo vakaro pateikimai gruodžio 31 d. galėtų būti priskirti kitai dienai – nepatikrinta.

## 5. E3 pakartojimo kontrolinis sąrašas (E3 NEVYKDYTI be leidimo)

**Prieš paleidimą:**
- **E-1.** Savininko sprendimai:
  - A1 (2 variantas ir 2.2 sk. kriterijai);
  - C (C3 arba kitas);
  - registracija atskiru dokumentu (E1 nekeičiamas), su laiko žyma.
- **E-2.** Kodo pakeitimai `v6/h1_e3.py` (nauja versija; ankstesnė lieka istorijoje):
  - A1-R / A1-V vertinimas: automatinis 8-K sutikrinimas su EDGAR full-index (2021 ketvirčiai) ir per-CIK API kiekvienam skirtumui;
  - `pfq` perskaičiavimas be A1-R eilučių.
- **E-3.** PIT:
  - visos H1 eilutės;
  - **griežtas apkarpymas**;
  - P8 – V4 `extra()`.
  - **Žinomi** užšaldyto kodo nutekėjimai (`n_quarters_hist`, `eq_issue_assets`) registruojami ir tvarkomi pagal C sprendimą. **Bet koks kitas** PIT skirtumas – kritinis. Taip kriterijai neprieštarauja vienas kitam.
- **E-4.** C3 jautrumo varianto H1 požymiai įrašomi kaip atskiras užantspauduotas failas. Jie skaičiuojami tuo pačiu paleidimu.

**Paleidimo metu:**
- **E-5.** Bulk šaltinių SHA ir failai išsaugomi artefaktuose (90 d.), lentelės SHA – manifeste.
- **E-6.** Yahoo kontrolė:
  - prašytų ir gautų tickerių skaičius;
  - įmonės su aktyviu SEC listingu, bet be kainų;
  - neatitikimų > 1 % H1 eilučių → kritinis.

**Po paleidimo:**
- **E-7.** Kritinės patikros nepraėjo → užantspauduoti failai neįrašomi.
- **E-8.** Tikrinama:
  - SHA (E1, E2, V6.2–V6.4) prieš ir po;
  - testai;
  - 0 užantspauduotų failų atverta.

**Automatinio patikrinimo planas:**
- testas, kad A1 kriterijų konstantos sutampa su registracija;
- testas, kad griežtas apkarpymas pašalina tuščias serijas;
- testas, kad žinomų nutekėjimų sąrašas nesiplečia tyliai (bet kuris naujas požymis su skirtumu → klaida).
