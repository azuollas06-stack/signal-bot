# INVESTAI – V6.5b PIT nutekėjimo poveikio auditas

- **Data:** 2026-12-10.
- **Šaka:** `investai-v65b-pit-impact` (iš `investai-c4-impl` @ `a02f9a8`).
- **Statusas: STOP 1 žingsnyje – trūksta būtino artefakto.** Analizė (2–4 skyriai) **nevykdyta**.
- **Sprendimas: IMPACT INCONCLUSIVE.** Priežastis – auditas neįvykdomas be modelių mokymo. Tai **ne** rezultatų išvada.

## 1. Kas patikrinta

| Būtinas artefaktas | Būklė | Įrodymas |
|---|---|---|
| Originalios V6.5b kūrimo prognozės (12: 2 tikslai × 6 algoritmai) | ✅ Yra, **galioja iki 2026-12-13 ~08:00 UTC** | Paleidimas 48500743738, artefaktai `v65b-pred-<tikslas>-<algoritmas>`. Maišos – `out_c4_impact/artifact_inventory.json` |
| Pasirinktos konfigūracijos ir iteracijų skaičius kiekvieniems metams | ✅ Yra (tų pačių artefaktų `.json`) | `info.variants.<v>.fits.<metai>.cfg / n_iter` |
| Originalūs požymiai (V6.2 lentelė) | ✅ Yra, galioja iki 2027-01-05 | `v62-panel`, digest `b7b3a886…1f2d`. SHA `133511da…` patikrinta C4 paleidime |
| Etiketės (V6.3) | ✅ Repo, SHA `c78e7e56…dedd` | |
| Vertinimo kodas | ✅ `v6/experiments_v65b.py`, `v6/pooled_v65b.py` | |
| **Užšaldyti V6.5b modeliai** | ❌ **Neegzistuoja** | `v6/experiments_v65b.py` 367–372: modelis apmokomas, iš karto apskaičiuojamos prognozės, objektas neišsaugomas. Workflow kelia tik `work_v65b/` prognozes ir JSON. Repo modelių failų nėra (`out_v6/stage5b/` – tik suvestinės) |
| `pit_clean_v1` požymių lentelė kūrimo eilutėms | ❌ Neišsaugota | C4 patikra skaičiavo požymius atmintyje ir išsaugojo tik suvestines. Duomenų rinkinio kūrimas – NO-GO |

**Užšaldyti modeliai, kurie egzistuoja** – E2 (`out_v6/h1_models/`, 17 failų). Jie netinka:
- apmokyti H1 tikslui su visomis kūrimo kohortomis;
- jų taikymas kūrimo eilutėms būtų vertinimas mokymo imtyje, ne V6.5b walk-forward;
- jie nelieti.

## 2. Kodėl sustota

- **Užduoties B versija:** „tie patys užšaldyti V6.5b modeliai, paleisti su `pit_clean_v1` požymiais“, be mokymo ir perkvalifikavimo.
- Tokių modelių nėra. Juos atkurti galima **tik** iš naujo apmokant su išsaugotomis konfigūracijomis.
- Tai yra mokymas – jis draudžiamas.
- Užduoties 1 punktas: jei trūksta artefakto, sustoti ir nieko neatkurti spėjimu.

## 3. Trūkstamų duomenų sąrašas

1. 84 V6.5b modeliai (2 tikslai × 6 algoritmai × 7 testo metai), pagrindinis variantas – **neegzistuoja, atkurti be mokymo neįmanoma**.
2. `pit_clean_v1` požymių lentelė 26 073 kūrimo eilutėms – kodas yra, bet lentelė nesukurta.

## 4. Galimybės savininkui (nė viena nevykdyta)

| # | Galimybė | Ką duotų | Ko reikia |
|---|---|---|---|
| 1 | **Deterministinis permokymas su užšaldytomis konfigūracijomis:** (a) su originaliais požymiais – patikrinti, kad prognozės sutampa su išsaugotomis (< 1e-9; V6.5b determinizmo testas tai rodė); (b) su `pit_clean_v1` – B versija | A ir B palyginimas tomis pačiomis sąlygomis; (a) įrodo, kad (b) yra „tie patys modeliai“ | **Leidimo mokyti** (be derinimo, be H1); `pit_clean_v1` lentelės kūrimo eilutėms (diagnostinė, ne galutinis rinkinys) |
| 2 | Kaip 1, bet modeliai mokomi su originaliais požymiais ir taikomi `pit_clean_v1` testo eilutėms | Paskirstymo poslinkio jautrumas. Netiesioginis nutekėjimo poveikio matas | Tas pats leidimas |
| 3 | Nieko nedaryti dabar; nutekėjimo poveikį įvertinti C4 eksperimente (po registracijos) | Švarus rezultatas, bet ne V6.5b auditas | — |

**Svarbu dėl laiko.** Originalios V6.5b prognozės (A versija) baigs galioti **2026-12-13 ~08:00 UTC**.
- Jas išsaugoti galima pakartotinai įkėlus kaip artefaktą su ilgesniu galiojimu (iki 90 d.) arba į privačią saugyklą.
- Į repo jų kelti negalima: V6.5b taisyklė, kurią tikrina testas.
- **Tai papildomas veiksmas – nevykdytas be leidimo.**
- Galimybei 1 išsaugotos prognozės nebūtinos (deterministinis permokymas jas atkurtų), tačiau be jų (a) patikra neįmanoma.

## 5. Apsauga ir būklė

| Elementas | Būklė |
|---|---|
| Mokymas, prognozės, H1, E3 / E4 | Nevykdyta |
| Užšaldyti artefaktai (V6.2–V6.5b, E1, E2) | Nekeisti |
| Registracija | Nekeista |
| `main` | Neliestas |
| Testai | `python -m pytest -q tests/` – **381 passed** (kodas nekeistas) |
| Nauji failai | Ši ataskaita; `out_c4_impact/artifact_inventory.json` |

## 6. Sprendimas

**IMPACT INCONCLUSIVE.**
- Auditas neįvykdytas, nes užšaldytų V6.5b modelių nėra, o permokymas draudžiamas.
- Ankstesnis įvertinimas (AUC Δ −0,0003…−0,0012) apėmė tik 2 požymius ir lieka **nepakankamas**.
