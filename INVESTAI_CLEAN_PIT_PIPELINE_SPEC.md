# INVESTAI – švaraus PIT duomenų kelio specifikacija (C4)

- **Data:** 2026-12-10.
- **Statusas:** specifikacija + neaktyvuojamas prototipas.
  - **Prototipas:** `v7_pit_clean/core.py` – naujas, anksčiau nenaudotas katalogas.
  - **Testai:** `tests/test_v7_pit_clean.py` – 13 testų.
- **Užšaldytas V3–V6 kodas nekeičiamas.** Prototipas jo neimportuoja; tai tikrina testas `test_prototype_independent_of_frozen_code`.
- **Ko nedaryta:** joks modelis nemokytas, H1 neliesta.

## 1. Kodėl reikia naujo kelio (įrodymai)

**Užšaldytas kelias turi tris to paties tipo klaidas.** Tikrinama, ar serija egzistuoja *bet kada*, o ne iki t:

| Požymis | Vieta | Rodiklis | Modelio požymis |
|---|---|---|---|
| `eq_issue_assets` (ir `eq_issue_mcap`) | `v4/features_v4.py` 126–127 | `T.get("eq_issue") is not None` | Taip (eq_issue_assets) |
| `n_quarters_hist` | `v6/features_v6.py` 96 | `if Q.get("rev")` | Taip |
| `acq_int` | `v4/features_v4.py` 101 | `if T.get("acq")` | Ne (žinoma nuo V5) |

**PIT tikrinimo metodas buvo aklas.**
- `truncate_facts` (`v5/run_stage2.py` 75–77) palieka tuščius sąrašus. Dėl to `is not None` lieka tiesa.
- Naujame kelyje tuščia serija = jokios serijos.
- Kiekviena PIT patikra vykdoma **dviem režimais** (2.4 sk.).

**Mastas – eilučių lygio įrodymai:** `out_audit/pit_rows/` (žr. `INVESTAI_PIT_CONTAMINATION_IMPACT_REPORT.md`).

## 2. Griežtas PIT kontraktas

### 2.1 Fakto tinkamumas datai t

Faktas f tinkamas t, jei:
- `f.filed ≤ t` – EDGAR oficiali pateikimo data. Pateikimai po 17:30 ET gauna kitos darbo dienos datą, todėl dienos tikslumo pakanka metų pabaigos kohortai;
- **ir** `f.end ≤ t`;
- **ir** vienetas atitinka požymio tipą (piniginiams – `USD`).

Atmestam faktui kilmėje įrašoma priežastis: `rejected:filed_after_t`, `rejected:period_after_t` arba `rejected:unit`.

### 2.2 Pataisymai (restatements)

- **Politika `latest`:** laikotarpiui (start, end) imama **vėliausia** versija su `filed ≤ t`. Tai „kas buvo žinoma t datai“.
- Užšaldytas V3 imdavo **anksčiausią** versiją (`v3/xbrl.py` 36, 58). Abi politikos PIT požiūriu teisingos, bet duoda skirtingas reikšmes.
- **C4 registracijoje** pasirinkimas turi būti užfiksuotas iš anksto. Rekomenduoju `latest` – ji atspindi informaciją t datai, bet niekada nenaudoja vėlesnių pataisymų (testas 05).

### 2.3 Sąvokų prioritetas

Kelios XBRL sąvokos tam pačiam dydžiui renkamos pagal fiksuotą prioritetų sąrašą (`EQ_ISSUE_CONCEPTS`). Tvarka nepriklauso nuo faktų eilės (testas 06).

### 2.4 PIT tikrinimas (privalomas kiekvienam paleidimui)

1. **Dvigubas skaičiavimas:** (a) visi faktai, tada filtras požymio viduje; (b) faktai iš anksto apkarpyti **griežtai** (filed ≤ t, tuščios serijos **pašalintos**). Visoms eilutėms (ne imčiai) reikalaujama tapatumo.
2. **Kilmės patikra:** kiekvienos galutinės reikšmės kilmėje nėra fakto su `filed > t` ir sprendimu `eligible`.
3. **Imtis – visos eilutės.** 400 eilučių imtis (V6.2) praleido 0,2 % atvejų – tikėtina 0,8 atvejo.

## 3. Trūkstamų duomenų kontraktas

Kiekvienas požymis turi nurodyti:

| Laukas | Reikšmė |
|---|---|
| `zero_means` | Ką reiškia 0 (pvz., „pateikta 0“) |
| `nan_means` | Ką reiškia NaN (pvz., „nėra fakto t datai“) |
| `not_applicable` | Kada požymis neapibrėžtas (pvz., turtas ≤ 0) |
| `no_history` | Kas grąžinama, kai iki t nėra jokių faktų – **visada NaN** |
| `imputation` | Ar leidžiama (numatyta – ne) |
| `availability_indicator` | Ar leidžiamas atskiras indikatorius `<požymis>__status` |

**Prototipo požymiai:**

| Požymis | 0 | NaN | Netaikoma | Imputacija |
|---|---|---|---|---|
| `n_quarters_hist` | Neįmanomas | Nėra pajamų faktų, žinomų t (`missing_no_facts`) | – | Ne |
| `eq_issue_assets` | Pateikta 0 metinė reikšmė | `missing_no_facts` (sąvoka iki t nepateikta) / `missing_no_period` (nėra šio laikotarpio) | Turtas ≤ 0 | Tik jautrumo variantas: 0, jei sąvoka pateikta **ankstesniame** laikotarpyje ir tas faktas pateiktas ≤ t (`imputed_zero_prior_reporting`) |

**Draudžiama:**
- 0 iš tuščios serijos;
- 0 dėl ateities fakto egzistavimo (testai 03, 11);
- `fillna(0)` požymių kelyje.

**Kiti užšaldyto kodo „trūksta → 0“ atvejai** (ne ateities informacija, bet semantikos klausimas; C4 turi juos apibrėžti iš naujo arba aiškiai patvirtinti):

| Požymis | Vieta | Elgsena |
|---|---|---|
| FCF | `v3/features.py` 138; `v4/features_v4.py` 94–95 | `capex or 0` |
| EBITDA | `v3/features.py` 145, 148 | `da or 0` |
| Grynoji skola, EV, investuotas kapitalas | `v3/features.py` 166–195 | `debt or 0`, `cash or 0` |
| `gm_up` | `v3/features.py` 221 | Pataisyta V6.2 lentelėje (`where(gm_stab.notna())`) |

## 4. Kilmės įrašas

Kiekvienam požymiui ir eilutei:
- CIK;
- t;
- `accn`;
- sąvoka;
- `filed`;
- `start`, `end`;
- vienetas;
- pradinė vertė;
- sprendimas (`eligible` / `rejected:<priežastis>`);
- galutinė reikšmė;
- statusas;
- transformacija.

**Prototipe:** `Result.lineage` (`v7_pit_clean/core.py` `lineage_rec`).

**Saugojimas:** didelių šaltinio failų nekopijuojama – saugomas `companyfacts.zip` SHA-256 ir atsisiuntimo data; kilmės lentelė – suspausta, tik naudoti faktai.

## 5. Įgyvendinimo planas (C4; tik su leidimu)

1. **Požymių inventorius:**
   - visi 115 modelio požymių priskiriami šaltiniui ir nepriklausomai perrašomi pagal 2–3 sk.;
   - prioritetas – požymiai, kuriems `out_audit/pit_rows` rado skirtumų, ir požymiai be dinaminio patikrinimo.
2. **Nauja lentelė iš vienos archyvuotos SEC versijos:**
   - bulk failų SHA ir pačių failų saugojimas;
   - A1 pamoka: tiek V6.2 versija, tiek naujesnė versija turėjo 8-K šaltinio klaidų.
3. **8-K – kanoninis šaltinis.** EDGAR full-index (forma, data) sutikrinimui; punktai – iš submissions.
   - **Išimtis:** 2012 Q2–Q4 `form.idx` SEC grąžina tuščius (`out_audit/k8_fullindex_dev_v2.json`) – reikia alternatyvaus šaltinio arba dokumentuotos išimties.
4. **Kiekvieno paleidimo PIT vartai (2.4 sk.).** Bet koks skirtumas → kritinis.

## 6. Rizikos ir apribojimai

- **Prototipo metinė reikšmė:** imama tik iš metinės trukmės faktų. Ketvirčių suma ir YTD skirtumai – neįgyvendinti. Reikia sprendimo prieš C4.
- **`n_quarters_hist` prototipe:** apibrėžta per pajamų faktų laikotarpių pabaigas (80–380 d.). Tai **nauja** požymio versija, ne užšaldyto atkūrimas – C4 požymių versija turi turėti naują ID.
- **Iki 2009 m.** XBRL faktų nėra – kūrimo kohortos 2012+ tai apeina, bet istorijos ilgio požymiai prasideda nuo ~2009.
