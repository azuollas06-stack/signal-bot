# INVESTAI H1 – išankstinės registracijos JUODRAŠTIS (nevykdomas)

- **Data:** 2026-12-10.
- **Statusas: JUODRAŠTIS.** Galioja tik tada, kai savininkas patvirtina galutinę versiją ir ji įrašoma į git (commit su laiko žyma) **prieš** bet kokį H1 duomenų materializavimą. Iki tol niekas nevykdoma.
- **Susiję dokumentai:**
  - pasirengimo auditas – `INVESTAI_H1_VALIDATION_READINESS.md`;
  - audito JSON – `out_v6/h1_readiness/h1_readiness_audit.json`.
- **Žymėjimas.** **[SPRENDIMAS Sx]** – punktai, kuriems reikia savininko pasirinkimo (sąrašas – 15 skyriuje).

## 1. Paskirtis ir klasifikacija

- **H1 apima tik dvi kohortas:** 2023-12-31 ir 2024-12-31.
- **Tai RIBOTA IŠORINĖ LAIKO VALIDACIJA, ne pilnas statistinis patvirtinimas.**
  - Du metai **neatitinka** V6.4 reikalavimo turėti ≥ 4 tinkamus testo metus.
  - Joks H1 rezultatas nebus vadinamas pilnu patvirtinimu pagal V6.4 kriterijus.
- **H1 negali įrodyti modelio veikimo visoje rinkoje**, kol neišspręsti:
  - etikečių trūkumas;
  - atrankos šališkumas (D1 neišspręstas; `acquired_unknown`).
- Rezultatai galios tik **turimų (`complete`) etikečių imčiai**.
- **Verslo augimas ≠ akcijų grąža.**
  - Tikslas `hg_biz_g12_v1` – **įmonės pajamų augimas ≥ 25 % per 12 mėn.** (verslo rezultatas).
  - H1 neskaičiuoja ir neteigia nieko apie akcijų grąžą, portfelius, reitingus ar signalus.
  - Kainų tikslai (`ret_rel_*`, `top_q_*`, `mdd50_*` ir kt.) į H1 neįtraukti ir lieka užantspauduoti.

## 2. Apimtis

- **Tikslas:** tik `hg_biz_g12_v1` – vienintelis V6.5b ACCEPTED tikslas.
- **`qv_q12_v1`:** H1 nevertinamas – V6.5b NOT PROVEN. Jo H1 etiketės lieka užantspauduotos būsimai naujai QV registracijai. **[SPRENDIMAS S1]** Alternatyva – tik aprašomasis vertinimas pagal originalius V6.5b kriterijus (tada H1 nebetinka naujai QV registracijai).
- **36 / 60 mėn. tikslai:** nesubrendę (žinomi tik 2027–2030 m.) – neįtraukiami.
- **Kohorta 2022:** buvęs V2 holdout. Nenaudojama nei mokymui, nei testui (išskyrus [SPRENDIMAS S2] variantą B).

## 3. Užšaldyti artefaktai (SHA-256, užfiksuota 2026-12-10)

| Artefaktas | SHA-256 |
|---|---|
| Požymių rinkinys (kanoninis ID) | `b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c` |
| `out_v6/stage2/feature_set_v6.json` (failo baitai) | `885181319961a98d820d743bebdbc6d06e5deb6fd737582edc9e250df7cc5fe3` |
| `out_v6/stage2/feature_registry_v6.json` | `e4cdae4054e3898a3a6e447362cfe91b54373eabb0f88304a84f73a246320438` |
| V6.3 tikslai (kūrimo) | `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd` |
| V6.4 būsenos | `cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9` |
| V6.2 lentelė `v62-panel` | `133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9` |
| `v6/targets_v6.py` (tikslų apibrėžimas) | `4bdfe764808ff47018a54416d23e8d950a2e3b351174c723de933fb6c100329e` |
| `v6/features_v6.py` | `9701cf22dbe886e3caf4edb133620c561ac05e25f01f6e4e4d9418ae2caece9b` |
| `v6/formulas.py` | `330e96a6758e2de9def6318adc5b67571e468a333e97c26a051bcd5a9967e300` |
| `v6/embargo_v64.json` | `a6f7b573852563e698d02da0edf1bf1c5877e07b6d1462afb2aae6c1c9c24a00` |
| `v6/experiments_v65b.py` (V6.5b, commit `184a507`) | `4aa1c7e6eb372b0e8af6c4ccde7c21861697b801ecb4bf2ac150e448aa4bc8d8` |
| `INVESTAI_V65B_PREREGISTRATION.md` | `06b7698b022b71fcc276a339f64876466787d0f44765202c9048636e6c09ef61` |
| `out_v6/stage5b/results_v65b.json` | `7826c1298386ce52cd7933fb94735c1de4c94f1666c38f9042180d44a52771e7` |

Joks iš šių artefaktų nekeičiamas. Pakeitimas reiškia naują versiją ir naują registraciją.

## 4. Užšaldyta modelio specifikacija

**Algoritmai:**
- 4 V6.5b ACCEPTED algoritmai: HGB, XGBoost, LightGBM, CatBoost.
- **Pirminis – XGBoost.** Taisyklė iš kūrimo duomenų: didžiausias V6.5b ΔAUC prieš stipriausią etaloną (0,1045; HGB 0,1037, LightGBM 0,1010, CatBoost 0,1001).
- Kiti trys – antriniai, aprašomieji.

**Mokymo parametrai:** tinkleliai, ankstyvas sustabdymas (2 000 / 100, logloss), sėkla 0, 4 gijos ir bibliotekų versijos – kaip V6.5b (`env_v65b.json`).
- Požymiai – `fund_v6_tree` (115), be pakeitimų.
- Visiškai tušti mokymo stulpeliai praleidžiami (V6.5a v2 apsauga, kaip V6.5b).

**Mokymo procedūra – V6.5b procedūra, pritaikyta testo metams Y = 2023:**
- mokymas – visos `complete` kohortos ≤ 2021;
- vidinė validacija – kohorta 2021, vidinis mokymas ≤ 2019;
- konfigūracija pagal vidinės validacijos AUC;
- galutinis modelis permokomas ≤ 2021 su rastu iteracijų skaičiumi.

**[SPRENDIMAS S2] 2024 kohortai:**
- **A (siūloma):** tas pats ≤ 2021 modelis abiem kohortoms. Tarpas 2024 m. – 3 metai, embargo nemažinamas. Nereikia 2022 kohortos, ir vienas modelis užšaldomas prieš bet kokius H1 duomenis. Tai nuokrypis nuo V6.5b „mokyti ≤ Y − 2“ taisyklės, bet tik konservatyvia kryptimi.
- **B:** tiksli V6.5b taisyklė – 2024 kohortai modelis mokomas ≤ 2022. Reikia materializuoti 2022 kohortos požymius ir etiketes (buvęs V2 holdout) – tam reikia atskiro leidimo.

**Užšaldymas (etapas E2):** visi modeliai – 4 algoritmai, pirminio algoritmo AB-1 ablacijų modeliai ir parsimoninis logit etalonas – apmokomi **tik kūrimo duomenimis**.
- Išsaugomi su SHA-256, konfigūracijomis ir požymių sąrašais.
- Įrašomi į git **prieš** H1 požymių materializavimą (E3).
- Po E2 modeliai nebekeičiami.

## 5. H1 duomenų materializavimas (etapas E3) – PIT ir dviejų žingsnių atvėrimas

1. **Požymiai.** Naujas paleidimo failas (nauja versija) kviečia tas pačias V6.2 funkcijas tik su kohortomis 2023-12-31 ir 2024-12-31.
   - **Atkuriamumo vartai:** tuo pačiu kodu perskaičiuota 2021 kohorta turi sutapti su užšaldyta V6.2 lentele (visi `fund_v6_tree` požymiai, |Δ| ≤ 1e-9; NaN pozicijos identiškos). Kitaip – INSUFFICIENT EVIDENCE (techninė).
   - **PIT patikros** kaip V6.2: `filed ≤ t`, anksčiausia versija, nėra ateities datų.
2. **Būsenos ir etiketės** skaičiuojamos užšaldytu `targets_v6.py`.
   - **Etikečių reikšmės** rašomos tik į užantspauduotą vietą (`out_v6/h1/sealed/`, už repo ribų – trumpalaikis artefaktas). Jos niekur nespausdinamos.
   - **Viešinama tik:** SHA-256, eilučių ir būsenų skaičiai, etikečių prieinamumas pagal dydį, sektorių ir išėjimo tipą.
   - **Teigiamų skaičius iki E4 neviešinamas.** Kodas tik patikrina pakankamumo slenkstį (≥ 30 teigiamų ir ≥ 30 neigiamų) ir praneša TAIP / NE.
3. **Požymių poslinkio ataskaita** (PSI ir aprėptis, H1 prieš 2021) – be rezultatų.
4. **Ar viskas tvarkinga** – savininkas patvirtina atskirai prieš E4.

## 6. Etikečių trūkumas ir išimtys

- **Pagrindinis vertinimas** – tik `complete` etiketės.
- **`acquired_unknown` = 0 ir = 1 ribos** – kaip V6.5b C5.
- **Kitos būsenos** (`exit_in_window`, `data_missing`, `base_stale` ir kt.) – kaip V6.3 / V6.4. Etiketė neprisigalvojama, trūkstama ≠ 0.
- **Prieinamumo mechanizmas** – kaip V6.5b 9 skyriuje (modelio balo AUC prieš avail / exit / acq / data).
- **IPW** – tik papildoma jautrumo analizė, kaip V6.5b: svoriai iš ≤ 2021 kohortų, apkarpymai (clipping), ESS, neidentifikuojamumo įspėjimas.
- **Kainų pogrupis** (`priced`) remiasi Yahoo (licencija PERSONAL_USE, vidiniams tyrimams REQUIRES_REVIEW). **[SPRENDIMAS S4]** Įtraukti tik gavus savininko patvirtinimą; kitaip pogrupis praleidžiamas ir tai pažymima.

## 7. Etalonai (V6.5b A šeima, nekeičiama)

| Etalonas | Pastaba |
|---|---|
| `last_growth` | Pirminis |
| `accel` | – |
| Dydis (`log_public_float`) | – |
| Parsimoninis logit (7 požymiai) | Apmokytas ≤ 2021 ir užšaldytas E2 etape |
| Atsitiktinis | Analitinis |

- **Ženklai** parenkami mokymo (≤ 2021) duomenyse.
- **Stipriausias etalonas fiksuotas iš kūrimo duomenų – parsimoninis logit** (V6.5b, visos metrikos). H1 duomenyse jis iš naujo **neparenkamas**. Kuris etalonas stipriausias H1, pateikiama tik aprašomai.

## 8. Metrikos

**Kiekvienai kohortai atskirai:**
- n, teigiamų skaičius, dažnis;
- AUC, PR-AUC;
- Precision@top 10 %, Precision@top 25;
- ΔAUC, ΔPR-AUC, ΔP@10 %, ΔP@25 prieš etalonus.

**Papildomai:**
- abiejų kohortų **bendras** AUC – tik aprašomasis;
- metų vidurkis (dviejų reikšmių) – pateikiamas, bet **sprendimas priimamas kiekvienai kohortai atskirai**.

## 9. Neapibrėžtis ir daugkartiniai testai

- **95 % PI** – įmonių bootstrap kiekvienos kohortos viduje: B = 10 000, procentilių intervalas, fiksuota sėkla.
- **Ką PI rodo.** Jis atspindi tik įmonių imties svyravimą tos kohortos viduje, **ne** metų ar režimų neapibrėžtį. Su dviem metais pastarosios įvertinti neįmanoma.
- **Kas nenaudojama.** Blokinis bootstrap pagal metus ir metinis t testas su 2 metais (df = 1) **nenaudojami kaip įrodymas**. **[SPRENDIMAS S3]** Tai būtinas nuokrypis nuo V6.5b, kur Holm korekcija taikyta metinio t testo p reikšmėms.
- **p reikšmė** – vienpusė bootstrap p = (1 + #{Δ*_b ≤ 0}) / (B + 1).
  - Mažiausia galima p ≈ 1e-4.
  - Holm slenkstis, kai m = 38, ≈ 0,0013. Skiriamosios gebos problemos (kaip V6.5b su B = 2 000) nėra.
- **Holm šeima (α = 0,05; m = 38):**
  - pirminis modelis × {stipriausias, pirminis etalonas} × {ΔAUC, ΔPR-AUC} × 2 kohortos = 16 hipotezių;
  - 11 AB-1 ablacijų (10 registro grupių + „nauji V6“, kaip V6.5b) × 2 kohortos = 22 hipotezės (žr. C6).

  Antriniai algoritmai į šeimą neįtraukiami – aprašomieji.
- **Galia (aproksimacija, Hanley–McNeil).** Esant ~2 000 `complete` eilučių ir ~300 teigiamų kohortoje, AUC standartinė paklaida ≈ 0,015.
  - V6.5b dydžio skirtumas (+0,10) būtų aptinkamas.
  - +0,02 skirtumas patikimai aptinkamas nebūtų.

  Teigiamų skaičius H1 dar nežinomas.

## 10. Sprendimo taisyklės (apibrėžtos iš anksto)

**INSUFFICIENT EVIDENCE**, jei tenkinama bent viena sąlyga:
1. Kurioje nors kohortoje < 30 teigiamų arba < 30 neigiamų `complete` etikečių.
2. Etikečių prieinamumas kurioje nors kohortoje < 70 % tinkamų eilučių (kūrimo duomenyse – 92,2 %).
3. Nepraėjo atkuriamumo ar PIT vartai (5 skyrius).
4. Modeliai nebuvo užšaldyti ir įrašyti į git prieš H1 materializavimą.
5. `acquired_unknown` ribos keičia C1 išvadą ar Δ ženklą.

**ACCEPTED (ribota išorinė laiko validacija)** – tik jei nėra INSUFFICIENT EVIDENCE ir pirminis modelis **abiejose kohortose** atitinka visus punktus:

| Kriterijus | Reikalavimas |
|---|---|
| **C1** | ΔAUC ir ΔPR-AUC prieš parsimoninį logit **ir** prieš `last_growth`: PI apatinė riba > 0 ir Holm atmeta |
| **C2** | P@10 % ≥ parsimoninio logit P@10 % + 0,03 ir P@25 ≥ parsimoninio logit P@25 + 0,03 (nekeista nuo V6.5b) |
| **C3** | V6.5b C3 patikros (≥ 70 % metų, be 2020–21, režimai) su 2 metais netaikomos. Jas pakeičia reikalavimas, kad kiekviena kohorta praeitų atskirai |
| **C4** | Pogrupiai: PF kvintiliai, sektorius, istorijos ilgis ir (jei S4) kainų buvimas. Nė viename pakankamame (≥ 30 teigiamų kohortoje) ΔAUC PI viršutinė riba < 0; ne „pranašumas tik su kainomis“ |
| **C5** | `acquired_unknown` = 0 / 1 ribos nekeičia išvados ir ženklo |
| **C6** | Pašalinus bet kurią AB-1 grupę (pirminio modelio ablacijų modeliai, užšaldyti E2), ΔAUC prieš parsimoninį logit: PI > 0 ir Holm atmeta |
| **C7** | Netaikoma – tik rangai |
| **F** | ΔAUC prieš parsimoninį logit ≥ 0,02 kiekvienoje kohortoje |

**NOT PROVEN** – nėra INSUFFICIENT EVIDENCE, bet bent vienas ACCEPTED kriterijus neįvykdytas.

**Net ACCEPTED atveju formuluotė privaloma:** „ribota išorinė laiko validacija (2 kohortos) turimų etikečių imtyje; ne pilnas patvirtinimas pagal V6.4; ne visos rinkos įrodymas; ne akcijų grąžos prognozė“.

## 11. Jautrumo analizės (sprendimų nekeičia)

1. **Įmonių atskyrimas.** H1 įmonės, kurių nebuvo kūrimo mokyme (2012–2021) – tie patys rodikliai.
2. **Antriniai algoritmai.**
3. **Bendras AUC.**
4. **IPW.**
5. **Etikečių prieinamumo mechanizmas.**
6. **Požymių poslinkis.**
7. **Stipriausias etalonas H1** (aprašomai).

## 12. Vykdymo taisyklės

- **E4 vykdomas vieną kartą.** Rezultatai įrašomi į papildomą žurnalą ir niekada nenaudojami modeliams, požymiams, tikslams ar kriterijams keisti.
- **Pakartojimas** – tik dėl techninės klaidos: tas pats kodas ir sėklos, priežastis dokumentuojama, pirmas bandymas išsaugomas.
- **Bet koks nukrypimas** nuo šios registracijos aprašomas ataskaitoje kaip nuokrypis. Rezultatas tuomet žymimas „su nuokrypiu“, o ne ACCEPTED.

## 13. Žinomi apribojimai (iš audito)

- **Žinių lygmeniu H1 nėra aklas:**
  - autoriaus (Claude) žinios apie 2023–2026 m. rinką;
  - V3 / V4 retrospektyvūs H1 snapshot'ai (užantspauduoti, nenaudojami);
  - AI ataskaitos su po 2023 m. faktais 5 įmonėms;
  - produkcinis botas.
- **Duomenų lygmeniu – dalinis persidengimas.** Kūrimo kohortų 2019–2021 36 / 60 mėn. etiketės ir išėjimo būsenos apima 2024–2025 m. Modelių atrankai g12 jos nenaudotos.
- **Įmonių pasikartojimas.** Dalis H1 įmonių yra kūrimo mokyme (V6.5b, atskyrus įmones, pokytis −0,015…−0,024 AUC punkto).

## 14. Etapai

| Etapas | Veiksmas | Patvirtinimas |
|---|---|---|
| E1 | Ši registracija – galutinė versija, commit su laiko žyma | Savininkas |
| E2 | Modelių užšaldymas (mokymas tik 2012–2021) | Savininkas |
| E3 | H1 požymiai ir būsenos; etiketės – užantspauduotos | Savininkas |
| E4 | Vienkartinis H1 atvėrimas ir vertinimas | Savininkas |

## 15. Savininko sprendimai, reikalingi prieš E1

- **S1.** `qv_q12_v1` – neįtraukti (siūloma) ar tik aprašomasis vertinimas?
- **S2.** 2024 kohortos modelis: A – vienas ≤ 2021 modelis (siūloma) ar B – ≤ 2022 (reikia 2022 kohortos)?
- **S3.** Neapibrėžtis ir Holm korekcija: įmonių bootstrap kiekvienoje kohortoje (B = 10 000) vietoj metinio t testo – būtinas nuokrypis nuo V6.5b, nes yra tik 2 metai.
- **S4.** Ar leisti Yahoo pagrįstą kainų pogrupį?
- **S5.** INSUFFICIENT EVIDENCE slenksčiai: ≥ 30 teigiamų / neigiamų ir ≥ 70 % prieinamumo kiekvienoje kohortoje.
- **S6.** Pirminis algoritmas – XGBoost (pagal kūrimo taisyklę).
