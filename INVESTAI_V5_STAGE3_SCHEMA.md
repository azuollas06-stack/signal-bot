# InvestAI V5 – 3 etapas: tyrimo ataskaitos schema (`v5-research-1.0`)

Kodas: `v5/research/schema.py` (`validate_report`, `parse_report`, `claim_problems`). Ataskaita, kuri netenkina schemos, neužšaldoma.

## Viršutinis lygis

| Laukas | Tipas | Paskirtis |
|---|---|---|
| `meta` | objektas | tapatybė ir kilmė (žr. žemiau) |
| `sections` | objektas | lygiai 12 raktų `A`–`L`: `title`, `status`, `claim_ids`; `E.missing_data`, `J.scenarios` |
| `claims` | masyvas | visi teiginiai |
| `sources` | masyvas | šaltinių registras |
| `evidence` | masyvas | ištraukos ir duomenų nuorodos |
| `conflicts` | masyvas | prieštaraujantys teiginiai (abu išsaugomi) |
| `unresolved_questions` | masyvas | `{question, section}` |
| `confidence` | objektas | tyrimo pasitikėjimas (NE grąžos tikimybė) |
| `evaluation_schedule` | masyvas | 3 / 6 / 12 / 24 mėn. vertinimo terminai |
| `ai_rejected_claims` | masyvas | AI teiginiai, kurie neprėjo tikrinimo, su priežastimis |
| `stage2_features` | objektas | 2 etapo požymiai tyrimo datai (ne modelio balai) |

**Draudžiami laukai** (schema atmeta): `score`, `investment_score`, `rating`, `recommendation`, `probability`, `multibagger_probability`, `price_target`.

## `meta`

`report_id`, `schema_version`, `engine_version`, `ticker`, `cik`, `company_name`, `research_date` (YYYY-MM-DD), `data_snapshot_version`,
`ai_provider` (`none` / `openai` / `mock`), `model_id`, `prompt_version`, `prompt_hash`, `generated_at`, `historical_mode`,
`historical_ai_contamination_risk`, `web_search`, `ai_usage` (žetonai, kaina), `label` (žyma „AI / automatiškai sugeneruotas tyrimas – ne rekomendacija“),
`rejected_future_sources`, `raw_ids`.

## Teiginys (`claims[]`)

| Laukas | Privalomas | Reikšmė |
|---|---|---|
| `claim_id` | taip | `C0001`… (unikalus) |
| `section` | taip | `A`–`L` |
| `text` | taip | teiginio tekstas; jokių rekomendacijų, tikslinių kainų ar grąžos tikimybių (citatos iš šaltinių netikrinamos) |
| `category` | taip | tik `VERIFIED_FACT`, `MANAGEMENT_CLAIM`, `ANALYST_INTERPRETATION`, `AI_HYPOTHESIS` |
| `evidence_ids` | taip | įrodymų ID; būtini visoms kategorijoms, išskyrus `AI_HYPOTHESIS` |
| `origin` | taip | `deterministic` / `ai` |
| `metric`, `value`, `period` | ne | struktūrinė reikšmė (pvz., `revenue`, 2,78e9, `2025-12-31`) |
| `derivation` | ne | išvestinio rodiklio įvesčių teiginiai |
| `rule`, `rule_text` | ne | raudonos vėliavos arba paneigimo taisyklė |
| `negated` | ne | pvz., „nė vienas klientas neviršija 10 %“ |

**Kategorijų taisyklės:**

| Kategorija | Šaltinių reikalavimas |
|---|---|
| `VERIFIED_FACT` | tik SEC, bendrovės ataskaitos, išvestiniai ar rinkos duomenys; AI teiginiui – visi skaičiai turi būti nurodytuose įrodymuose |
| `MANAGEMENT_CLAIM` | bent vienas bendrovės šaltinis |
| `ANALYST_INTERPRETATION` | bent vienas įrodymas |
| `AI_HYPOTHESIS` | įrodymai nebūtini; visada rodoma kaip hipotezė |

Kategoriją galima pakeisti tik per `ai.reclassify()`. Pakelti į `VERIFIED_FACT` be įrodymų negalima.

## Šaltinis (`sources[]`)

`source_id`, `source_type`, `tier`, `name`, `url_or_identifier` (URL arba `sec:accession:…`), `publication_date`, `date_status` (`known` / `uncertain`),
`period_covered`, `retrieved_at`, `sha256`.

| `source_type` | Pakopa |
|---|---|
| `sec_filing`, `sec_structured_data`, `derived` | 1 |
| `company_report` | 2 |
| `investor_relations` | 3 |
| `earnings_call` | 4 |
| `independent_industry` | 5 |
| `financial_news`, `market_data` | 6 |

Žinoma publikavimo data turi būti ne vėlesnė už `research_date`.

## Įrodymas (`evidence[]`)

`evidence_id`, `source_id`, `kind` (`xbrl_fact`, `text_excerpt`, `filing_index`, `market_price`), `excerpt_or_data` (tekstas ≤ 700 simbolių arba struktūriniai duomenys su accession),
`locator` (pvz., `Item 1A, pastraipa 12`), `sha256` (šaltinis + turinys).

## Konfliktas (`conflicts[]`)

`conflict_id`, `claim_ids` (≥ 2), `description` (kas ir kodėl skiriasi), `resolution` (paprastai „neišspręsta“). Nė vienas teiginys neištrinamas.

## Pasitikėjimas (`confidence`)

`level` (`high` / `medium` / `low` / `insufficient`), `basis` (priežastys), `counts` (teiginiai pagal kategoriją, šaltiniai pagal pakopą, skyrių būsenos, 10-K amžius, šaltiniai be datos),
`interpretation`, `not_a_return_probability = true`. Laukuose `level`, `basis` ir `counts` negali būti žodžių apie grąžą, tikimybę ar „Nx“.

| Lygis | Taisyklė (iš anksto nustatyta) |
|---|---|
| `insufficient` | nėra XBRL pajamų |
| `high` | ≥ 9 skyriai pagrįsti / iš dalies, ≥ 15 faktų, 10-K ≤ 400 d., nėra negeneruotų skyrių, nėra šaltinių be datos |
| `medium` | ≥ 6 skyriai pagrįsti / iš dalies, ≥ 10 faktų, 10-K ≤ 500 d. |
| `low` | kitais atvejais |

## Registras

`research_registry/<TICKER>_<CIK>/<research_date>/v<N>/` – `report.json`, `report.md`, `sources.json`, `manifest.json` (SHA-256; rašoma vieną kartą).
`research_registry/index.json` – visos versijos.

Vertinimas `evaluation_<3|6|12|24>m.json`:
- leidžiamas tik nuo termino;
- nurodo užšaldytos ataskaitos SHA-256;
- privalomi laukai: `claims_correct`, `risks_materialized`, `growth_assumptions_supported`, `thesis_still_valid`, `missed_developments`;
- vertinimas nekeičia modelių ar užklausų.

## AI atsakymo schema (`ai.output_schema()`, griežta JSON schema)

- `sections`: A, B, C, D, F, G, I, L; kiekviename `status` ir `claims` (`text`, `category`, `evidence_ids`);
- `scenarios`: `bear` / `base` / `bull` (`assumptions`, `required_developments`, `key_risks`, `supporting_evidence_ids`, `invalidated_if`) – visada `AI_HYPOTHESIS`; „Nx“ ir tikimybių tekstai išmetami;
- `invalidation`, `unresolved`, `conflicts`.

## Išvestiniai rodikliai (`derived_metrics[]`, nuo variklio 1.10; neprivalomas)

Laukai: `metric_id`, `type` (`DERIVED_METRIC`), `name`, `formula`, `kind`, `inputs[]`, `input_evidence_ids`, `periods`, `currency`,
`scale`, `value`, `display`, `status` (`ok` / `unavailable`), `reason`, `as_of`, (`sign_change`). AI teiginys gali turėti
`derived_metric_ids[]`; tokiu atveju kategorija negali būti `VERIFIED_FACT`. AI atsakymo schema (abi formos) papildyta privalomu
lauku `derived_metric_ids` (gali būti tuščias). Validavimo taisyklės – `INVESTAI_V5_DERIVED_METRICS.md`, 6 skyrius.
