# INVESTAI – nakties sprinto pagrindinė ataskaita

- **Data:** 2026-12-10.
- **Šaka:** `investai-overnight-audit` (atšakota nuo `investai-v5-hybrid-intelligence` @ `42770d3`).
- **Pakeitimai:** tik nauji failai. Esamų failų nekeista (`git diff --name-status 42770d3 HEAD` – tik `A`).
- **Ko nedaryta:**
  - E3 ir E4 nevykdyti;
  - H1 užantspauduoti failai neegzistuoja ir neatverti;
  - modeliai nemokyti;
  - E1 / E2 / V6.2–V6.4 artefaktai nekeisti;
  - produkcija (`main`) tik skaityta;
  - nieko nepirkta, tiekėjams nerašyta.

## 1. Atlikti darbai (įrodymai)

| # | Darbas | Įrodymas |
|---|---|---|
| 1 | A1 šaltinių diagnostika – trūkstama eilutė ir 8-K skirtumai prieš EDGAR full-index ir per-CIK API | `out_audit/a1_sec_diag.json` (run 48612494933) |
| 2 | C1 – užšaldytų modelių 0 / NaN struktūrinė ir empirinė analizė | `out_audit/c1_model_equivalence.json`, `..._eq_issue_assets.json`; `v6/audit_c1.py` |
| 3 | C1 prototipas ir 7 kraštinių atvejų testai | `tests/test_audit_c1.py` |
| 4 | PIT patikra **visoms** 26 073 kūrimo eilutėms (V4 `extra`, V6 `fund`, V3 `fin`) | `out_audit/pit_v4_dev.json` (run 48613432975) |
| 5 | Griežto apkarpymo PIT (atrado V6.2 / E3 patikrų aklumą) | `out_audit/pit_v4_dev_strict.json` (run 48614467487) |
| 6 | Mokymo 8-K prieš kanoninį EDGAR full-index | `out_audit/k8_fullindex_dev_v2.json` (run 48615715038) |
| 7 | A1 / C1 sprendimų paketas ir E3 pakartojimo kontrolinis sąrašas | `INVESTAI_A1_C1_DECISION_PACK.md` |
| 8 | D1 tiekėjų kortelė ir patikros metodika | `INVESTAI_D1_VENDOR_SCORECARD.md` |
| 9 | V7 įgyvendinimo pasirengimas | `INVESTAI_V7_IMPLEMENTATION_READINESS.md` |
| 10 | Komercinio pasirengimo auditas | `INVESTAI_COMMERCIAL_READINESS_AUDIT.md` |

**Mano audito klaida, rasta ir ištaisyta:**
- pirmoji 8-K palyginimo versija rodė 2012 m. „anomaliją“;
- tikroji priežastis – SEC 2012 Q2–Q4 `form.idx` failai be įrašų (~460 B);
- v2 tikrina ketvirčių pilnumą, o 2012 m. pažymėti kaip neįvertinami;
- `k8_fullindex_dev.json` (v1) paliktas istorijai ir nenaudojamas.

## 2. Svarbiausi radiniai

| # | Radinys | Tipas | Šaltinis |
|---|---|---|---|
| 1 | **`eq_issue_assets` (modelio požymis) – 0 vietoje NaN dėl ateities faktų 12,7 % kūrimo eilučių** (3 313 / 26 073) | Patvirtinta | `pit_v4_dev_strict.json`; `v4/features_v4.py` 126–127 |
| 2 | **V6.2 ir E3 PIT patikros šio nutekėjimo nemato:** `truncate_facts` palieka tuščias serijas | Patvirtinta (metodinė spraga) | `v5/run_stage2.py` 75–77 |
| 3 | **C1 (NaN vietoje 0) – NO-GO:** XGBoost 79 / 79 skaidymuose 0 ir NaN siunčia skirtingai; prognozių Δ iki 0,219; mokyme NaN – 4 tinkamos eilutės | Patvirtinta | `c1_model_equivalence.json` |
| 4 | `n_quarters_hist` nutekėjimas mokyme – 53 eilutės (0,20 %), visi nuliai – nutekėjimas | Patvirtinta | `a1_sec_diag.json`, `pit_v4_dev.json` |
| 5 | **A1:** trūkstama eilutė (BWMN) – Yahoo nebegrąžina kainų; SEC listingas aktyvus | Patvirtinta | `a1_sec_diag.json` |
| 6 | **A1:** V6.2 bulk 5 įmonėms (bendrai teikiantys holdingai) turėjo per mažai 8-K; E3 = EDGAR = API. E3 bulk vienai įmonei 8-K neturėjo | Patvirtinta | `a1_sec_diag.json` |
| 7 | Mokymo 8-K prieš kanoninį šaltinį: 2013–2021 nesutampa 0,54 % eilučių; 2012 neįvertinama (SEC failai) | Patvirtinta | `k8_fullindex_dev_v2.json` |
| 8 | Griežtas atkuriamumas ir istorinio snapshot'o atkūrimas **neįgyvendinami**: bulk failai nearchyvuoti, SEC versijų neteikia, V6.2 versija turi klaidų | Patvirtinta | run 47643988739 artefaktų sąrašas |
| 9 | D1: patikros imtyje tik 43 iš 300 įmonių turi SEC tickerį. Tiekėjų susiejimas be istorinių identifikatorių nepatikimas | Patvirtinta | `INVESTAI_V65_D1_SAMPLE.md` 2 sk. |
| 10 | **Produkcija:** vieša repo su šifruotų signalų istorija (bendras slaptažodis); AI worker'io (statinis raktas) ribojimai nežinomi; Yahoo – asmeninio naudojimo | Patvirtinta (faktai) / legal review | `INVESTAI_COMMERCIAL_READINESS_AUDIT.md` |

## 3. Skaičiavimai

- **2021 atkuriamumas:**
  - eilučių aibės skirtumas – 1 / 2 987 = **0,033 %**;
  - eilutės su požymių skirtumais – 8–10 / 2 986 = **0,27–0,33 %**.
  - Tai du atskiri matai (sprendimų paketo 1.5 sk.).
- **Wilson 95 % PI** (n = 90, p = 0,80): [0,706; 0,870]. Apatinei ribai ≥ 0,80 reikia stebėti ≥ 80 / 90 (D1 kortelės 3.4 sk.).
- **XGBoost pelno (gain) dalys:** `n_quarters_hist` 0,98 % (18 / 105); `eq_issue_assets` 0,13 % (84 / 105).

## 4. Hipotezės (neįrodyta)

- `pfq` sukeitimas (2 eilutės) – lygios `public_float` reikšmės ties kvintilio riba ir `rank(method="first")`.
- E3 įmonei 1289244 – `k8_total_365d = 0` (šeštoji neatitikimo eilutė, nerodyta suvestinėje).
- Bendrai teikiamų 8-K (co-registrant) apdorojimas SEC bulk failuose – nestabilus.
- Retrospektyvus H1 rezultatas dėl abiejų nutekėjimų gali būti šiek tiek optimistiškesnis nei perspektyvinis. Dydis nežinomas.

## 5. Nežinomieji

- Tikra D1 tiekėjų aprėptis.
- AI worker'io kodas ir ribojimai.
- Svetainės slaptažodžio stiprumas.
- SEC `filed` ir priėmimo (acceptance) laiko skirtumai ties t.
- Ar C3 jautrumo variantas H1 praeis.

## 6. Rizikos

- **Laikas:** `v62-panel` ir V6.2 FS&Notes artefaktai baigia galioti ~2027-01-05. E3 pakartojimas ir V7.1 snapshot'as turi tilpti į šį terminą.
- **Šaltinių kaita:** kiekvienas E3 pakartojimas naudos naują SEC / Yahoo versiją. A1 kriterijai turi būti užregistruoti prieš paleidimą.
- **Nuoseklumas:** C3 jautrumo variantas gali nepraeiti dėl įvesties poslinkio net be tikro nutekėjimo poveikio. Tai konservatyvu ir priimtina.

## 7. Rekomendacijos

1. A1 – 2 variantas su dviem atskirais kriterijais (A1-R, A1-V; sprendimų paketo 2.2 sk.).
2. C – C3: pagrindinis įvertinimas su užšaldyta semantika + privaloma griežto PIT jautrumo analizė; ACCEPTED tik praėjus abiem. C1 atšaukiamas.
3. E3 pakartoti tik su atnaujintu PIT metodu (griežtas apkarpymas, visos eilutės, P8) ir Yahoo kontrole.
4. D1 – pirmiausia nemokamai papildyti imtį istoriniais SEC identifikatoriais.
5. Produkcija – peržiūrėti AI worker'io ribojimus (didžiausia finansinė rizika), o licencijoms – legal review.
