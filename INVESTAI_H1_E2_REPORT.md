# INVESTAI H1 – E2 ataskaita: modelių mokymas ir užšaldymas

- **Data:** 2026-12-10.
- **Savininko patvirtinimas:** 2026-12-10 17:59 („PATVIRTINU E2 – GO“), su 6 griežtomis sąlygomis.
- **Pagrindas:** E1 registruota preregistracija v4 (`b7f6cbb6…`, E1 commit `4920ebd`), 4 sk. (S2 A, S6).
- **Kodas:** `v6/h1_e2.py` (commit `c04fbb0`), `.github/workflows/h1_e2.yml`.
- **Vykdymas:** GitHub Actions run `48589238601`. Rezultatų commit – `8031784`.
- **Užšaldyta:** `out_v6/h1_models/`. Manifestas `e2_manifest.json`, SHA-256 `dc6eee5fa90ff1b67629305f30500f21e285bd0d38baf6df72ba753a744a7c08`.
- **Statusas:**
  - **E2 atlikta su vienu užfiksuotu nuokrypiu.** Jis susijęs tik su papildomu IPW modeliu (8 sk.).
  - Manifesto bendra žymė `all_ok = false`; ji nekeista.
  - **E3 ir E4 nevykdyti. STOP.**

## 1. Santrauka

| Klausimas | Atsakymas |
|---|---|
| Mokymo duomenys | Tik kūrimo kohortos **2012–2021** (21 342 eilutės, 3 981 teigiama; 4 103 įmonės) |
| Pirminis modelis | XGBoost; parinkta konfigūracija `eta 0,03 / max_depth 6 / min_child_weight 5`, **98 iteracijos** |
| Parinkimo procedūra | V6.5b `tune()` be pakeitimų: 8 konfigūracijų tinklelis, ankstyvas sustabdymas (≤ 2 000, kantrybė 100), vidinis mokymas ≤ 2019, vidinė validacija 2021 |
| Ablacijos (C6 / D6) | 11 XGBoost, pirminio konfigūracija ir 98 iteracijos; kiekvienas rinkinys skiriasi nuo pagrindinio |
| Etalonai | Parsimoninis logit (7 požymiai, L2, C = 0,1). `last_growth` ženklas +1 (mokymo metų AUC 0,637) |
| Antriniai (aprašomieji) | HGB, LightGBM, CatBoost – ta pati procedūra |
| Atkuriamumas – sprendimų modeliai | XGBoost (12), HGB, LightGBM: dviejų nepriklausomų kopijų **baitai tapatūs**. Parsimoninis logit: Δ 4e-15. CatBoost: prognozės tapačios (baitai skiriasi dėl GUID) |
| V6.5b kodo kelio atitikimas | E2 kodas su 2021 testo metais atkūrė V6.5b XGBoost 2021 m. prognozes (pagrindinis + 11 ablacijų) **float32 tapatumu** ir tą pačią konfigūraciją bei iteracijas (132) |
| PIT / embargo | Visos patikros praėjo (3 sk.) |
| H1 užantspaudavimas | 0 užantspauduotų failų atverta; `out_v6/h1`, `work_h1` neegzistuoja; H1 prognozių nėra |
| E1 failai | SHA nepakito (prieš ir po) |
| Testai | 325 praėjo prieš ir po E2 (workflow); lokaliai su nekeičiamumo testu – 326 |
| **Nuokrypis** | IPW prieinamumo modelio (tik papildoma jautrumo analizė) kopija b skyrėsi nuo kopijos a 8,7e-5 > 1e-9 ribos. Diagnostika: 4 papildomi nepriklausomi mokymai atkūrė užšaldytą modelį **bitų tikslumu** (8 sk.) |

## 2. Kas apmokyta ir užšaldyta

Visi modeliai mokyti tik ≤ 2021 kohortomis. Vienas modelių rinkinys skirtas abiem H1 kohortoms (S2 A).

| Modelis | Vaidmuo | Konfigūracija | Iter. | Požymiai | Failas | Modelio SHA-256 (pradžia) |
|---|---|---|---|---|---|---|
| `xgb` | Pirminis (S6) | eta 0,03; gylis 6; mcw 5 | 98 | 115 | `xgb.ubj.gz` | `682189d666fec047` |
| `xgb_ab1_augimas` | C6 / D6 | = pirminio | 98 | 96 | `xgb_ab1_augimas.ubj.gz` | `adbd0d0afb9e5bc3` |
| `xgb_ab1_kokybė` | C6 / D6 | = pirminio | 98 | 90 | `xgb_ab1_kokybe.ubj.gz` | `9f5af73f80f2460c` |
| `xgb_ab1_sveikata` | C6 / D6 | = pirminio | 98 | 101 | `xgb_ab1_sveikata.ubj.gz` | `2b72b7d7ae0ff22d` |
| `xgb_ab1_praskiedimas` | C6 / D6 | = pirminio | 98 | 112 | `xgb_ab1_praskiedimas.ubj.gz` | `6a45425087ce2ad8` |
| `xgb_ab1_koncentracija` | C6 / D6 | = pirminio | 98 | 110 | `xgb_ab1_koncentracija.ubj.gz` | `257d03d866303132` |
| `xgb_ab1_8-K` | C6 / D6 | = pirminio | 98 | 87 | `xgb_ab1_8K.ubj.gz` | `90227ddeec9ba9fb` |
| `xgb_ab1_ketvirtiniai` | C6 / D6 | = pirminio | 98 | 99 | `xgb_ab1_ketvirtiniai.ubj.gz` | `7d7accea660dcb0d` |
| `xgb_ab1_sąveika` | C6 / D6 | = pirminio | 98 | 112 | `xgb_ab1_saveika.ubj.gz` | `85a81df9dc4fdf31` |
| `xgb_ab1_dydis` | C6 / D6 | = pirminio | 98 | 114 | `xgb_ab1_dydis.ubj.gz` | `d77ee770bdc128ec` |
| `xgb_ab1_istorija` | C6 / D6 | = pirminio | 98 | 114 | `xgb_ab1_istorija.ubj.gz` | `c696cf51249be72f` |
| `xgb_ab1_new_v6` | C6 / D6 | = pirminio | 98 | 90 | `xgb_ab1_new_v6.ubj.gz` | `0fa01b52d1e6d299` |
| `pars_logit` | Stipriausias etalonas | L2, C = 0,1 (fiksuota) | – | 7 | `pars_logit.pkl.gz` | `7c52b06dfbdc2faa` |
| `hgb` | Antrinis | lr 0,1; lapai 31; min. 20 | 17 | 115 | `hgb.pkl.gz` | `e02c9c936122882c` |
| `lgbm` | Antrinis | lr 0,03; lapai 31; min. 20 | 81 | 115 | `lgbm.txt.gz` | `e8dd4dcae219d6da` |
| `cat` | Antrinis | lr 0,1; gylis 6; l2 10 | 16 | 115 | `cat.cbm.gz` | `9754455691091a40` |
| `ipw_availability` | Tik papildomas IPW | L2, C = 0,1 (V6.5b `ipw()`) | – | 72 | `ipw_availability.pkl.gz` | `7491c23bc3a97a76` |

**Pastabos:**
- Pilni SHA-256, požymių sąrašai (eilės tvarka), praleisti stulpeliai (nė vieno), trūkumo indikatoriai, derinimo bandymai ir logit koeficientai – `e2_manifest.json`.
- Požymių sąrašai atskirai – `feature_lists.json`.
- Taisyklių etalonų ženklai iš ≤ 2021:
  - `last_growth` +1 (0,637);
  - `accel` +1 (0,574);
  - `size` −1 (0,420).
- Mokymo įmonių sąrašas (`train_ciks.txt`, 4 103 CIK) skirtas įmonių atskyrimo jautrumui E4. Tai ne prognozės.
- Failai suspausti deterministiniu gzip (mtime = 0). Saugomas ir failo, ir išpakuoto modelio SHA.
- Bendras dydis – 2,2 MB.

**XGBoost derinimas** (vidinė validacija 2021, AUC):

| Konfigūracija (eta / gylis / mcw) | 0,03/3/5 | 0,03/3/20 | **0,03/6/5** | 0,03/6/20 | 0,1/3/5 | 0,1/3/20 | 0,1/6/5 | 0,1/6/20 |
|---|---|---|---|---|---|---|---|---|
| AUC | 0,8219 | 0,8243 | **0,8285** | 0,8243 | 0,8219 | 0,8232 | 0,8232 | 0,8182 |
| Iteracijos | 153 | 153 | **98** | 96 | 40 | 31 | 31 | 32 |

Tai kūrimo (2021 kohortos) rezultatai. Tai ne H1 įvertinimas.

## 3. PIT ir embargo patikros (visos praėjo)

| Patikra | Rezultatas |
|---|---|
| Lentelės kohortos | 2012–2021; didžiausia t = 2021-12-31 (`prepare()` neleidžia 2022+) |
| Mokymo kohortos | 2012–2021 (≤ 2023 − E, E = 2) |
| Mokymo etiketės žinomos iki 2023-12-31 | Taip; vėliausia `available` – 2023-03-27 |
| Mokymo etikečių langai baigėsi iki 2023-12-31 | Taip; vėliausias `window_end` – 2022-12-31 |
| Tik `complete` etiketės | Taip; pašalinta (purge) 0 eilučių |
| Vidinis mokymas / validacija | ≤ 2019 / 2021 (be testo metų) |
| (cik, t) unikalumas | Taip |
| Draudžiami požymiai (`priced`, `listed_now`, `tic`, `status_now`) | Nenaudojami |
| Užšaldytų artefaktų SHA prieš ir po | Sutampa: požymių rinkinys `b7ece3bd…`, V6.3 tikslai, V6.4 būsenos, V6.2 lentelė, kodas |

## 4. Atkuriamumas

1. **Dvi nepriklausomos kopijos** (a ir b, atskiri runneriai):

   | Modeliai | Rezultatas |
   |---|---|
   | XGBoost (12), HGB, LightGBM | Baitai tapatūs, prognozių Δ = 0 |
   | Parsimoninis logit | Δ 4,3e-15 (≤ 1e-9) |
   | CatBoost | Prognozių Δ = 0; CBM formate yra atsitiktinis modelio GUID, todėl baitai skiriasi (užfiksuota manifeste) |
   | IPW | **Δ 8,7e-5 > 1e-9** – žr. 8 sk. |

2. **Perkrovimas.** Visi 17 modelių perkrauti iš išsaugotų baitų. Jie duoda tas pačias kontrolines prognozes (2021 kūrimo kohorta, 2 415 tinkamų eilučių; Δ ≤ 1e-9, SHA sutampa).
3. **V6.5b atitikimas.** E2 kodo kelias su 2021 testo metais atkūrė V6.5b (run `48500743738`) XGBoost prognozes. Sutapo pagrindinis modelis ir 11 ablacijų (float32 tapatumas; CSV įrašas – float32), konfigūracija ir iteracijos (132). Tai įrodo, kad E2 naudoja tą pačią registruotą procedūrą.
4. **Aplinka:**
   - Python 3.12.16;
   - numpy 2.5.3, pandas 3.1.2, scikit-learn 1.9.1, scipy 1.18.1, xgboost 3.4.1, lightgbm 4.7.0, catboost 1.2.10;
   - sėkla 0, 4 gijos;
   - pilnas `pip freeze` ir jo SHA – manifeste; mokymo ir užšaldymo aplinkos SHA sutampa.

## 5. H1 užantspaudavimas ir E1 failai

- Visos E2 komandos vykdytos `SealedReadGuard` viduje: užšaldymo žingsnis atvėrė 148 failus, **0 užantspauduotų**.
- H1 kohortų duomenys nemokyti, neskaičiuoti ir neatverti. H1 prognozių nėra.
- E1 registruoti failai nepakito:
  - `INVESTAI_H1_PREREGISTRATION_DRAFT.md`: `b7f6cbb6…`;
  - `v6/h1_stats.py`: `236f53ef…`.
- Patikrinta `sha_before.json` ir `sha_after.json` bei testais.

## 6. Testai

- `tests/test_v6_h1_e2.py`, 13 testų:
  - konstantos atitinka registraciją;
  - mokymo apimtis ≤ 2021;
  - ablacijos naudoja pirminio konfigūraciją;
  - deterministiškumas;
  - serializacijos atkuriamumas (visi formatai);
  - V6.5b kodo kelio atitikimas;
  - užšaldymo manifestas;
  - 2022+ eilutės atmetamos;
  - užantspauduoti keliai;
  - workflow įrašo tik `out_v6/h1_models`;
  - **užšaldyti E2 artefaktai nekeičiami** (manifesto ir visų failų SHA).
- Workflow'e prieš ir po E2: **325 passed**.
- Lokaliai su nauju nekeičiamumo testu: **326 passed**.

## 7. Ką E2 reiškia ir ko nereiškia

- E2 užfiksavo modelius **prieš** bet kokį H1 duomenų materializavimą. Nuo šiol H1 įvertinime galima naudoti tik šiuos failus, juos keisti negalima.
- E2 **nevertina** modelio kokybės H1 ir nieko nesako apie H1 rezultatus.
- Derinimo AUC (0,8285, 2021 kūrimo kohorta) – kūrimo rodiklis, ne validacija.

## 8. Nuokrypis: IPW prieinamumo modelio atkuriamumas

- **Kas įvyko.**
  - Prieš paleidimą kode užregistruota riba: dviejų kopijų prognozių |Δ| ≤ 1e-9 visiems modeliams.
  - IPW modelio kopija b skyrėsi nuo kopijos a iki 8,7e-5.
  - Todėl manifesto `replicates_all_ok` ir `all_ok` = **false**. Ribos nekeičiau, manifesto neperrašiau.
- **Diagnostika** (`v6/h1_e2_diag.py`, run `48591237544`, `out_v6/h1_e2_diag/ipw_repro_diag.json`). Užšaldyti failai nekeisti.
  - Hipotezė užrašyta prieš paleidimą: runnerių aparatinės įrangos skirtumai, kuriuos padidina liblinear sustabdymo tolerancija.
  - **4 papildomi nepriklausomi runneriai**, kiekviename po 2 mokymus (iš viso 8):

    | Patikra | Rezultatas |
    |---|---|
    | Dvi kopijos tame pačiame runneryje | Bitų tikslumu tapačios |
    | Šviežias mokymas prieš užšaldytą modelį | Δ = **0** visuose 4 runneriuose |
    | Užšaldyto failo perkrovimas | Prognozių SHA sutampa su manifestu |

  - **Iš viso 5 iš 6 nepriklausomų runnerių** (kopija a + 4 diagnostiniai) gavo bitų tikslumu tą patį modelį, kuris ir užšaldytas. Nukrypo tik kopija b.
  - Priežasties visiškai patvirtinti negalima: runneriai neatskleidžia CPU modelio. Labiausiai tikėtina – kitokia kopijos b runnerio aparatinė įranga. Tą patį rodo ir parsimoninio logit 4e-15 skirtumas toje pačioje kopijoje.
- **Poveikis.**
  - IPW – **tik papildoma jautrumo analizė** (preregistracija 5 ir 8 sk.). Sprendimo kriterijams C1–C6 ir F įtakos neturi.
  - H1 įvertinimui naudojamas **užšaldytas failas**, ne naujas mokymas. Užšaldytas failas atkuriamas.
  - Sprendimo modelių (XGBoost, ablacijų, parsimoninio logit) atkuriamumas – pilnas.
- **Mano rekomendacija:**
  - priimti užšaldytą IPW modelį su šiuo užfiksuotu nuokrypiu;
  - E4 ataskaitoje IPW rezultatus žymėti „su nuokrypiu (E2 atkuriamumas)“;
  - pirminiam rezultatui tai neturi įtakos.
- **Sprendimas – jūsų** (žr. 10 sk.).

## 9. Likusios rizikos

| Rizika | Valdymas |
|---|---|
| IPW atkuriamumas skirtinguose runneriuose (8 sk.) | Naudojamas tik užšaldytas failas; IPW – papildoma analizė |
| Pickle formatas (HGB, logit, IPW) priklauso nuo bibliotekų versijų | Versijos užfiksuotos; logit / IPW koeficientai ir parametrai dar ir JSON manifeste |
| `v62-panel` artefaktas galioja iki ~2027-01-05 | E3 reikia tos pačios lentelės 2021 kohortos atkuriamumui (|Δ| ≤ 1e-9) ir H1 požymiams. Po šios datos lentelę reikėtų atkurti (SHA turi sutapti) |
| Lieka R1–R10 iš preregistracijos (2 kohortos, D1, žinių lygmuo ir kt.) | Nepakito |

## 10. Kitas žingsnis (tik su jūsų sprendimu)

1. **IPW nuokrypis:** priimti užšaldytą modelį su nuokrypio žyma (rekomenduoju) arba nurodyti kitaip.
2. **E3** – H1 požymių ir būsenų materializavimas. Etiketės lieka užantspauduotos. **Nevykdyta; laukiu jūsų sprendimo.**
3. **E4** – draudžiama, kol nebus E3 ir atskiro patvirtinimo.

**STOP.**
