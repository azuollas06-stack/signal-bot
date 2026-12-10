# INVESTAI C4 – šaltinių archyvo manifestas ir procedūra

- **Data:** 2026-12-10.
- **Šaka:** `investai-c4-impl`.
- **Statusas:** **ARCHYVAS BLOKUOTAS.** Privati nekintama saugykla dar nepaskirta.
  - Manifestas (failų vardai, SHA-256, dydžiai, laikai, URL) sugeneruotas ir įrašytas.
  - Patys šaltinių failai saugomi tik kaip laikini GitHub Actions artefaktai (1 d.). Tai **nėra** archyvas.

## 1. Kas užfiksuota

| Failas | Šaltinis | Kur įrašyta |
|---|---|---|
| `out_c4/source_manifest.json` | `verify.py fetch` (Actions) | Failo vardas, tiekėjas (SEC EDGAR), parsiuntimo laikas UTC, SHA-256, dydis baitais, URL, duomenų versija `c4src-…`, `archive_id` |
| `v7_pit_clean/source_manifest.json` | Kopija iš `out_c4/source_manifest.json` | Pastovi kopija C4 vardų erdvėje |
| FS&Notes | V6.2 Actions artefaktai, paleidimas 47643988739 | Įvykių dalies ataskaitoje (`out_c4/parts/events.json`) |

**Konkrečios reikšmės:** žr. `INVESTAI_C4_PIT_VERIFICATION_REPORT.md` 2 sk. ir pačius JSON failus.

**Svarbu:**
- SEC bulk failai (`companyfacts.zip`, `submissions.zip`) yra **gyvi**: SEC juos atnaujina kasdien.
- Todėl šio paleidimo SHA-256 identifikuoja tik **šį** parsiuntimą. Antras parsiuntimas po dienos duos kitą SHA ir gali duoti kitus faktus (nauji pateikimai, pataisymai).
- PIT taisyklė (`filed ≤ t`) apsaugo nuo ateities faktų. Tačiau **atkuriamumui** reikia išsaugoto failo, ne URL.

## 2. Kodėl archyvas blokuotas

**Savininko sprendimas Nr. 5:** archyvas privatus ir nekintamas. Didelių šaltinių ar privačių archyvų nekelti į viešą GitHub.

| Galimybė | Ar tinka | Priežastis |
|---|---|---|
| Vieša GitHub repo | **Ne** | Draudžiama. Be to, failai > 1 GB |
| GitHub Actions artefaktai | **Ne** | Galiojimas ribotas (čia 1 d., maks. 90 d.), negarantuotas nekintamumas |
| GitHub Release (vieša repo) | **Ne** | Vieša |
| Privati saugykla (savininko S3 / GCS / B2 su object lock, privati repo su LFS, vietinis diskas + atsarginė kopija) | **Taip** | Reikia savininko paskyros ar prieigos. Jokių pirkimų be leidimo. Šiame etape **nepaskirta** |

**Pasekmė:**
- C4 kodas ir patikra įgyvendinti.
- Duomenų rinkinio kūrimas (2 patvirtinimas) **negali** prasidėti, kol archyvas nesukurtas. Kitaip rinkinys nebus atkuriamas iš lygiai tų pačių baitų.

## 3. Archyvo procedūra (vykdoma po savininko leidimo)

1. **Parsiųsti** `companyfacts.zip` ir `submissions.zip` iš SEC, su deklaruotu `User-Agent` (kaip V6.2). Įrašyti UTC laiką, HTTP antraštes (`Last-Modified`, `ETag`, `Content-Length`).
2. **Apskaičiuoti** SHA-256 ir dydį. Sugeneruoti `archive_id = c4src-<companyfacts SHA[:12]>-<submissions SHA[:12]>`.
3. **Įkelti** į privačią saugyklą su nekintamumu (object lock / WORM arba atskira repo be teisės perrašyti), kelias `c4/source/<archive_id>/`.
4. **Įkelti kartu:**
   - manifestą (JSON);
   - FS&Notes ketvirčių zip failus (2012Q1–2022Q4) su SHA;
   - EDGAR full-index failus 8-K patikrai.
5. **Patikrinti** – parsiųsti atgal ir palyginti SHA. Rezultatą įrašyti į manifestą (`verified_at`).
6. **Įrašyti** `archive_id` ir saugyklos kelią (be prieigos raktų) į `v7_pit_clean/source_manifest.json`. Commit'as į C4 šaką.
7. **Naudoti archyvą.** Duomenų rinkinio kūrimas ir antras nepriklausomas atkūrimas skaito **tik** iš archyvo, ne iš SEC. Prieš skaitymą tikrinama SHA; nesutapus – sustojama.
8. **Prieigos raktai** – tik GitHub Secrets / savininko slaptažodžių tvarkyklėje. Niekada į repo, žurnalus ar ataskaitas.

## 4. Kilmės (lineage) įrašai

Kiekviena C4 požymio reikšmė atsekama:

- `asof_cf(…, lineage=…)` kiekvienam faktui įrašo:
  - konceptą, vienetą;
  - `start` / `end`;
  - `accn`, `form`, `filed`;
  - priežastį (`selected`, `superseded`, `rejected:*`).
- `fact_features` grąžina būsenos laukus (`__status_eq_issue_assets`, `__status_n_quarters_hist`).
- Patikros paleidimas kiekvienai eilutei skaičiuoja kanoninės faktų aibės SHA-256 (`digest`).
- Duomenų rinkinio kūrimo metu (ne šiame etape) šios maišos bus išsaugotos kartu su eilute. Tada bet kurią reikšmę galima atkurti iš archyvo ir patikrinti.

## 5. Žinomi šaltinio apribojimai

| Apribojimas | Poveikis | Būklė |
|---|---|---|
| EDGAR full-index 2012 Q2–Q4 `form.idx` grąžina ~460 B be įrašų | 2012 m. 8-K skaičių negalima patikrinti kanoniniu indeksu | **UNVERIFIED** (2012 kohortos 8-K požymiai) |
| Bulk submissions ≠ full-index 0,54 % eilučių (2013–2021) | 8-K skaičių šaltinio tikslumas | Sprendimas reikalingas (išankstinės registracijos juodraščio 4 sk.) |
| Gyvi bulk failai | SHA keičiasi kasdien | Sprendžiama archyvu (3 sk.) |
| FS&Notes V6.2 artefaktai (Actions) | Galiojimo pabaiga | Įtraukti į archyvą (3 sk., 4 žingsnis) |
