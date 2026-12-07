# CLAUDE.md – InvestAI darbo taisyklės (skaityti pirmiausia)

## Projektas ir šakos
- Tyrimų šaka: `investai-v5-hybrid-intelligence`. **`main` = produkcija (V1 botas, svetainė, Telegram) – neliesti.**
- Būklė ir kitas žingsnis: `INVESTAI_HANDOFF.md` (skaityti antru). Kiekvienas etapas – tik su aiškiu savininko patvirtinimu; po etapo – STOP.
- SEC / Yahoo / FRED pasiekiami tik per GitHub Actions (sandbox neturi tinklo). Rezultatus workflow įrašo į šaką; artefaktų lokaliai atsisiųsti negalima.
- Workflow eilė: `concurrency: v5-run` (1 vykdomas + 1 laukiantis).

## Kontekstas (taupyti tokenus)
- Skaityti tik užduočiai reikalingus failus; ieškoti `grep` ir eilučių intervalais, ne visų ataskaitų.
- Istorinių V1–V5 ataskaitų iš naujo neskaityti – santrauka `INVESTAI_HANDOFF.md`.
- Naudoti jau turimą kontekstą; po etapo atnaujinti `INVESTAI_HANDOFF.md` (trumpai).

## Inžinerija
- Skaičiavimai – deterministinis Python, ne AI samprotavimas.
- Pirma ieškoti esamo kodo (`v3/` duomenys ir požymiai, `v5/` tikslai ir auditai, `v6/` formulės, profiliavimas). Nedubliuoti.
- Bendros formulės – tik `v6/formulas.py` (sutampa su DM varikliu).
- Be nereikalingų priklausomybių ir pertvarkymų.
- Pakartotinai naudoti patikrintus tarpinius rezultatus (pvz., V6.2 lentelės artefaktas `v62-panel`, SHA-256 `results.json`); duomenų rinkinių be pagrindo neperskaičiuoti.

## Tyrimų taisyklės (nekeičiamos)
- PIT: požymiams tik `filed ≤ t`; tikslams – tik duomenys po t. Trūksta → NaN, niekada 0.
- Būsenos: complete / incomplete_window / exit_in_window / price_gap / data_missing (+ visatos būsenos).
- Užšaldyti rezultatai nekeičiami: V1–V5 išvestys, `research_registry/`, `out_v6/stage2/feature_set_v6.json` (SHA-256 `b7ece3bd…c73c`), `out_v6/stage3/targets_v6.csv.gz` (SHA-256 `c78e7e56…dedd`). Pataisymai – tik nauja versija.
- Embargo verslo tikslams = horizontas + 1 m. (`v6/embargo_v64.json`, `v6/validation_v64.py`); niekada nemažinti.
- Įsigytos įmonės be rezultatų – `acquired_unknown`, ne sėkmė ir ne nesėkmė; jautrumas – tik atskirai.
- D1 (išbrauktų kainos) neišspręstas – C šeima blokuota; pirkimai ir naujų duomenų integracija – tik su atskiru patvirtinimu.
- Ribos ir taisyklės registruojamos kode PRIEŠ paleidimą; pagal rezultatus nekeičiamos (tik nauja versija).
- H1 (2023-12-31, 2024-12-31) tikslų neskaičiuoti be atskiro patvirtinimo; kūrimo kohortos 2012–2021.
- Financial Survival išjungtas; 13F – ne požymis; AI ataskaitos – ne modelio įvestis; NO ACTION – numatytasis.
- Jokių reitingų, signalų, rekomendacijų, kainų tikslų, viešų išvesčių.
- Neaiški patvirtinto apibrėžimo formuluotė → klausti savininko, ne spręsti tyliai.

## Testai
- Kūrimo metu – tiksliniai testai; prieš pabaigą – visas `python -m pytest -q tests/`.
- Niekada neteigti, kad testai praėjo, jų nepaleidus. Testų nesilpninti ir netrinti.

## AI ir kaštai
- Jokių mokamų AI / API užklausų be aiškaus patvirtinimo. Anthropic raktas tik `V5_ANTHROPIC_API_KEY` (`v5_stage3.yml`); `ANTHROPIC_API_KEY` – produkcijos, neliesti.
- Deterministiniam darbui AI nenaudoti; AI rezultatus kešuoti; fiksuoti tokenus ir kainą; modelio ar tiekėjo tyliai nekeisti.
- Paslapčių nespausdinti ir nerašyti į repo ar žurnalus.

## Commit'ai ir ataskaitos
- Commit'ai tik šakoje; `main` – tik su patvirtinimu. Pabaigoje commit'o žinutė:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_013EKwitoHiDeDkyxGwDfehi`
- `.gitignore` praleidžia `*.json` ir `out_*` – naudoti `git add -f`.
- Galutinė ataskaita (trumpai): pakeitimai, failai, testai ir rezultatai, commit SHA, likusios rizikos, kitas reikalingas patvirtinimas.
