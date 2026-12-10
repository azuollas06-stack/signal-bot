# INVESTAI C4 – išankstinės registracijos JUODRAŠTIS (PIT-švarus požymių rinkinys)

- **Data:** 2026-12-10.
- **Statusas: JUODRAŠTIS. Nepatvirtinta.**
  - Jokio modelio mokymo, duomenų lentelės kūrimo ar H1 naudojimo iki savininko patvirtinimo ir registracijos su laiko žyma.
- **Pagrindas:**
  - V6.4 / V6.5b standartai (`INVESTAI_V65B_PREREGISTRATION.md`);
  - H1 E1 registracija (`INVESTAI_H1_PREREGISTRATION_DRAFT.md` v4).
- **Principas:** kriterijai **ne silpnesni** nei V6.5b ir H1. Kur keičiama – nurodoma priežastis.

## 1. Tyrimo klausimas

Ar griežtai PIT-švari INVESTAI požymių versija turi prognostinės vertės, palyginti su paprastais etalonais?

**Neigiamas atsakymas yra priimtinas rezultatas.** Ankstesnių rezultatų išsaugoti nesiekiama.

## 2. Ryšys su E1 / E2 / H1 (privaloma)

- **E1 / E2 lieka užšaldyti ir nekeičiami.** Jų rezultatai, jei bus vertinami, žymimi „su žinomu PIT nutekėjimu (`eq_issue_assets`, `n_quarters_hist`)“.
- **C4 nėra E2 pataisa.** Tai naujas tyrimas su nauju požymių versijos ID.
- **H1 naudojimas C4:**
  - H1 (2023, 2024) **nenaudojamas** požymiams, ribose ar hiperparametrams derinti;
  - H1 rezultatų C4 nemato;
  - jei H1 vėliau būtų naudojamas C4 išorinei validacijai, tam reikia **atskiros** registracijos prieš bet kokį H1 atvėrimą.
- **Nepriklausomumo ribojimas (privalomas teiginys):** autorius jau matė V6.5b kūrimo rezultatus su ta pačia kohortų imtimi. C4 kūrimo rezultatai **nėra nepriklausomas patvirtinimas** – tik švaresnis to paties klausimo pakartojimas. Nepriklausomas patvirtinimas – tik perspektyvinis (V7.1) arba neatvertas H1 su atskira registracija.

## 3. Duomenys ir versijos

| Elementas | Apibrėžimas |
|---|---|
| Duomenų versija | Vienas SEC bulk rinkinys (`companyfacts.zip`, `submissions.zip`) + FS&Notes; SHA-256 ir failai archyvuojami (vieta – savininko sprendimas) |
| Požymių versija | `pit_clean_v1` – kiekvienas požymis pagal `INVESTAI_CLEAN_PIT_PIPELINE_SPEC.md` 2–4 sk.; sąrašas ir SHA užfiksuojami prieš mokymą |
| Požymių aibė | Tie patys konceptai kaip `fund_v6_tree` (115), perrašyti švariai. Nauji požymiai **neįtraukiami** (kad nebūtų paieškos pagal rezultatus). `eq_issue_assets` ir `n_quarters_hist` – švarios versijos |
| Stebėjimo datos | Metų pabaigos 2012-12-31 … 2021-12-31 (kūrimas). 2022 nenaudojama. 2023–2024 – H1, uždara |
| Kainos | Tik eilučių atrankai, kaip V6.2 (Yahoo). **A1 pamoka:** Yahoo praradimai registruojami, eilutės nedingsta tyliai |

## 4. Tikslai (šeimos atskiros; vienos neišvedamos iš kitos)

| Šeima | Tikslas | Statusas C4 |
|---|---|---|
| Verslo augimas | `hg_biz_g12_v1` (TTM pajamos t + 12 / t ≥ 1,25) | Pirminis |
| Verslo kokybė | `qv_q12_v1` | Antrinis (V6.5b – nepatvirtinta; P@25 lubos) |
| Verslo blogėjimas | `qv_deterioration36_v1` | Tik aprašomasis (36 mėn. langas – mažiau kohortų) |
| Akcijų grąža | – | **Nevykdoma**, kol D1 vartai nepraeiti (`INVESTAI_D1_VENDOR_SCORECARD.md`) |

**Etiketės** – užšaldytas `v6/targets_v6.py` (V6.3); jose PIT problemų nerasta.

**Išimtis:** jei C4 etiketes perskaičiuoja iš naujos duomenų versijos, perskaičiavimas registruojamas, o skirtumai su V6.3 ataskaitoje pateikiami **prieš** mokymą.

## 5. Padalijimai ir derinimas (kaip V6.5b – nekeičiama)

| Elementas | Taisyklė |
|---|---|
| Walk-forward | Testo metai 2015–2021 (2014 – tik jei mokymui pakanka duomenų) |
| Embargo | Horizontas + 1 m. (g12: E = 2); nemažinama |
| Valymas (purging) | Mokymo etiketės žinomos ir langai baigti iki testo datos (`v6/validation_v64.split`) |
| Vidinė validacija | Paskutinė mokymo kohorta (Y − E); vidinis mokymas ≤ Y − 2E |
| Modelių šeimos | logit, RF, HGB, XGBoost, LightGBM, CatBoost; **pirminis – XGBoost** (kaip S6) |
| Hiperparametrai | V6.5b tinkleliai (`v6/experiments_v65b.GRIDS`), ankstyvas sustabdymas ≤ 2 000 / kantrybė 100, AUC vidinėje validacijoje |
| Sėklos / gijos | 0 / 4; dvi nepriklausomos kopijos (E2 pamoka) |
| Trūkstami duomenys | Medžiai – NaN be imputacijos; logit – V6.1 (winsorizavimas, mediana, leidžiami indikatoriai) |
| Ablacijos | AB-1 grupės (11) |

## 6. Etalonai

**Augimas:**
- `last_growth` (pirminis);
- `accel`;
- `size`;
- parsimoninis logit (7 požymiai, L2, C = 0,1);
- atsitiktinis.

**Kokybė:**
- `quality_rule`;
- `fcf_margin_rule`;
- Piotroski (7 iš 9 komponentų – dokumentuota aproksimacija);
- parsimoninis logit;
- atsitiktinis.

**Ženklai** parenkami tik iš mokymo duomenų.

## 7. Statistika ir priėmimas (ne silpniau nei V6.5b)

| Elementas | Taisyklė |
|---|---|
| Pirminis matas | Metų vidurkio AUC prieš stipriausią etaloną |
| Neapibrėžtis | Kohortų blokinis bootstrap (2 000); įmonių klasterių jautrumas |
| Daugkartiniai testai | Holm per iš anksto užregistruotą šeimą (vienpusis t-testas pagal metus – V6.5b A variantas); BH – papildomai |
| Kriterijai | Tie patys kaip V6.5b: C1 (rangavimas), C2 (P@10 % ir P@25 ≥ etalonas + 0,03), C3 (stabilumas, ≥ 70 % metų), C4 (pogrupiai), C5 (ribos), C6 (ablacijos), C7 (kalibracija), F (ΔAUC ≥ 0,02) |
| Imties dydis | Testo metai: ≥ 30 teig.; vertinti ≥ 4 metus |
| Nesėkmės sąlygos | Bet kuris kriterijus nepraeina → **PREDICTIVE VALUE NOT PROVEN**; INSUFFICIENT EVIDENCE – kaip V6.4 |
| PIT vartai | Prieš mokymą: dvigubas PIT skaičiavimas **visoms** eilutėms be skirtumų; kilmės patikra. Nepraeina → mokymas nevykdomas |
| Išlikimo kontrolė | `acquired_unknown` 0 / 1 ribos (C5); IPW – tik papildomai; prieinamumo ataskaita pagal dydį, sektorių, išėjimo tipą |
| Ataskaita | Privalomas palyginimas su V6.5b (tie patys metai). Bet koks kritimas pateikiamas be interpretacinio švelninimo. Trys validumo tipai atskirai: statistinis / duomenų vientisumas / investicinė reikšmė |

**Kodėl kriterijai nekeičiami:**
- PIT pataisa nekeičia klausimo, todėl V6.5b kriterijai lieka tinkami.
- `qv_q12` P@25 lubų problema (V6.5b) **nesprendžiama** keičiant ribas po fakto. Jei savininkas norės kitokio kokybės kriterijaus, jis registruojamas prieš mokymą su pagrindimu.

## 8. Vykdymo tvarka (kiekvienas žingsnis – atskiras leidimas)

1. Patvirtinti šį juodraštį → registracija su laiko žyma.
2. Įgyvendinti `pit_clean_v1` požymius ir testus (specifikacija).
3. Sukurti C4 lentelę iš archyvuotos SEC versijos; PIT vartai.
4. Mokymas ir kūrimo vertinimas pagal 5–7 sk.
5. Ataskaita. Jokio derinimo po rezultatų.

## 9. Atviri klausimai savininkui (prieš registraciją)

1. Pataisymų politika: `latest` (rekomenduoju) ar `first`.
2. `eq_issue_assets` imputacija: pagrindiniame variante NaN (rekomenduoju); imputuotas 0 (tik iš ankstesnių faktų ≤ t) – jautrumui.
3. Ar C4 etiketės imamos iš V6.3 (užšaldytos) ar perskaičiuojamos iš naujos versijos (rekomenduoju V6.3 + skirtumų ataskaita).
4. Kada ir ar iš viso H1 bus naudojamas C4 išorinei validacijai (atskira registracija).
5. Bulk failų archyvavimo vieta.
