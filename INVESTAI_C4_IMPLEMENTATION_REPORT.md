# INVESTAI C4 – švaraus PIT požymių kelio įgyvendinimo ataskaita

- **Data:** 2026-12-10.
- **Šaka:** `investai-c4-impl` (iš `investai-c4-pit-audit`). `main` neliestas.
- **Apimtis:** įgyvendinimas, testai, dviguba PIT patikra, registracijos juodraštis. **Sustota prieš duomenų rinkinio kūrimą ir mokymą.**
- **Nevykdyta:**
  - mokymas;
  - prognozės;
  - H1;
  - E3 / E4;
  - rezultatų matai.

## 1. Architektūra (`v7_pit_clean/`, požymių versija `pit_clean_v1`)

| Sluoksnis | Failas | Ką daro |
|---|---|---|
| 1. PIT faktų sluoksnis | `asof.py` `asof_cf` | Kiekvienam (konceptas, vienetas, laikotarpis) – vėliausia versija su `filed ≤ t` ir `end ≤ t`. Leidžiami vienetai: us-gaap USD/shares, dei USD/shares/pure. Atmetimų priežastys: `rejected:filed_after_t`, `rejected:period_after_t`, `rejected:unit`, `rejected:invalid_period`, `rejected:unverified_source`. Kilmės įrašai |
| 1′. Nepriklausomas kelias B | `asof.py` `truncate_independent` | Ta pati taisyklė, bet pandas vektorizuota (rūšiavimas ir `drop_duplicates`). Kitas kodas – patikrai |
| 2. Serijos | `build.py` `series_t` | Užšaldytas `v3.xbrl.company_series` + V6.2 plėtiniai (F5, FV, F4M) **ta pačia tvarka**, bet iš jau PIT nukirstų faktų |
| 3. Valymas | `build.py` `strict_cleanup` | Tuščios serijos pašalinamos (užšaldytame kelyje tuščia TTM serija duodavo 0) |
| 4. Formulės | `build.py` `fact_features` | Užšaldytos V3 / V4 / V5 / V6 formulės su V6.2 pirmenybe ir V6.2 kaukėmis (`accel`, `gm_up`) |
| 5. Perrašymai | `build.py` | `eq_issue_assets`: nėra laikotarpio fakto ≤ t → NaN; tikras 0 lieka 0; variantas `__prior0`. `eq_issue_mcap` → NaN (rinkos duomenų nėra). `acq_int` → NaN, jei nėra laikotarpio fakto. Būsenos laukai |
| 6. Sąveikos | `build.py` `interactions` | Užšaldytos `FV.interactions` (NaN plinta) |
| 7. Įvykiai | `build.py` | 8-K – CIK nėra submissions šaltinyje → NaN (ne 0). NT – užšaldyta. FS&Notes – `conc_disclosed` (užšaldyta) + `conc_disclosed__nan_nodata` |
| Registras | `registry.py` → `feature_registry.json` | 115 požymių su apibrėžimu, formule, šaltiniu, XBRL konceptais, vienetu, laikotarpiu, pateikimo ir laikotarpio taisyklėmis, pataisymų, trūkumo, nulio ir „netaikoma“ semantika, priklausomybėmis, kilme, testais, statusu |
| Patikra | `verify.py` + `.github/workflows/c4_pit_verify.yml` | Kelias A ir kelias B visoms kūrimo eilutėms; V6.2 priskyrimo grandinė F0–F4; etikečių palyginimas; įvykiai |

**Kodėl pakartotinai naudojamas užšaldytas kodas** (CLAUDE.md: nedubliuoti):
- formulės ir serijų kūrėjas jau patikrinti V3–V6;
- PIT problema buvo **įvestyje** (faktų aibėje), ne formulėse.
- C4 keičia įvestį ir tik tas formules, kurių semantika klaidinga (5 sluoksnis).

Rinkos kapitalizacija (Yahoo) nenaudojama. Modelio požymių nepriklausomumas nuo `mcap` patikrintas dviem kontrolinėmis reikšmėmis (1e9 ir 3,7e7).

## 2. Registro būklė

| Statusas | Skaičius |
|---|---|
| IMPLEMENTED | 73 |
| IMPLEMENTED_DECISION_REQUIRED | 42 |
| BLOCKED | 0 |

**42 = 16 požymių su paveldėtu „trūksta → 0“ + 26 k8 požymiai (šaltinio tikslumas).** Smulkiau – `INVESTAI_C4_FEATURE_REGISTRY.md` 4 sk.

**Paveldėti „trūksta → 0“** (užšaldytas kodas, C4 jų dar nepakeitė, laukia savininko sprendimo):

| Taisyklė | Vieta | Paveikti požymiai |
|---|---|---|
| capex arba 0 | `v3/features.py` 138; `v4/features_v4.py` 94–95 | fcf_margin, fcf_margin_chg, burn_to_cash, fcf_conv, cash_runway_y, burn_x_low_runway, growth_x_profitable |
| D&A arba 0 | `v3/features.py` 145, 148 | netdebt_ebitda, ebitda_g, ebitda_margin_chg |
| sti arba 0 | `v3/features.py` 166; `v6/features_v6.py` 175 | quick_ratio, cash_runway_y |
| skolos dalių suma | `v3/features.py` 168–169, 177, 195 | debt_equity, no_debt, debt_due12_to_cash, netdebt_ebitda, roic |
| atsargos arba 0 | `v4/features_v4.py` 107 | quick_ratio |
| FS&Notes `no_data` → 0 | V6 FSN | conc_disclosed |

**Pataisyta formuluotė** (ankstesnė ataskaita buvo netiksli). 992 `eq_issue_assets` eilutės „trūksta → 0“ – tai ne „faktų niekada nebuvo“. Tai atvejai, kai **serijos raktas yra, bet TTM sąrašas tuščias**: faktai egzistuoja, tačiau TTM negalima išvesti (nėra metinio, YTD poros ar 4 ketvirčių).

## 3. Testai

- `tests/test_c4_pipeline.py` – 23 testai:
  - tinkamumas prieš / per / po t;
  - pataisymai;
  - atmetimai ir vienetai;
  - atsitiktinis A = B (60 atvejų);
  - SHA nepriklausomumas nuo tvarkos;
  - serijos ir kilmė;
  - tuščios serijos;
  - `eq` / `acq` / `nqh` semantika;
  - nepilnas šaltinis;
  - `mcap` nepriklausomumas;
  - k8, NT, FSN;
  - sąveikos;
  - registro pilnumas.
- `tests/test_v7_pit_clean.py` (13) – prototipas.
- Visas rinkinys ir užšaldytų SHA patikra – žr. `INVESTAI_C4_OWNER_HANDOFF.md`.

## 4. Patikros rezultatai

Paleidimas 48640633158 (pirmas, 48638797528, nutrūko dėl runner'io atminties; ištaisyta įkeliant po vieną įmonę). Smulkiau – `INVESTAI_C4_PIT_VERIFICATION_REPORT.md` ir `out_c4/pit_verification_summary.json`.

| Patikra | Rezultatas |
|---|---|
| Kelias A = kelias B | ✅ 115 požymių × 26 073 eilutės |
| Kilmė | ✅ 0 pažeidimų |
| Etiketės | 40 760 / 40 760 V6.3 sutampa |
| Visas testų rinkinys (Actions) | 381 passed |

**Nauja svarbi išvada:** V6.2 PIT nutekėjimas apima visus 79 faktų modelio požymius (62 426 langeliai), ne tik 2. Priežastis – užšaldyto TTM kūrėjo pateikimo datos priskyrimas (`mb_data.py` 115–122). C4 to išvengia, nes apkarpo žalius faktus prieš kūrimą.

## 5. Apribojimai

1. **Eilučių aibė** – V6.2. Jos sudarymas priklausė nuo Yahoo kainų (A1, paveldima). C4 to neištaiso.
2. **Archyvas nesukurtas** (`INVESTAI_C4_SOURCE_ARCHIVE_MANIFEST.md`). Patikra vykdyta su gyvais SEC failais, todėl rezultatai atkuriami tik turint tą patį parsiuntimą.
3. **Paveldėti „trūksta → 0“** (2 sk.) – sprendimas reikalingas.
4. **8-K:** 2012 m. – nepatikrinama kanoniniu indeksu; 2013–2021 m. – 0,54 % neatitikimas.
5. **Faktų kūrėjas** imdavo ankstyviausią versiją ir bet kurį vienetą. C4 – vėliausią ≤ t ir tik leidžiamus vienetus. Tai **numatytas formulės skirtumas**, ne klaida (savininko sprendimas Nr. 1).

## 6. Šalutinės užduotys (H)

### 6.1. D1 rankinės peržiūros lapas

**Failas:** `out_c4/d1_manual_review_worksheet.csv` – 74 eilutės.

| Grupė | Eilučių |
|---|---|
| Tik MEDIUM atitikimas | 35 |
| MEDIUM ir galimai aktyvi | 22 |
| Tik galimai aktyvi („išėjimas“, bet tikėtina vis dar listinguojama) | 17 |
| **Iš viso** | **74** (57 MEDIUM + 39 galimai klaidingi išėjimai, 22 persidengia) |

- Originalūs laukai nepakeisti.
- Tušti peržiūros stulpeliai: `reviewer`, `review_date`, `chosen_common_ticker`, `exit_confirmed`, `corrected_exit_type`, `evidence_url`, `notes`.
- Pildo žmogus. Rezultatai **nekeičia** užšaldytų D1 / V6 artefaktų – tik nauja versija po patvirtinimo.

### 6.2. Cloudflare Worker peržiūros kontrolinis sąrašas

Worker'io kodo repo nėra, todėl tikrinama Cloudflare skydelyje (savininkas). Nieko nekeista.

| # | Patikra | Tikėtinas atsakymas | Rizika, jei ne |
|---|---|---|---|
| 1 | Kurie maršrutai (route) ir endpoint'ai vieši? Ar `/token` (svetainės „Fomo“) pasiekiamas be rakto? | Tik būtini, su autentifikacija | Anthropic kaštų išnaudojimas |
| 2 | Užklausų ribojimas pagal IP ir pagal raktą (Rate Limiting rules / WAF) | Įjungtas | Kaštai, DoS |
| 3 | Dienos / mėnesio Anthropic biudžetas ir griežta riba worker'yje | Yra | Neribotos išlaidos |
| 4 | Paslaptys – tik `wrangler secret` / Secrets, ne `vars` ar kode | Taip | Rakto nutekėjimas |
| 5 | Ar worker'is tikrina `--keyhash` reikšmę, kuri spausdinama į viešus Actions žurnalus (`run.py` 291–294)? | Ne, arba pakeisti | Autentifikacijos patikros reikšmė viešame žurnale |
| 6 | Atskiras worker'io raktas nuo Telegram tokeno; rotacijos planas (pvz., 90 d.) | Taip | Vieno rakto kompromitacija paveikia viską |
| 7 | CORS – tik svetainės domenas | Taip | Svetimi puslapiai naudoja API |
| 8 | Žurnalai (`console.log`, Logpush) be asmens duomenų ir be raktų | Taip | Duomenų nutekėjimas |
| 9 | Klaidų atsakymai neatskleidžia vidinių detalių ar raktų | Taip | Informacijos nutekėjimas |
| 10 | Svetainės prieiga – individualūs prisijungimai (Cloudflare Access) vietoje bendro slaptažodžio | Prieš viešą paleidimą | Bendras slaptažodis |
| 11 | Workers Analytics: neįprastas užklausų kiekis per pastarąsias 30 d. | Nėra | Jau vykstantis išnaudojimas |
| 12 | Kas turi Cloudflare paskyros prieigą; ar įjungtas 2FA | Tik savininkas; 2FA | Paskyros perėmimas |

Ankstesnis saugumo auditas: paslapčių git istorijoje nerasta (`INVESTAI_SECURITY_REMEDIATION_PLAN.md`).


## 7. Atnaujinimai po savininko sprendimų

| Data | Versija | Pakeitimas | Dokumentai |
|---|---|---|---|
| 2026-12-11 | `pit_clean_v2` | S2–S5: griežta semantika (A) pagrindinė 16 požymių; užšaldyta – `__v62sem`; rinkinio komanda, mokymo adapteris (S13, S9) | `INVESTAI_C4_STAGE1_REPORT.md`, `INVESTAI_C4_OWNER_DECISIONS.md` |
| 2026-12-11 | `pit_clean_v3` | **S2 variantas B (savininko pasirinkta pagrindinė)** šešiems sudėtiniams požymiams (`roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y`). Griežta A – `__strictA`, V6.2 – `__v62sem` (jautrumo). Kiti požymiai nekeisti | `INVESTAI_C4_S2B_SEMANTICS.md`, `INVESTAI_C4_S2B_COVERAGE_REPORT.md`, `INVESTAI_C4_S2B_REPORT.md` |

**Architektūros papildymas (v3):** `v7_pit_clean/semantics_b.py`:
- komponentų būsenos ir priežastys;
- įrodymų įrašas kiekvienam išvestam 0;
- du nepriklausomi įrodymų keliai.

`fact_features(..., evidence=...)`: be įrodymų šeši B požymiai – NaN (ne 0). Režimas `semantics="A"` atkuria v2 regresijos patikrai.
