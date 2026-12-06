# InvestAI V5 – 4.4.1 etapas: atsitiktinio baseline'o tyrimas

Paleidimas 47636195450, `out_v5/stage441/results.json` → `random_baseline`. Tikslas – S2 (`distress36`), walk-forward testas 2015–2021.

## 1. Klausimas

4.4 etape fiksuotos sėklos atsitiktinis baseline'as davė AUC **0,468**, o 20 kitų sėklų vidurkis buvo 0,501 (intervalas 0,488–0,515).

Šiame paleidime Yahoo duomenys parsiųsti iš naujo: testo eilučių 18 761 vietoj 18 757, teigiamų tiek pat (1 114). Ta pati fiksuota sėkla dabar duoda **0,4755**: 4 papildomos eilutės pastūmė atsitiktinius vektorius.

## 2. Patikros

| Patikra | Rezultatas |
|---|---|
| Atsitiktinis balas generuojamas | `np.random.default_rng(42 + metai).random(n)` – kiekvieniems testo metams atskirai |
| Ar balai generuojami ir vertinami tose pačiose eilutėse | **Taip** – eilutės sutampa su walk-forward; perskaičiuoti balai identiški saugotiems stulpelyje `p_random` |
| AUC iš saugotų ir perskaičiuotų balų | 0,4755 = 0,4755 |
| Atkuriamumas (ta pati sėkla du kartus) | Identiška |
| Lygios reikšmės balų tarpe | 0 |
| Trūkstami balai / etiketės vertinime | 0 / 0 |
| AUC skaičiavimas | Mann–Whitney per rangus (`scipy.rankdata`); sutampa su `sklearn.roc_auc_score` |
| Teigiamų pasiskirstymas eilutėse | Metų bloke pirmiau eina įmonės su kainomis (pirmoji pusė – 100 % su kainomis), teigiami susitelkę bloko gale: vidutinė santykinė vieta 0,58–0,73; eilutės numerio AUC 0,59–0,75 |

Teigiamų telkimasis bloko gale nesukelia šališkumo, nes atsitiktiniai balai yra nepriklausomi nuo eilutės vietos. Tai patvirtina sumaišymo bandymas (3 sk.).

## 3. Pasiskirstymai

| Bandymas | Kartų | Vidurkis | SD | 2,5–97,5 procentilis | Min – max |
|---|---|---|---|---|---|
| Naujos sėklos `default_rng([k, metai])` | 100 | **0,5002** (95 % PI vidurkiui [0,4988; 0,5016]) | 0,0071 | 0,4841 – 0,5138 | 0,4785 – 0,5228 |
| Fiksuoti vektoriai (sėkla 42 + metai), eilutės sumaišytos kiekvienais metais | 100 | 0,5007 | 0,0094 | – | 0,4786 – 0,5289 |
| Analitinė nulinė hipotezė (Hanley–McNeil, AUC = 0,5) | – | 0,5 | 0,0089 | ≈ 0,4825 – 0,5175 | – |
| Papildomai: sintetinės etiketės (tie patys skaičiai pagal metus), naujos sėklos | 1 000 | 0,4998 | 0,0092 | 0,4822 – 0,5166 (0,5 % – 0,4758) | – |

Fiksuotos sėklos AUC pagal metus:

| Metai | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|
| AUC | 0,473 | 0,462 | 0,493 | 0,488 | **0,416** | 0,507 | 0,486 |

2019 m. vieni (155 teigiamos, SD ≈ 0,024) yra apie −3,5 SD.

## 4. Išvada

- **Įgyvendinimo klaidos nerasta.** Balai generuojami ir vertinami tose pačiose eilutėse, atkuriami, be lygių ir trūkstamų reikšmių. Metrika standartinė.
- Fiksuotos sėklos rezultatas yra **retas, bet galimas atsitiktinis nuokrypis**:
  - z = −2,74 (p ≈ 0,006 dvipusis);
  - jis mažesnis už visus 100 naujų sėklų rezultatų;
  - jį daugiausia lemia 2019 m. vektorius;
  - kadangi sėkla fiksuota, tas pats nuokrypis pasikartoja kiekviename paleidime su beveik tomis pačiomis eilutėmis. Todėl 4.4 jis atrodė „sistemingas“.
- 100 sėklų SD (0,0071) mažesnis nei analitinis (0,0089). Sintetinis bandymas su 1 000 kartų davė 0,0092, todėl tai, tikėtina, 100 imties svyravimas. Pažymima kaip **neaišku (smulku)**.
- 0,50 nebuvo įrašytas ranka, metrika nekeista.
- **Rekomendacija:** atsitiktinį baseline'ą rodyti kaip nulinį pasiskirstymą – daug sėklų arba analitinis SD – o ne vieną fiksuotą sėklą. Modelių palyginimams su atsitiktiniu naudoti pasiskirstymo procentilius. Šiame etape esamas baseline'as nepakeistas (užšaldyti rezultatai), rekomendacija – kitam etapui.

Regresinis testas: `tests/test_v5_stage441.py::test_random_baseline_study_reproduces_and_reports_distribution`.
