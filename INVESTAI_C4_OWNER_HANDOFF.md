# INVESTAI C4 – trumpas perdavimas savininkui (2026-12-10)

**Šaka:** `investai-c4-pit-audit` (nuo `investai-overnight-audit` @ `32e1eec`). Tik nauji failai. `main` neliestas.

## Būklė

- **PIT užterštumas patvirtintas 2 modelio požymiuose:**
  - `eq_issue_assets` – 2 321 eilutė su ateities faktais + 992, kur trūkstama reikšmė virto 0 (iš viso 12,7 %);
  - `n_quarters_hist` – 53 eilutės (0,2 %).
- **Dinamiškai patikrinta** 79 iš 115 požymių. 36 (8-K, NT, FS&Notes, sąveikos) – tik statiškai ir H1 E3 dinamika.
- **Paveikti** visi V4 / V5 / V6.5a / V6.5b / E2 modeliai, išskyrus parsimoninį logit ir E2 CatBoost.
- **V6.5b testo AUC be užterštų eilučių nekrinta** (Δ −0,0003…−0,0012). Mokymo poveikis nežinomas.
- **C4:**
  - švaraus PIT prototipas `v7_pit_clean/` + 13 testų;
  - specifikacija;
  - preregistracijos juodraštis.
- **D1:** 150 / 300 HIGH tickerių (iki tol – 43 SEC tickeriai). Rasta ~39 „išėjusių“, kurios tebeveikia – reikia peržiūros.
- **Saugumas:**
  - atvirų paslapčių istorijoje nerasta;
  - rizikos – bendras svetainės slaptažodis, vieša šifruota istorija, statinis AI rakto modelis, worker'io ribojimai nežinomi.

## Sprendimai jums

1. **C4 juodraštis** – patvirtinti / pataisyti; 9 sk. klausimai: pataisymų politika, `eq_issue_assets` imputacija, etikečių šaltinis, H1 vaidmuo, archyvas.
2. **V7.1 2026-12-31:** A tipo (aiškiai pažymėtas, tik aprašomasis) arba praleisti.
3. **H1 E3 likimas:** su E2 (užterštas) – tik kaip istorinis, pažymėtas rezultatas; arba atidėti, kol bus C4 ir atskira H1 registracija.
4. **D1:** leisti rankinę 96 įmonių peržiūrą (57 MEDIUM + 39 tebeveikiančios).
5. **Produkcija:** peržiūrėti worker'io kodą ir ribojimus.

## Rekomendacija

**C4 mokymui – NO-GO dabar; GO tik po:**
- (a) C4 registracijos;
- (b) `pit_clean_v1` visų 115 požymių įgyvendinimo;
- (c) dvigubos PIT patikros be skirtumų visoms eilutėms;
- (d) archyvuotos SEC versijos.
