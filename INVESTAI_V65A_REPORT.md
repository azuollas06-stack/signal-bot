# INVESTAI V6.5a – diagnostinis etiketės buvimo zondas: ataskaita

Data: 2026-12-07.

**Paskirtis.** Tai **ne investavimo modelis**. Klasifikatorius prognozuoja tik tai, ar tikslo etiketė bus *prieinama*. Jis netinka naudoti kaip požymis, reitingas ar signalas. Įmonių lygio prognozės neišsaugotos.

**Kodas:**
- `v6/probe_v65a.py` (v1 – commit `e882a57`; v2 apsauga – `0ebc0c6`);
- `tests/test_v6_stage5.py`;
- `.github/workflows/v6_stage5.yml`.

**Paleidimai:**
- 47838902478 – visas zondas;
- 47841727515 – 3 nepavykusių eksperimentų v2 pakartojimas.

**Rezultatai:**
- `out_v6/stage5/probe_v65a.json`;
- `out_v6/stage5/probe_v65a_rerun_v2.json`;
- `out_v6/experiment_log_v6.jsonl` – 40 įrašų, papildomas; pirmi 37 sutampa baitas į baitą su `be69f6d`.

## 1. Apimtis ir ribos

**Kas padaryta:**
- kohortos 2012–2021;
- užšaldyti V6.3 tikslai (SHA patikrinamas, kitaip kodas sustoja);
- V6.2 požymių rinkinys `fund_v6_tree` (115 požymių, SHA `b7ece3bd…`);
- V6.4 būsenos `cd363aa6…`.

**Ko nedaryta:**
- V6.5b, A/B/C prognozavimo modeliai, reitingai ir signalai;
- C šeimos eksperimentai;
- mokami API ir pirkimai;
- `main`, svetainės ir Telegram pakeitimai.

**Užšaldyti V1–V6.3 artefaktai nepakeisti.**

**Draudžiami požymiai.** `priced`, `listed_now`, `tic` ir `status_now` atspindi dabartinę būseną, todėl kode jie uždrausti kaip požymiai. Tai tikrina testas. `priced` ir `listed_now` naudoti tik kaip *etiketės* atrankos zonde (5 skyrius).

## 2. Įgyvendinimas

**Mechanizmai.** Kiekvienam tikslui tiriami keturi tinkamų eilučių praleidimo mechanizmai:

| Mechanizmas | Etiketė = 1, kai | Imtis |
|---|---|---|
| `avail` | etiketė prieinama (`complete`) | visos tinkamos eilutės |
| `exit` | išėjimas lange | – |
| `acq` | įsigijimas lange | – |
| `data` | `data_missing` | tik likusios biržoje |

**Walk-forward su embargo:**
- testo metai Y = 2014–2021; mokymas – kohortos ≤ Y − E;
- embargo E: 12 mėn. → 2 m., 36 mėn. → 4 m., 60 mėn. → 6 m. (V6.4, nemažinta);
- papildoma apsauga: jei mokymo eilutės būsena žinoma (t + h + 120 d.) po testo metų pabaigos, keliama `EmbargoViolation` (yra testas);
- fold praleidžiamas, jei bet kuri klasė turi < 20 eilučių.

**Modeliai:**
- HGB – fiksuoti hiperparametrai, be derinimo;
- logistinė regresija – 1–99 % winsorizacija, mediana + trūkumo indikatoriai, standartizacija, C = 0,1.

**Etalonai:**
- trūkstamų požymių skaičius;
- dydis (`log_public_float`);
- geriausias vienas požymis – parinktas **tik mokymo** duomenyse (yra testas).

**Pagrindinė metrika – AUC metų viduje** (vidurkis per testo metus). Bendras AUC iškreipiamas metų lygio skirtumų: sintetiniame teste atsitiktiniai požymiai davė bendrą AUC 0,456, o metų viduje – 0,487. Taip pat pateikiami bendras AUC ir PR-AUC.

**Neapibrėžtis:** HGB – geriausio etalono skirtumas, 95 % PI iš įmonių klasterių bootstrap (300).

**Kiti tyrimai:**
- **Įmonių atskyrimas (company-disjoint).** Iš mokymo pašalinamos testo metų įmonės. Taip matuojama, kiek rezultato lemia tos pačios įmonės pasikartojimas.
- **Pogrupiai:** kaina, PF kvintilis, sektorius, metai.
- **Permutacinė svarba** (`avail`, paskutiniai testo metai) – tik diagnostikai.

## 3. Validacijos rezultatai (walk-forward su embargo)

AUC – metų viduje. Δ – HGB atėmus geriausią mokyme parinktą etaloną, su 95 % PI (įmonių klasterių bootstrap).

| Tikslas · mechanizmas | n | Teigiamų | HGB AUC | PR-AUC | Logit | Geriausias etalonas | Δ [95 % PI] |
|---|---|---|---|---|---|---|---|
| g12 · avail | 23 178 | 21 342 | 0,741 | 0,959 | 0,715 | dydis 0,598 | +0,143 [0,121; 0,164] |
| g12 · exit | 22 553 | 1 211 | 0,700 | 0,155 | 0,670 | 1 požymis 0,601 | +0,099 [0,077; 0,122] |
| g12 · acq | 22 296 | 954 | 0,673 | 0,095 | 0,647 | 1 požymis 0,611 | +0,062 [0,036; 0,086] |
| g12 · data | 21 967 | 625 | 0,846 | 0,542 | 0,844 | trūkumai 0,735 | +0,111 [0,089; 0,137] |
| g36 · avail | 23 178 | 18 521 | 0,686 | 0,896 | 0,669 | 1 požymis 0,621 | +0,064 [0,048; 0,081] |
| g36 · exit | 22 444 | 3 923 | 0,695 | 0,306 | 0,669 | 1 požymis 0,625 | +0,071 [0,054; 0,088] |
| g36 · acq | 21 467 | 2 946 | 0,648 | 0,194 | 0,628 | 1 požymis 0,572 | +0,076 [0,054; 0,107] |
| g36 · data | 19 255 | 734 | 0,781 | 0,177 | 0,762 | trūkumai 0,766 | +0,015 [−0,014; 0,041] **n.r.** |
| g60 · avail | 20 599 | 14 773 | 0,694 | 0,867 | 0,664 | 1 požymis 0,651 | +0,043 [0,022; 0,064] |
| g60 · exit | 20 222 | 5 449 | 0,697 | 0,421 | 0,664 | 1 požymis 0,655 | +0,042 [0,022; 0,064] |
| g60 · acq | 18 844 | 4 071 | 0,636 | 0,267 | 0,624 | 1 požymis 0,588 | +0,048 [0,014; 0,080] |
| g60 · data | 15 150 | 377 | 0,751 | 0,075 | 0,584 | trūkumai 0,736 | +0,015 [−0,064; 0,096] **n.r.** |
| q12 · avail | 24 553 | 19 418 | 0,886 | 0,949 | 0,869 | trūkumai 0,768 | +0,118 [0,108; 0,128] |
| q12 · exit | 20 771 | 1 353 | 0,729 | 0,238 | 0,705 | 1 požymis 0,604 | +0,125 [0,101; 0,147] |
| q12 · acq | 20 435 | 1 017 | 0,700 | 0,139 | 0,680 | 1 požymis 0,607 | +0,093 [0,069; 0,117] |
| q12 · data | 23 200 | 3 782 | 0,954 | 0,871 | 0,942 | trūkumai 0,836 | +0,117 [0,107; 0,129] |
| q36 · avail | 11 437 | 6 843 | 0,822 | 0,888 | 0,804 | 1 požymis 0,709 | +0,114 [0,097; 0,129] |
| q36 · exit | 7 010 | 167 | 0,920 | 0,365 | 0,895 | 1 požymis 0,919 | +0,001 [−0,039; 0,046] **n.r.** |
| q36 · data | 11 270 | 4 427 | 0,820 | 0,699 | 0,801 | 1 požymis 0,707 | +0,114 [0,098; 0,129] |
| q60 · avail | 9 759 | 6 360 | 0,789 | 0,887 | 0,760 | 1 požymis 0,713 | +0,076 [0,055; 0,097] |
| q60 · exit | 6 546 | 186 | 0,934 | 0,435 | 0,892 | dydis 0,903 | +0,031 [−0,012; 0,076] **n.r.** |
| q60 · data | 9 573 | 3 213 | 0,781 | 0,588 | 0,752 | 1 požymis 0,709 | +0,072 [0,051; 0,094] |
| det36 · avail | 11 437 | 9 689 | 0,967 | 0,990 | 0,953 | trūkumai 0,879 | +0,088 [0,072; 0,102] |
| det36 · exit | 9 792 | 103 | 0,986 | 0,837 | 0,992 | trūkumai 0,850 | +0,136 [0,094; 0,184] |
| det36 · data | 11 334 | 1 645 | 0,963 | 0,919 | 0,954 | trūkumai 0,881 | +0,081 [0,064; 0,097] |

- **Sutrumpinimai:** g = `hg_biz_g*_v1`, q = `qv_q*_v1`, det36 = `qv_deterioration36_v1`; n.r. – nereikšminga (PI apima 0).
- **Praleista:** `acq` tikslams q36, q60 ir det36 – per mažai klasių QV visatoje.
- **g60:** testo metai tik 2019–2020; rezultatas silpnas.

## 4. Įmonių atskyrimas – patvirtintas pasikartojimo efektas

AUC metų viduje:

| Tikslas · avail | Walk-forward | Atskyrus įmones | Pokytis |
|---|---|---|---|
| g12 | 0,741 | 0,683 | −0,058 |
| g36 | 0,686 | 0,574 | −0,112 |
| g60 | 0,694 | 0,588 | −0,106 |
| q12 | 0,886 | 0,858 | −0,028 |
| q36 (v2) | 0,822 | 0,754 | −0,068 |
| q60 (v2) | 0,789 | 0,723 | −0,066 |
| det36 (v2) | 0,967 | 0,958 | −0,009 |

**v2 įspėjimas.** Atskyrus įmones, QV mokymo imtys tampa labai mažos (143–491 eilutė vienam fold'ui). v2 įverčiai triukšmingi; juos reikia vertinti kaip apatinę ribą, ne kaip tikslų dydį.

## 5. Atrankos šališkumo analizė

### 5.1 Kas lemia, ar etiketė bus prieinama

**Dydis (monotoninis ryšys, patvirtinta).** `hg_biz_g36_v1` etiketės prieinamumas pagal PF kvintilį:

| PF kvintilis | Prieinamumas |
|---|---|
| 0 | 76 % |
| 1 | 73 % |
| 2 | 79 % |
| 3 | 84 % |
| 4 | 90 % |

`g12` tas pats ryšys: nuo 89 % iki 96 %. Permutacinėje svarboje `log_public_float` – pirmas visiems verslo tikslams.

**Kainos būsena (išlikimo šališkumas, patvirtinta).** Prieinamumas pagal tai, ar įmonė turi kainą šiandien:

| Tikslas | Su kaina | Be kainos |
|---|---|---|
| g36 | 97 % | 50 % |
| g12 | 98 % | 82 % |

Įmonės, kurių šiandien nebėra, praranda etiketes daug dažniau.

**Atrankos zondas.** Dabartinę būseną (`priced` / `listed_now`) iš PIT požymių galima prognozuoti GroupKFold(5) pagal įmonę:

| Etiketė | HGB AUC | AUC metų viduje | Trūkumų etalonas |
|---|---|---|---|
| `priced` | 0,769 | 0,755 | 0,529 |
| `listed_now` | 0,765 | 0,751 | 0,530 |

Išgyvenusiųjų imtis sistemingai skiriasi nuo visos visatos.

**Sektorius (skirtumai patvirtinti, priežastis – hipotezė).** `q12` prieinamumas:

| Sektorius | Prieinamumas |
|---|---|
| Finansai ir nekilnojamas turtas | 37 % |
| Kasyba ir energetika | 62 % |
| Statyba | 67 % |
| Kiti | 81–89 % |

Finansų sektoriuje tikėtina priežastis – `excluded_financial` ir QV laukų nebuvimas (hipotezė, žr. 8 skyrių).

**Kohorta.** `g12` prieinamumas metams auga nuo 90 % (2015) iki 94 % (2021); `g36` stabilus (~81 %). Metų lygio poslinkiai yra; todėl pagrindinė metrika – AUC metų viduje.

### 5.2 Mechanizmai atskirai

**Išėjimas ir įsigijimas – nuspėjami iš PIT požymių, bet silpnai:**
- AUC 0,64–0,73;
- PR-AUC: g12 acq – 0,095, kai bazinis lygis ~4 %;
- įsigijimų dažnis – ~4–6 % per metus, nemonotoniškas pagal dydį.

Tai **ne atsitiktinis praleidimas** (ne MCAR). Bet kuris A/B modelis, apmokytas tik su prieinamomis etiketėmis, mokysis iš sistemingai pakreiptos imties.

**Duomenų trūkumas (`data`):**
- QV tikslams stipriai nuspėjamas: q12 0,954, det36 0,963. Tai mechaninis efektas – tikslui reikalingi tie patys finansiniai laukai, kurių trūksta jau požymiuose. Svarbiausi požymiai: `ttm_fcf`, `q_om`, `roic_proxy`, `op_margin`.
- Verslo tikslams g36 ir g60 HGB nepranoksta trūkumų skaičiaus etalono (Δ n.r.). Jų `data` trūkumą pakankamai paaiškina paprastas trūkumų skaičius.

**QV `exit` (36/60 mėn.):**
- labai aukštas AUC (0,92–0,99), bet tik 103–186 teigiami atvejai;
- q36 ir q60 HGB nepranoksta vieno požymio etalono;
- det36 tiesinė regresija (0,992) ≥ HGB.

Signalas sutelktas viename ar keliuose požymiuose. Tai **hipotezė, ne įrodymas** (mažas teigiamų skaičius).

### 5.3 Kas iš to seka V6.5b planavimui (be veiksmų)

Tai rizikos, ne sprendimai:
1. A/B modelių vertinimas tik su `complete` eilutėmis pakreiptas didesnių ir išgyvenusių įmonių naudai.
2. Svertinis koregavimas pagal atvirkštinę prieinamumo tikimybę (IPW) techniškai įmanomas, nes prieinamumas nuspėjamas (AUC 0,69–0,97). Bet:
   - jis padidintų dispersiją;
   - dalis mechanizmų (įsigijimai, `acquired_unknown`) priklauso nuo neišmatuotų rezultatų.

   Tai savininko sprendimas.
3. `g36`, `g60` ir QV 36/60 mėn. tikslams stiprus įmonių pasikartojimo efektas: atskyrus įmones, AUC **sumažėja 0,066–0,112 punkto** (galutinis AUC 0,574–0,754). Būsimas vertinimas turėtų turėti įmonių atskyrimo jautrumą.

## 6. Nepavykę eksperimentai (išsaugoti)

**v1 gedimas.** `qv_q36_v1`, `qv_q60_v1` ir `qv_deterioration36_v1` `avail|company_disjoint` (paleidimas 47838902478) baigėsi klaida `ValueError: window shape cannot be larger than input array shape`.

**Priežastis (atkurta lokaliai ir teste).** sklearn 1.9.1 HGB lūžta, kai mokymo imtyje yra stulpelis, kurio visos reikšmės – NaN. Atskyrus įmones, pirmuose fold'uose taip nutinka vienam požymiui.

**Sprendimas (v2):**
- `hgb_features()` praleidžia mokyme visiškai tuščius stulpelius – sprendžiama tik iš mokymo duomenų;
- kai tokių stulpelių nėra, rezultatas identiškas v1;
- praleisti stulpeliai fiksuojami `folds[].hgb_dropped_all_nan`.

**Pakartojimas.** Pakartoti tik tie 3 eksperimentai – nauji raktai `…|v2_allnan_guard` (paleidimas 47841727515). v1 nesėkmės įrašai žurnale ir `probe_v65a.json` palikti.

**Rezultatai:** q36 0,754, q60 0,723, det36 0,958 (AUC metų viduje). Praleistas 1 stulpelis – tik pirmame fold'e.

**Kiti v1 eksperimentai** paleisti be apsaugos. Juose klaidos nebuvo, todėl visų tuščių stulpelių nebuvo ir v2 jų nekeistų.

## 7. Testai

**Visi testai:** `python -m pytest -q tests/` – **260 passed**:
- lokaliai;
- workflow paleidime 47841727515 (`out_v6/stage5/pytest_rerun_v2.txt`);
- v1 paleidime – 259 passed (be naujo testo).

**V6.5a testai (`tests/test_v6_stage5.py`, 9):**
- D1 riba, kvotos ir determinizmas;
- metų grupės;
- mechanizmų etiketės;
- AUC metų viduje šalina metų poslinkius;
- etalonas parenkamas tik mokyme;
- embargo pažeidimas keliamas;
- draudžiami požymiai nėra užšaldytame rinkinyje;
- žurnalas tik papildomas;
- v2 apsauga šalina tik visiškai tuščius stulpelius (ir atkuria v1 gedimą).

## 8. Patvirtinta ir hipotezės

**Patvirtinta (iš rezultatų, su PI):**
1. Etikečių prieinamumas visiems 7 tikslams nuspėjamas iš PIT požymių gerokai geriau nei paprasti etalonai. Visi `avail` Δ > 0; PI neapima 0.
2. Prieinamumas monotoniškai susijęs su dydžiu; įmonės be dabartinės kainos praranda etiketes daug dažniau (išlikimo šališkumas).
3. Išėjimas ir įsigijimas nėra atsitiktiniai (AUC 0,64–0,73) – trūkumas ne MCAR.
4. Dalis nuspėjamumo – tos pačios įmonės pasikartojimas: atskyrus įmones, AUC **sumažėja 0,009–0,112 punkto**; galutinis AUC – 0,574–0,958 (žr. 10 skyrių).
5. QV `data` trūkumas daugiausia mechaninis (tie patys finansiniai laukai).
6. Verslo tikslų (g36, g60) `data` trūkumą pakankamai paaiškina trūkumų skaičius.

**Hipotezės (netikrinta):**
1. Konkretūs veiksniai pagal permutacinę svarbą. Pvz., `k8_days_since_agreement` (8-K reikšmingos sutartys) gali būti įsigijimo pirmtakas – reikia atskiro testo.
2. QV 36/60 mėn. `exit` signalas sutelktas keliuose požymiuose (maža imtis).
3. IPW koregavimas sumažintų šališkumą – nepatikrinta.
4. Finansų sektoriaus mažą QV prieinamumą lemia tik `excluded_financial`, o ne duomenų kokybė – reikia skaidymo.

## 9. Git

| Commit | Turinys |
|---|---|
| `e882a57` | V6.5a ir D1 kodas, testai, workflow |
| `be69f6d` | v1 rezultatai (CI) |
| `0ebc0c6` | v2 apsauga, pakartojimo režimas, testas, tiekėjų juodraščiai |
| `af4fb59` | v2 rezultatai (CI) |
| Paskutinis | ataskaitos ir handoff (SHA – galutinėje žinutėje) |

**STOP.** V6.5b nepradėtas. Reikia aiškaus savininko patvirtinimo.

## 10. Pataisa (2026-12-10): įmonių atskyrimo rezultatų formuluotė

Ankstesnėje santraukoje (handoff ir galutinėje žinutėje) buvo parašyta „atskyrus įmones, AUC sumažėja iki 0,11“. **Tai klaidinga formuluotė.** AUC nesumažėjo *iki* 0,11; jis sumažėjo *0,009–0,112 punkto*. Skaičiai 4 skyriaus lentelėje buvo teisingi.

Patikrinta iš `out_v6/stage5/probe_v65a.json` ir `probe_v65a_rerun_v2.json` (HGB, AUC metų viduje, mechanizmas `avail`):

| Tikslas | (a) Galutinis AUC atskyrus įmones | (b) Standartinis walk-forward AUC | (a) − (b) pokytis, AUC punktais | (c) Skirtumas nuo etalono atskyrus įmones |
|---|---|---|---|---|
| `hg_biz_g12_v1` | 0,6828 | 0,7407 | −0,0579 | neskaičiuota |
| `hg_biz_g36_v1` | 0,5735 | 0,6855 | −0,1120 | neskaičiuota |
| `hg_biz_g60_v1` | 0,5883 | 0,6938 | −0,1055 | neskaičiuota |
| `qv_q12_v1` | 0,8581 | 0,8863 | −0,0282 | neskaičiuota |
| `qv_q36_v1` (v2) | 0,7541 | 0,8224 | −0,0683 | neskaičiuota |
| `qv_q60_v1` (v2) | 0,7234 | 0,7890 | −0,0656 | neskaičiuota |
| `qv_deterioration36_v1` (v2) | 0,9580 | 0,9671 | −0,0091 | neskaičiuota |

- **(c) V6.5a neskaičiuota:** etalonai nebuvo permokyti be testo įmonių. Standartinio walk-forward skirtumas nuo etalono (3 skyrius) atskyrus įmones netaikytinas.
- **Stebėjimas, ne išvada:** `g36` HGB AUC atskyrus įmones (0,574) yra žemesnis už standartinio walk-forward geriausią etaloną (0,621). Tiesiogiai šių skaičių lyginti negalima, nes etalonas buvo mokytas be įmonių atskyrimo.
- **V6.5b** (c) skaičiuoja `hg_biz_g12_v1` ir `qv_q12_v1` tikslams: etalonai taip pat permokomi be testo įmonių.
