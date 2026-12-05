# InvestAI V5 – įgyvendinimo ataskaita

Šaka `investai-v5-hybrid-intelligence`. Ši ataskaita pildoma po kiekvieno etapo. V3 produkcija, V2–V4 ataskaitos ir snapshot'ai, Telegram – nepakeisti.

---

## 0 etapas – auditas (2026-12-04)

`INVESTAI_V5_ARCHITECTURE_AUDIT.md`. Savininkas patvirtino visus 4 sprendimus:

1. V5 – tyrimų platforma, AI dalis tikrinama prospektyviai.
2. EODHD – 1 mėn. (~20 $), su aprėpties slenksčiais.
3. AI per esamą workerį, ≤ 10 $/mėn.
4. PR sujungimo tvarka.

## 1 etapas – duomenų pagrindas (2026-12-05)

### Kas padaryta

| Komponentas | Failas | Būsena |
|---|---|---|
| Raw / processed atskyrimas, kilmė | `v5/store.py` → `data_v5/raw_manifest.json`, `data_v5/processed_lineage.json` | ✅ veikia; raw nekeičiami (nauja versija vietoj perrašymo), kiekvienas processed atsekamas iki raw |
| Licencijuotų duomenų šifravimas | `v5/store.py` (AES-256-GCM, raktas iš `DATA_KEY`) | ✅ testuota; repozitorija vieša, todėl EODHD duomenys niekur nesaugomi nešifruoti |
| SEC 8-K įvykių klasifikavimas | `v5/events_8k.py` | ✅ 15 kategorijų, PIT pagal pateikimo datą |
| Koncentracijos ir skolų grafiko aprėptis | `v5/xbrl_coverage.py` | ✅ companyfacts ir FS&Notes (dimensiniai) |
| EODHD auditas ir atsisiuntimas | `v5/eodhd.py` | ✅ kodas ir testai; **laukia rakto** |
| Paleidimas ir ataskaita | `v5/run_stage1.py`, `v5/report_stage1.py`, `.github/workflows/v5.yml` (tik rankinis) | ✅ 3 sėkmingi paleidimai |
| Testai | `tests/test_v5.py` – 17 testų | ✅ (visi V2–V5: 64) |

### Radiniai (faktai iš paleidimo 47434348023, duomenų versija `v5s1-27989f662964bbed`)

**8-K įvykiai.**
- Tinkamoms įmonėms rasta 1 251 441 pranešimas (8-K ir 8-K/A, visi metai). Punktai užpildyti 100 % pranešimų.
- 2012–2025 m. 98,5–99,7 % tinkamų įmonių per metus pateikė bent vieną 8-K.
- PIT apsauga: požymiai nesikeičia nupjovus vėlesnius pranešimus (300 atsitiktinių įmonių-datų, skirtumas 0).
- Retų, bet svarbių įvykių pakanka statistikai: ataskaitų taisymas (4.02) – 3 692, auditoriaus keitimas (4.01) – 8 694, sunkumai (1.03 / 2.04 / 3.01) – 20 552, naujos reikšmingos sutartys (1.01) – 176 058.
- **Riba:** punktas rodo tik įvykio tipą, ne turinį.

**Klientų koncentracija.**
- companyfacts (be dimensijų): tik 1,2–11,8 % įmonių, ir dalis mažėja. Netinkama.
- SEC Financial Statement and Notes (2025 I ketv., su dimensijomis): koncentracija pagal klientą – **38,3 %** mūsų visatos įmonių, bet kokia koncentracijos žyma – 48,7 %.
- **Išvada:** naudotinas šaltinis yra FS&Notes, ne companyfacts. Rinkiniai yra nuo 2009 m., apie 0,4–0,8 GB per ketvirtį, PIT pagal pateikimo datą. Istorinė integracija – 2 etape.

**Skolų grąžinimo grafikas.** 39–45 % įmonių per metus (mažos – 28 %, didelės – 59 %). Dažnai jo nėra, nes įmonė neturi ilgalaikės skolos – tai reikia atskirti 2 etape. Nuomos įsipareigojimų grafikas – ~85 % nuo 2019 m.

**Rasta V3 / V4 klaida (rezultatai nekeisti, tik dokumentuojama).**
- V3 įmones be kainų laikė tinkamomis tik jei viešosios akcijų dalies duomuo ne senesnis kaip 500 d.
- Bet kalendorinių metų įmonių gruodžio 31 d. naujausias žinomas duomuo yra ~549 d. senumo (birželio 30 d. reikšmė, paskelbta kitų metų 10-K).
- Todėl **81,5 %** tinkamų įmonės-metų V3/V4 būtų atmesti, jei jie neturėjo kainų.
- Tai paveikė V3 jautrumo scenarijus ir V4 Financial Survival visatą: įmonių be kainų joje per mažai, jos daugiausia su nekalendoriniais finansiniais metais.
- Įmonėms su kainomis tai netaikyta.
- V5 naudoja ≤ 600 d. Financial Survival bus perskaičiuotas V5 4 etape su pilna visata.

**Tinkama visata.**
- Pagal viešąją akcijų dalį ≥ 30 mln. $ ir PIT listingą: 3 081–4 120 įmonių per metus (iš viso 47 430 įmonės-metų, 2012–2025).
- V3/V4 kainų turinčiose eilutėse jų buvo 1 050–2 244.
- Tiesiogiai lyginti negalima: V3 dar reikalavo pajamų duomenų, kainos ir tapatybės patikros. Bet skirtumas rodo, kiek daug įmonių lieka už grąžos testų ribų be išbrauktų įmonių kainų.

**Duomenų stabilumas.** Pirmuose trijuose paleidimuose processed failų SHA skyrėsi, nors SEC duomenys buvo tie patys, nes gzip įrašo laiką. Pataisyta: deterministinis rašymas, testas ir apsauga. Apsauga palygins SHA kito paleidimo metu.

### EODHD – kas paruošta ir ko reikia iš tavęs

Kodas veikia taip (viskas tame pačiame rankiniame workflow):

1. Simbolių sąrašai: aktyvios ir išbrauktos, tik paprastosios akcijos. ID mapping: CIK ↔ simbolis (~100 užklausų).
2. Susiejimas:
   - **patvirtinta** – vienintelis CIK atitikmuo tarp paprastųjų akcijų;
   - dviprasmiška – keli atitikmenys;
   - „tikėtina“ – sutampa tik pavadinimas.
   Į aprėptį skaičiuojami tik patvirtinti.
3. Kainų patikra kiekvienai patvirtintai išbrauktai įmonei (1 mėnesinė užklausa): kaina turi būti kiekvienų tinkamų metų pabaigoje ir tęstis iki SEC išbraukimo datos (± 62 d.).
4. Papildomai:
   - splitų ir dividendų prieinamumas (30 įmonių imtis);
   - aktyvių įmonių imtis (150);
   - palyginimas su Yahoo grąžomis.
5. Sprendimas pagal tavo slenksčius: ≥ 90 % – tęsti, 80–90 % – atskira analizė, < 80 % – sustoti.
6. Pilnas atsisiuntimas – **tik** jei sprendimas „tęsti“ **ir** paleidžiama su `download=1` **ir** yra `DATA_KEY`:
   - dienos kainos, splitai ir dividendai nuo 2008 m.;
   - dalimis po 500 simbolių, kiekviena užšifruota;
   - saugoma kaip GitHub Release priedas su SHA-256 (užšifrūtų ir neužšifrūtų) manifeste.

**Tavo veiksmai:**

1. Užsisakyk EODHD „EOD Historical Data – All World“ vienam mėnesiui. Jei siūloma nuolaida su ilgesniu įsipareigojimu, jos nerinkis.
2. GitHub → signal-bot → Settings → Secrets → Actions pridėk du raktus:
   - `EODHD_API_KEY` – EODHD raktas;
   - `DATA_KEY` – ilgas atsitiktinis slaptažodis, kurį išsisaugok. Be jo duomenų neatšifruosi.
3. Parašyk man – paleisiu auditą (`download=0`) ir pateiksiu aprėptį. Tada, jei ≥ 90 %, paleisiu atsisiuntimą (`download=1`).
4. Iškart po atsisiuntimo atšauk EODHD prenumeratą, kad nebūtų automatinio pratęsimo. Aš to padaryti negaliu.

### EODHD aprėpties auditas (paleidimas 47446468130, 2026-12-05)

**Rezultatas: aprėptis 56,3 % < 80 % → pagal tavo taisyklę SUSTOTA, duomenys neatsisiųsti.** Užklausų panaudota 2 629.

- Išbrauktos tinkamos įmonės (2012–2025): 3 816.
- Susiejimas pagal CIK:
  - patvirtinta – 2 306;
  - **dviprasmiška – 1 312** (CIK atitinka kelis paprastųjų akcijų simbolius);
  - nerasta – 134;
  - tik pavadinimas – 49, dviprasmiškas pavadinimas – 15.
- Iš 2 306 patvirtintų kainos yra visais tinkamais metais ir iki išbraukimo – 2 150. Likusioms 156: istorija baigiasi per anksti – 74, trūksta metų pabaigos kainų – 71, kainų nėra – 11.
- **Pagal išėjimo tipą:** įsigytos – 70,8 %, privatizuotos – 66,7 %, kitaip išbrauktos – 30,2 %, **bankrutavusios – tik 17,9 %**. Būtent žlugusių įmonių labiausiai trūksta, todėl dalinis rinkinys išlikimo šališkumo nepašalintų.
- Aktyvių įmonių imtis (150): 98,7 % aprėptis.
- Palyginimas su Yahoo (141 įmonė, 2015–2024): mėnesinių grąžų skirtumo mediana 0, koreliacija ≥ 0,99 – 98,6 % įmonių (mažiausia 0,989). EODHD duomenys aktyvioms įmonėms patikimi.
- Splitai ir dividendai: endpoint'ai atsakė visoms 30 imties įmonių.

**Siūloma alternatyva (laukia patvirtinimo):** iš anksto užrašyta dviprasmiškų CIK patikra.
- Tai ne slenksčių mažinimas.
- Jei kelių simbolių kainų istorijos **nepersidengia** (≤ 31 d.) ir viena tęsia kitą (tarpas ≤ 62 d.), tai to paties vertybinio popieriaus tickerio pakeitimas: istorija sujungiama.
- Sujungta istorija turi turėti kainą kiekvienų tinkamų metų pabaigoje ir siekti SEC išbraukimą.
- Persidengiantys simboliai (pvz., kelios akcijų klasės) lieka dviprasmiški.
- Papildomas kriterijus: atskirai rodyti bankrutavusių įmonių aprėptį.
- Tie patys slenksčiai (90 / 80 %).
- Kaina: ~3 tūkst. užklausų, ~1 val.

### Tickerių sujungimas (paleidimas 47475147145) – galutinis EODHD sprendimas

- Taisyklė `v5/eodhd_stitch_rule.json` įrašyta į Git (`163a87f`) prieš paleidimą.
- Iš 1 312 dviprasmiškų CIK sujungta **114**. Kodėl kiti nesujungti:
  - **1 159 – kelių simbolių kainų istorijos persidengia.** Tai ne tickerio pakeitimas, o keli tuo pačiu metu prekiauti simboliai (akcijų klasės, OTC dublikatai ir pan.). Juos atskirti reikėtų kito identifikatoriaus (pvz., CUSIP).
  - kainos šuolis – 18, tarpas – 10, kita – 11.
- **Galutinė aprėptis: 59,3 %** (įmonės-metai: 63,6 %). Pagal išėjimo tipą:
  - įsigytos – 73,6 %;
  - privatizuotos – 71,5 %;
  - kitaip išbrauktos – 32,9 %;
  - **bankrutavusios – 22,4 %**.
- **Sprendimas: sustoti galutinai** (< 80 %; taisyklė nekeičiama antrą kartą). Pilnas rinkinys neatsisiųstas. Panaudota 6 474 užklausos.
- **Svarbi išvada:**
  - Dalinis EODHD rinkinys išlikimo šališkumo nesumažintų. Jis jį net padidintų: įtrauktų ~74 % įsigytų įmonių (dažnai geras rezultatas akcininkams) ir tik ~22 % bankrutavusių. Todėl jo nerekomenduoju naudoti grąžos testams.
  - Žlugimo įvykiai V5 ir toliau bus vertinami pagal SEC išėjimo tipus. Jie neturi išlikimo šališkumo, nes nepriklauso nuo kainų.
- **Veiksmas tau:** atšaukti EODHD prenumeratą (jei dar neatšaukta).
- **Alternatyvos** (sprendžia savininkas):
  1. Tęsti be išbrauktų įmonių kainų (rekomenduoju): grąžos testai su aiškiu šališkumo žymėjimu ir scenarijais, žlugimas – pagal SEC.
  2. Sharadar (Nasdaq Data Link) – teigia, kad duomenys be išlikimo šališkumo; kaina viršija 20 € biudžetą. Prieš perkant reikėtų patikrinti identifikatorius ir aprėptį tuo pačiu auditu.
  3. Naudoti 2 264 patvirtintas įmones tik kaip jautrumo analizę (ne pagrindiniams rezultatams), aiškiai rodant išėjimo tipų pasiskirstymą. Tam reikėtų atskiro tavo leidimo, nes tai nukrypimas nuo 80 % taisyklės.

### PR sujungimas – patikra prieš sujungimą (2026-12-05)

| PR | Konfliktai | CI šakoje | Pastabos |
|---|---|---|---|
| signal-bot #2 (V2) | nėra (mergeable, clean) | ✅ | **Sujungta 2026-12-05** |
| signal-bot #3 (V3) | nėra | ✅ | Pagrindas pakeistas į `main` |
| signal-bot #4 (V4) | nėra | ✅ (+ testas lokaliai) | Pagrindas pakeistas į `main`; pridėta pataisa – mėnesinis paleidimas tik vertina 2023 kohortą ir neperrašo V4 rezultatų |
| investai #7 | nėra | – (statinė svetainė) | |
| investai #8 | nėra | – | Pagrindas pakeistas į `main` |

- Imituotas nuoseklus sujungimas į `main`:
  - signal-bot #2 → #3 → #4: be konfliktų, visi 47 testai praeina, Python sintaksė tvarkinga;
  - investai #7 → #8: be konfliktų, visi JS failai validūs, svetainės generavimas sėkmingas.
- **V3 Telegram turinys patikrintas** (`v3/run_v3.py::telegram_text`):
  - antraštėje rašoma „Patikra (3 m. embargo): modelio AUC …, tik dydžio … Pranašumas prieš dydžio taisyklę NEĮRODYTAS.“;
  - balas rodomas kaip procentilis;
  - pabaigoje yra privalomas įspėjimas.
  - Siunčiama tik `main` šakoje, sekmadieniais 04:41 UTC (`V3_TELEGRAM=1`). Senas V1 pranešimas tada praleidžiamas. V5 pranešimų nėra.
- **Svarbu dėl laiko:** #2, #3 ir #4 sujunk vienu metu, **prieš sekmadienio 04:41 UTC** (06:41 Lietuvos laiku). Kitaip suplanuotas V3 paleidimas su vien #3 kodu perrašytų užfiksuotas V3 ataskaitas. Apsauga nuo to yra #4.

### Neišspręsta

- EODHD: po sujungimo aprėptis 59,3 % – sustota galutinai; laukia sprendimo dėl alternatyvos. Visi 5 PR sujungti 2026-12-05; `main` patikrintas – 47 testai praeina, svetainė išdiegta (Vercel ir GitHub Pages sėkmingi).
- FS&Notes istorinė integracija (koncentracija pagal klientą) – 2 etape.
- 8-K turinio (teksto) analizė – 3 etape, tik atrinktoms įmonėms.
- Analitikų aprėpties istorijos nėra (mokama). „Mažai sekama“ bus tik apytikslis rodiklis.

### Atkuriamumas

```
python -m pytest -q tests/test_v2.py tests/test_v3.py tests/test_v4.py tests/test_v5.py
python -m v5.run_stage1                    # SEC_USER_AGENT; EODHD_API_KEY ir DATA_KEY – pasirinktinai
EODHD_DOWNLOAD=1 python -m v5.run_stage1   # tik jei aprėptis ≥ 90 %
```
Paleidimai: 47430615061, 47432324152, 47434348023, 47436556185, 47441578516 (klaida santraukoje), 47446468130 (EODHD 56,3 %), 47475147145 (su sujungimu, 59,3 %) (žurnalas – `INVESTAI_V5_EXPERIMENT_LOG.json`). Paskutinis – su deterministiniu rašymu ir 6 apsaugomis, visos ✅.
