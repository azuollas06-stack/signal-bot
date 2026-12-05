# InvestAI V5 – 3 etapas: AI tyrimų variklio architektūra

Principas: **pirmiausia pasitikėjimas, tik paskui grąža.** Variklis renka įrodymus ir sako „nepakanka įrodymų“, kai jų nėra. Jis neprognozuoja kainos, nesudaro reitingų ir nerekomenduoja pirkti ar parduoti.

## 1. Auditas (2026-12-05, prieš rašant kodą)

| Patikra | Rezultatas |
|---|---|
| signal-bot šaka | `investai-v5-hybrid-intelligence`, švari, sutampa su `origin` (commit `3606247`) |
| investai | švarus; V5 šakos nėra – 1–2 etapai investai nekeitė (taip ir turi būti) |
| 1–2 etapų dokumentai | perskaityti; kodas atitinka dokumentus (88 testai praeina) |
| Esama AI infrastruktūra | Cloudflare Worker `investai-ai` (investai/worker). Maršrutas `/thesis` botui: rakto maiša, dienos limitas 60, `gpt-6-luna`, chat completions, JSON schema, ≤ 1 200 išvesties žetonų, įvestis ≤ 6 000 simbolių, BE paieškos ir BE šaltinių |
| Worker diegimas | tik iš investai `main` (push) arba rankiniu `ai.yml` – tai produkcijos pakeitimas |
| SEC gavimas | `v2/sources.py` (atsisiuntimas + SHA-256), `config.SEC_USER_AGENT`; sandbox SEC nepasiekia – realūs paleidimai tik GitHub Actions |
| Saugykla ir kilmė | `v5/store.py` (`RawStore`, `Lineage`, determinuoti failai) |
| XBRL ir 2 etapo požymiai | `v3/xbrl.py`, `v3/features.py`, `v4/features_v4.py`, `v5/features_v5.py` |

**Sprendimas:** `/thesis` maršrutas netinka įrodymais pagrįstam tyrimui (per mažas, be šaltinių). Pakeisti Worker reikštų keisti produkciją, todėl tai nedaroma be atskiro leidimo. Variklis turi savo AI adapterį, kuris kviečia OpenAI tiesiogiai iš GitHub Actions. Tam reikia `OPENAI_API_KEY` paslapties signal-bot saugykloje. Kol jos nėra, AI žingsnis neveikia, o visa kita veikia.

## 2. Pakartotinai panaudoti komponentai

| Komponentas | Kam naudojamas |
|---|---|
| `v5/store.RawStore` | visi SEC ir kiti atsisiųsti failai su SHA-256, URL (be raktų), gavimo laiku; `data_v5/raw_manifest.json` |
| `v2/prices.download_monthly`, `as_traded` | mėnesio kaina iki tyrimo datos, faktinė (be vėlesnių skaidymų) |
| `v3/xbrl.company_series`, `v3/features`, `v4/features_v4`, `v5/features_v5` | 2 etapo požymiai tyrimo datai (PIT) – kaip papildoma informacija |
| `v5/events_8k` logika (punktų reikšmės) | 8-K įvykiai pagal pateikimo datą |
| 2 etapo validacijos išvados | tik kaip kontekstas: rizikos modeliai lenkė taisykles, grąžos modeliai – ne. 2 etapo modeliai NEIŠSAUGOTI ir NEPERMOKYTI, todėl jų balai negeneruojami |

## 3. Komponentai (`v5/research/`)

```
SEC (submissions, companyfacts, 10-K) + Yahoo kaina
        │  evidence.py – gavimas, PIT filtras, šaltinių / įrodymų registras (SHA-256)
        ▼
deterministic.py – teiginiai be AI: XBRL faktai, išvestiniai rodikliai, raudonų vėliavų taisyklės,
                   10-K ištraukos (MANAGEMENT_CLAIM), 8-K įvykiai, vertinimas, paneigimo sąlygos, trūkstami duomenys
        ▼
ai.py (nebūtina) – įrodymų paketas → modelis → griežtas tikrinimas (kategorijos, įrodymų ID, datos, skaičiai)
        ▼
report.py – schema, skyrių būsenos, konfliktai, pasitikėjimas (ne tikimybė), vertinimo grafikas
        ▼
render.py (Markdown) + registry.py (užšaldymas, versijos, būsimi vertinimai)
```

| Failas | Paskirtis |
|---|---|
| `schema.py` | schema, 4 kategorijos, šaltinių pakopos, `validate_report`, `claim_problems`, draudžiami laukai ir formuluotės |
| `evidence.py` | `Registry` (šaltiniai / įrodymai, po tyrimo datos atmetami), SEC URL, `xbrl_facts` (PIT, anksčiausiai pateikta versija), 10-K HTML → pastraipos → punktai |
| `deterministic.py` | visi teiginiai be AI; slenksčiai užfiksuoti kode (`RULES`, `MAX_FACT_AGE_DAYS`) |
| `ai.py` | užklausa (`research-prompt-1.0`), JSON schema, tiekėjai `mock` / `openai`, biudžetas, `validate_ai`, `reclassify` |
| `report.py` | ataskaitos surinkimas, pasitikėjimo taisyklės, 3/6/12/24 mėn. grafikas |
| `registry.py` | rašymas vieną kartą (`O_EXCL`), versijos `v1, v2, …`, `index.json`, `verify`, `create_evaluation` |
| `render.py` | žmogui skaitoma ataskaita |
| `run.py` | CLI; `.github/workflows/v5_stage3.yml` – tik rankinis paleidimas, tik V5 šakoje |

## 4. Prieinamumo laike (PIT) apsauga

- **Tyrimo data.** Kiekvienas šaltinis turi publikavimo datą. SEC šaltinio data yra pateikimo data, kainos – mėnesio pabaiga. Šaltinis, publikuotas po tyrimo datos, atmetamas registre ir užrašomas `rejected_future_sources`. Schema tai patikrina dar kartą.
- **XBRL faktai.** Imami tik pateikti ne vėliau kaip tyrimo dieną. Tam pačiam laikotarpiui naudojama anksčiausiai pateikta versija, vėlesnių pataisymų nenaudojama. Faktas senesnis nei 550 d. laikomas nežinomu.
- **10-K.** Imamas naujausias, pateiktas ne vėliau kaip tyrimo dieną. 8-K – tik per 365 d. iki tyrimo datos.
- **Kaina.** Naudojamas paskutinis pilnas mėnuo, pasibaigęs ne vėliau kaip tyrimo dieną.
- **Data nežinoma.** Tokio šaltinio būsena `uncertain`. Jis negali būti naudojamas laikui jautriuose skyriuose (H, I).
- **AI ir istorinės datos.** Modelio žinios gali apimti vėlesnius įvykius. Jei tyrimo data ankstesnė už modelio žinių ribą, žymima `historical_ai_contamination_risk = true` ir rašoma, kad tai **ne sąžiningas istorinis testas**. Paieška internete v1 išjungta.

## 5. AI integracija ir kaina

| Variantas | Ką reikia | Produkcija | Būsena |
|---|---|---|---|
| A. Tiesiogiai iš Actions | `OPENAI_API_KEY` paslaptis signal-bot | nekeičiama | įgyvendinta; laukia rakto |
| B. Naujas Worker maršrutas `/research` | Worker kodas + diegimas iš investai `main` | keičiama | nedaryta (reikia leidimo) |

**Kainos įvertis.** Kainos paimtos iš kainų suvestinių, cituojančių OpenAI kainų puslapį (2026 m. rugsėjis–spalis): `gpt-6-luna` 0,10 $ už 1 mln. įvesties ir 0,50 $ už 1 mln. išvesties žetonų. Žemiau – skaičiavimas, ne išmatuotos išlaidos. Prieš pirmą kvietimą kainą reikia patikrinti savo OpenAI paskyroje.

| | Įvestis | Išvestis | Kaina |
|---|---|---|---|
| 1 ataskaita (įrodymų paketas ≤ 180 000 simbolių ≈ 50–60 tūkst. žetonų) | ~60 000 | ≤ 12 000 | ~0,012 $ |
| 25 ataskaitos per mėnesį | | | ~0,30 $ |

Saugikliai:
- Prieš kvietimą įvertinama kaina. Vienas kvietimas – iki 0,25 $, mėnesio biudžetas – iki 10 $ (sprendimas Nr. 3).
- Faktinės išlaidos įrašomos į `data_v5/ai_usage.json`.
- Kai modelio kaina nežinoma, kvietimas draudžiamas.
- Raktas niekada nespausdinamas ir į žurnalus nepatenka.

## 6. Saugumas ir duomenų kilmė

- Raktai tik GitHub paslaptyse. Į žurnalus patenka tik „nustatytas / nenustatytas“.
- Kiekvienas šaltinis turi SHA-256. Kiekvienas įrodymas turi savo SHA-256 (šaltinis + ištrauka arba duomenys).
- Momentinės kopijos versija yra visų šaltinių maišų santrauka (`data_snapshot_version`).
- Užšaldyta ataskaita turi `manifest.json` su visų failų SHA-256. `registry.verify()` aptinka pakeitimus. Vertinimas neleidžiamas, jei ataskaita pakeista.
- Citatos iš SEC dokumentų – vieši duomenys. Paimamos tik trumpos ištraukos (≤ 700 simbolių).
- Jokio Telegram ar svetainės. Workflow paleidžiamas tik rankiniu būdu ir rašo tik į V5 šaką.
