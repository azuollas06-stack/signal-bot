# InvestAI V5 – 4.4.1 etapas: savininko patvirtinti tęsiniai (įgyvendinimo ataskaita)

Šaka: `investai-v5-hybrid-intelligence`.

Paleidimai (rankiniai, tik V5 šakoje):

| Paleidimas | Turinys |
|---|---|
| 47634630054 | 10-K nepriklausoma imtis ir vertinimas. Tikslo darbas turėjo klaidą – žr. S2 ataskaitą; klaidingi rezultatai išsaugoti `out_v5/stage441/run1_47634630054_defective/` |
| 47636195450 | Tikslas ir atsitiktinio baseline'o tyrimas (pataisytas kodas) |

Duomenys: tik nemokami SEC duomenys ir esama Yahoo grandinė. Mokamų ar AI užklausų nebuvo.

## 1. Ataskaitos

1. `INVESTAI_V5_STAGE4_4_1_IMPLEMENTATION_REPORT.md` – ši
2. `INVESTAI_V5_STAGE4_4_1_S2_TARGET_AUDIT.md`
3. `INVESTAI_V5_STAGE4_4_1_10K_INDEPENDENT_VALIDATION.md`
4. `INVESTAI_V5_STAGE4_4_1_RANDOM_BASELINE_AUDIT.md`

Rezultatai – tik naujame aplanke `out_v5/stage441/`. 4.3 ir 4.4 rezultatai bei ataskaitos **nepakeisti**: `git diff 8484006..HEAD` jiems tuščias.

## 2. Užduotys

| # | Užduotis | Rezultatas |
|---|---|---|
| 1 | Naujas S2 pagrindu sukurtas tikslas | `distress36_clean_v1`: 960 teigiamų (be kainų 894, su kainomis 66), 20 766 neigiami, 4 346 nepriskirti; kiekviena eilutė su įrodymais (`target_provenance.csv.gz`). HGB AUC: be kainų 0,772 [0,753; 0,791]; su kainomis 0,559 [0,470; 0,654]; vien dydis bendrai 0,750. Originali S2 nekeista |
| 2 | Nepriklausoma 10-K validacija | Nauja sėkla, 100 dokumentų pagal 8 agentų sluoksnius, 80 ankstesnės imties įmonių neįtraukta. Manifestas užšaldytas atskiru commit'u (`a344a83`) prieš vertinimą. Rankiniu būdu (32 dok.): Item 1, 1A, 7 – 32/32, Item 8 – 31/32. Automatiškai: visos 4 dalys tinkamos arba tikrai nėra 93/100 [0,863; 0,966]. 5 defektai užregistruoti, **netaisyti** |
| 3 | Atsitiktinio baseline'o tyrimas | Įgyvendinimo klaidos nėra. 100 naujų sėklų: vidurkis 0,5002, SD 0,0071, [0,4841; 0,5138]. Fiksuota sėkla – retas nuokrypis (z = −2,74), daugiausia dėl 2019 m. vektoriaus |
| 4 | SIC 6324 | Paliekama tarp draudikų, neįtraukiama. Pagrindimas ir poveikis (89 eilutės / 15 įmonių; QV – po 57 eilutes, HG – 6 ir 8) įrašyti `v5/fin_class.py` komentare; testas užtikrina, kad 6324 lieka draudikas ir neįtraukiama |

**SIC 6324 pastaba:**
- Sveikatos planai (pvz., Humana, UnitedHealth, Centene, Molina, Cigna, Elevance) prisiima draudimo riziką ir yra prižiūrimi draudimo reguliuotojų (rizikos kapitalas, statutory reikalavimai, MLR). Todėl, savininko sprendimu (2026-12-06), lieka „draudikai“ ir į keturias strategijas neįtraukiami.
- Poveikis – 89 įmonės-metų eilutės / 15 įmonių. Įtraukus, tinkamų eilučių būtų: QV 1–3 m. ir QV 3–10 m. – po 57, HG 1–3 m. – 6, HG 3–10 m. – 8.
- Į Quality & Value jie tyliai neįtraukiami.

## 3. Pakeisti ir nauji failai

Nauji:
- `v5/run_stage441.py` – švarus tikslas, vertinimas, atsitiktinio baseline'o tyrimas;
- `v5/tenk_indep.py` – nepriklausoma imtis:
  - atranka;
  - užšaldymas su SHA-256;
  - draudimas perrašyti manifestą;
  - vertinimas;
- `.github/workflows/v5_stage441.yml`;
- `tests/test_v5_stage441.py`.

Pakeisti:
- `v5/exit_semantics.py` – pridėti įrodymai (kilmė) prie kategorijos; logika ir versija `exit_detail_v2` nekeistos;
- `v5/fin_class.py` – tik 6324 sprendimo dokumentacija (komentaras), klasifikacija nekeista.

Skaidytuvas (`v5/research/evidence.py`) šiame etape **nekeistas**. Nepriklausoma imtis netobulinimui.

## 4. Testai

| Rodiklis | Reikšmė |
|---|---|
| Testų prieš (4.4 pabaiga) | 191 |
| Testų po | 199 |
| Praėjo / nepavyko / praleista (lokaliai, galutinis commit) | 199 / 0 / 0 |
| Nauji regresiniai testai | 8 |
| Pakeisti / ištrinti esami | 0 / 0 |
| Trukmė | ~49 s lokaliai |

Nauji testai:
- tikslo apibrėžimas – nežinoma ≠ 0; NaN listingo pabaiga reiškia „nėra išėjimo“;
- įrodymų kilmė;
- atsitiktinio baseline'o tyrimas;
- 10-K sluoksniai ir išskyrimai;
- deterministinė atranka;
- manifesto apsauga;
- 6324 klasifikacija.

**GitHub paleidime** 47636195450 testai: 198 praėjo, 1 nepavyko – `test_tenk_indep_refuses_to_overwrite_frozen_manifest`. Paleidimas naudojo ankstesnį commit'ą. Testas tikrino manifesto apsaugą, kuri tada buvo po SEC kliento sukūrimo, o testų aplinkoje nėra SEC_USER_AGENT. Kodas pataisytas commit'e `ffc84eb`: apsauga perkelta prieš kliento sukūrimą. Lokaliai su galutiniu kodu – 199/199. Tikslo ir baseline'o rezultatams įtakos neturi.

## 5. Suvestinė

| Sritis | Būsena | Įrodymai | Likusi rizika |
|---|---|---|---|
| Naujas tikslas | **PARTIAL** | Švarios klasės su įrodymais; be kainų AUC 0,772 > dydis 0,652 | Atranka pagal ateitį (kainos ≈ išlikimas); 8-K 3.01 apima ir listingo perkėlimą; su kainomis tik 66 teigiamų – nepasitvirtino |
| 10-K nepriklausoma validacija | **PARTIAL** | 32 rankiniu būdu patikrinti dok., 100 automatiškai, užšaldyta prieš vertinimą | 5 defektai (įskaitant 1 išimtį); 32 dok. imtis – PI apatinė riba 0,89 |
| Atsitiktinis baseline'as | **PASS** | Klaidos nėra; 100 sėklų pasiskirstymas | Rekomenduojama rodyti nulinį pasiskirstymą, o ne vieną sėklą |
| SIC 6324 | **PASS** | Dokumentuota, testas | Sprendimas peržiūrimas tik savininko |
| Testai | **PASS** | 199/199 lokaliai | GitHub paleidime 1 testo klaida (paaiškinta, pataisyta) |

## 6. Ką saugu naudoti / kas išjungta

- `distress36_clean_v1` – tik aprašomajai analizei. **Išjungtas reitingams**, signalams ir atrankai.
- Financial Survival modelis – toliau nenaudoti kaip kokybės įrodymo. Įmonėms su kainomis prognozavimo galia nepatvirtinta.
- 10-K skaidytuvas – naudotinas vidiniams tyrimams, kai skyrius `ok` ir `confidence = ok`. Defektai D1–D4 laukia sprendimo; tada reikės naujos nepriklausomos imties.

## 7. Patvirtinimai

- Dirbta tik `investai-v5-hybrid-intelligence` šakoje.
- `main` nekeista: paskutiniai commit'ai – automatiniai produkcinio boto „Signalai svetainei“.
- Produkcija, svetainė, Telegram ir produkcinės darbo eigos nekeisti.
- V1–V4, 4.3, 4.4 rezultatai ir `research_registry/` nepakeisti.
- Mokamų, AI užklausų ar mokamų duomenų nebuvo. Reitingų, rekomendacijų, signalų ar kainų tikslų nėra.
- **4.5 etapas nepradėtas** – laukiama savininko patvirtinimo.
