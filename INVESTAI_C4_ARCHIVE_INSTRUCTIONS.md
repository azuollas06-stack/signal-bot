# INVESTAI C4 – SEC archyvo instrukcija (S1, Google Drive)

- **Data:** 2026-12-11.
- **Statusas:** tik instrukcija. **Archyvas nekuriamas ir niekas neįkeliama**, kol savininkas atskirai nepatvirtins archyvo etapo.

## 1. Kiek vietos reikia (patikrina savininkas)

Claude laisvos vietos patikrinti negali: Google Drive jungtis neturi kvotos įrankio. Patikrinkite: https://drive.google.com/settings/storage (arba Google One → Storage).

| Turinys | Apytikriai |
|---|---|
| `companyfacts.zip` (SEC, 2026-12-10 versija – 1 431 696 327 B) | 1,4 GB |
| `submissions.zip` (1 584 653 685 B) | 1,6 GB |
| FS&Notes koncentracijos ištraukos (V6.2 artefaktai, 11 failų) | < 0,1 GB |
| C4 rinkinys (26 073 eilutės) ir manifestai | < 0,1 GB |
| S13 modeliai (2 tikslai × 6 algoritmai × ~16 variantų × 7 metai; RF – didžiausi) | ~1–2 GB (įvertinimas, ne matavimas) |
| Antra (atkūrimo) modelių kopija – tik prognozės, ne modeliai | < 0,1 GB |
| **Iš viso** | **~4–5 GB** |

**Rekomendacija – bent 10 GB laisvos vietos.**
- Nemokama Google paskyra turi 15 GB, bendrą su Gmail ir Photos.
- Jei vietos nepakanka – sustojame ir prašome jūsų sprendimo. Jokių pirkimų.

## 2. Kaip archyvas bus sukurtas (archyvo etape)

**Principas:**
- Failai **neina per pokalbį** ir per viešą repo.
- Juos parsiunčia ir į Drive įkelia GitHub Actions workflow **privačioje** repo `investai-private-archive`.
- Tas pats workflow apskaičiuoja SHA-256 ir patikrina parsisiųsdamas atgal.

**Autentifikacija – `rclone` su minimaliu leidimu (`drive.file`).** Šis leidimas leidžia matyti ir keisti tik failus, kuriuos sukūrė pats `rclone`; kitų jūsų Drive failų jis nemato.

### Ką darote jūs (vieną kartą; tokenas niekada nesiunčiamas į pokalbį)

1. Kompiuteryje įdiekite `rclone` (https://rclone.org/downloads/).
2. Komandų eilutėje paleiskite `rclone config`:
   - `n` (naujas) → pavadinimas `gdrive` → tipas `drive`;
   - `client_id` ir `client_secret` – palikti tuščius;
   - **scope** – `drive.file` (sąraše „Access to files created by rclone only“);
   - `root_folder_id` ir `service_account_file` – tušti; „advanced config“ – `n`; „auto config“ – `y`;
   - atsidariusioje naršyklėje prisijunkite prie Google ir leiskite prieigą; „shared drive“ – `n`.
3. Paleiskite `rclone config show gdrive` ir nukopijuokite **visą** išvestį (prasideda `[gdrive]`).
4. GitHub → `investai-private-archive` → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:
   - pavadinimas `RCLONE_CONF`;
   - reikšmė – nukopijuota išvestis.
5. Kompiuteryje išsaugotos `rclone` konfigūracijos niekam nesiųskite. Ją galite ištrinti (`rclone config delete gdrive`); paslaptis lieka GitHub.

Prieigą bet kada galima atšaukti: https://myaccount.google.com/permissions → rclone → **Remove access**.

### Ką darys workflow (archyvo etape, gavus leidimą)

1. Patikrins, kad repo privati, o paslaptis `RCLONE_CONF` yra. Tokenas nespausdinamas.
2. Parsiųs SEC failus su deklaruotu `User-Agent`, įrašys:
   - UTC laiką;
   - `Last-Modified` ir `ETag`;
   - dydį ir SHA-256.
3. Sukurs `archive_id = c4src-<companyfacts SHA[:12]>-<submissions SHA[:12]>`.
4. Įkels į `InvestAI-archive/c4/source/<archive_id>/` su `rclone copy --immutable`: esamas failas niekada neperrašomas. `sync` ir `delete` nenaudojami.
5. Įkels manifestą (JSON) ir FS&Notes ištraukas su SHA.
6. Parsiųs atgal iš Drive ir sutikrins SHA-256. Rezultatą (`verified_at`) įrašys į manifestą.
7. Į viešą tyrimų šaką įrašys **tik** manifestą: `archive_id`, SHA, dydžius, laikus, Drive aplanko kelią – be prieigos duomenų.

## 3. Privatumo patikra

- Po įkėlimo Claude per Google Drive jungtį patikrins, kad nė vienas archyvo failas nėra bendrinamas: paieška `visibility != 'limited'` archyvo aplanke turi grąžinti 0 failų.
- Rezultatas įrašomas į archyvo ataskaitą.
- Jūs aplanko su niekuo nebendrinate.

## 4. Nekintamumas – ribos

Google Drive neturi tikro WORM (write-once) režimo. Todėl nekintamumas užtikrinamas procedūra:
- `--immutable` (esami failai neperrašomi);
- prieiga tik `drive.file`;
- jokių `sync` / `delete` komandų;
- SHA-256 manifestas viešoje tyrimų šakoje (pakeitus failą, SHA nebesutaptų);
- prieš kiekvieną naudojimą rinkinio komanda tikrina SHA (`v7_pit_clean/dataset.py` `check_source`).

**Rekomenduojama papildomai:** antra kopija išoriniame diske (rankiniu būdu, jei norite).

## 5. Kas naudos archyvą

- **Rinkinio etapas:** workflow privačioje repo parsiųs failus iš Drive, patikrins SHA ir sukurs rinkinį.
- Rinkinys, modeliai (S13) ir prognozės taip pat bus įkelti į Drive: `InvestAI-archive/c4/dataset/`, `models/`, `predictions/`.
- Viešoje repo – tik suvestinės ir SHA manifestai.
