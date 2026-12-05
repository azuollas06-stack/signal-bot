# InvestAI V5 – architektūros auditas (0 etapas)

Data: 2026-12-04 · šaka `investai-v5-hybrid-intelligence` (nuo `investai-v4-size-neutral`, commit `6958124`) · kodas **nekeistas**.

Šaltiniai: abiejų repozitorijų kodas (`signal-bot`, `investai`), workflow'ai, V2–V4 ataskaitos ir rezultatų JSON, snapshot'ų manifestai. Kur teiginys remiasi ataskaita, o ne kodu, tai pažymėta.

---

## 1. Dabartinės architektūros žemėlapis

```
                 ┌──────────────────────── signal-bot (Python, GitHub Actions) ────────────────────────┐
 SEC EDGAR ──────┤ V2/V3/V4 tyrimai: companyfacts + submissions → PIT XBRL → visata → požymiai → modeliai │
 (XBRL, 8-K,     │   v2/ (duomenys, visata, apsaugos)  v3/ (PIT XBRL, 3 tikslai, snapshot'ai)            │
  Form 4, 13D)   │   v4/ (dydžiui neutralus, Growth, Survival, insider, portfeliai)                      │
 Yahoo ──────────┤ V1 radaras: mb_data / mb_model / mb_score / mb_run (radar.yml, sekm.)                  │
 RSS, biržos ────┤ Signalų botas: scan / signals / news / insider / earnings / activist / listings /     │
                 │   paper / backtest / calibrate / commands / memes (bot.yml, kas 15 min.)              │
                 │ export.py → public/*.enc.json (AES-GCM)      telegram.py → Telegram                   │
                 └───────────────┬─────────────────────────────────────────────────────────┬─────────────┘
                                 │ raw.githubusercontent (užšifruota)                      │ X-Bot-Key
                 ┌───────────────▼──────────── investai (statinė svetainė) ───┐   ┌─────────▼──────────────┐
                 │ radaras, signalai, portfelis, fomo, rinkos… (GitHub Pages │◄──┤ Cloudflare Worker       │
                 │ + Vercel), sw.js, assets/*.js                              │   │ investai-ai: /chat,     │
                 └────────────────────────────────────────────────────────────┘   │ /thesis, /screen, /news,│
                                                                                  │ /broker, /memes, /push  │
                                                                                  │ OpenAI (web_search) arba│
                                                                                  │ Anthropic; Durable Obj. │
                                                                                  └─────────────────────────┘
```

**Workflow'ai:** `bot.yml` (kas 15 min., produkcija), `radar.yml` (V1, sekmadienį), `v2.yml`, `v3.yml` (savaitinis, tik `main`), `v4.yml` (mėnesinis, tik `main`; patvirtinamasis testas nuo 2027-01-05).

**Nesujungti PR** (V5 remiasi jais visais): signal-bot #2 (V2) → #3 (V3) → #4 (V4); investai #7 → #8.

## 2. Komponentų inventorius

| Sritis | Komponentas | Būsena |
|---|---|---|
| Duomenys | `v2/sources.py` (SEC su SHA-256), `v2/universe.py` (PIT listingai, išėjimo tipai), `v2/prices.py` (Yahoo mėnesinės, split + dividendai) | Veikia, patikrinta testais |
| Finansai | `v3/xbrl.py` (anksčiausiai pateikta reikšmė, provenance), `v3/features.py` (41 požymis), `v4/features_v4.py` (+25: augimas, išgyvenimas, vertinimas, insider) | Veikia, PIT patikrintas |
| Alternatyvūs | `v4/insider.py` (SEC Form 3/4/5 rinkiniai, 2,8 mln. įrašų), `insider.py`, `activist.py` (13D), `news.py` (8-K / 6-K / RSS, realiu laiku) | Realaus laiko moduliai – ne PIT istorijai |
| Modeliai | `v3/validation_v3.py` (6 algoritmai + 4 baseline'ai), `v4/models_v4.py` (A/B/R režimai), `v4/research.py` (Growth, Survival, Valuation, stack, risk-adj.) | Veikia; pranašumo neįrodė |
| Validacija | walk-forward + embargo, bootstrap, Holm, apsaugų rinkinys (33), eksperimentų žurnalai, modelių registras, nekeičiami snapshot'ai | Stipriausia projekto dalis |
| Portfeliai | `v3` buy & hold, `v4/portfolio_v4.py` (top 10/30/50, metinis perbalansavimas, kaštai, likvidumas) | Veikia, bet tik išlikusioms įmonėms |
| AI | Worker `/thesis`, `/chat` (OpenAI su web_search arba Anthropic), `export.py` AI tezės | Veikia produkcijoje; be šaltinių sekimo |
| Produktas | Svetainės radaras (V3 kortelės PR #8), signalai, portfelis, Telegram | V3 – produkcija (po sujungimo) |

## 3. Ką išsaugoti, naudoti pakartotinai, perprojektuoti ir atsisakyti

**Išsaugoti (nekeisti):** V2/V3/V4 ataskaitos ir rezultatai, 2022 holdout, visi snapshot'ai (V3 – 8, V4 – 4), V3 produkcija, registracijos failai.

**Naudoti pakartotinai:**
- SEC duomenų grandinė (`v2/sources`, `v2/universe`, `v3/xbrl`) – PIT pagrindas.
- Požymiai V3 + V4 – kaip Engine B pradžia (bet su nauju nepriklausomu testu).
- **Financial Survival** (V4) – vienintelis modelis, kurio signalas aiškus (S2 AUC 0,70; 30 saugiausių žlugo 0,7 % vs 3,5 %) → Engine E pagrindas.
- **Growth Detector** – kaip verslo augimo įrankis (SN_AUC 0,79 verslo tikslui), **ne** grąžos prognozė.
- Validavimo karkasas (size_groups, bootstrap, Holm, apsaugos, snapshot'ai, tracker) → Engine validavimas.
- Worker AI infrastruktūra (paieška internete, limitai, Bot-Key) → Engine C transportas.
- SEC Form 4 (V4) – tik kaip faktas ataskaitoje (prieaugio modeliui nedavė).

**Perprojektuoti:**
- Portfelių testas – būtina įtraukti išbrauktas įmones (dabar ne).
- AI tezės (`/thesis`) – dabar be šaltinių ir datų; V5 reikalauja, kad kiekvienas teiginys turėtų šaltinį.
- Balų sistema – vietoj vieno „multibagger“ balo – atskiri balai su aiškia kilme.

**Atsisakyti / nenaudoti V5:**
- V1 radaras (`mb_*`) – išlikimo šališkumas, be PIT; V5 jo nenaudoja (produkcijoje palikti iki V3 sujungimo).
- Volatilumas kaip teigiamas signalas – V4 parodė, kad jis didina ir 3×, ir sunkių nuostolių tikimybę.
- `calibrate.py` „tikimybė pasiekti tikslą“ (signalų botas) – rodo tikimybes. Tai kitas produktas, V5 jo neliečia, bet **siūlau peržiūrėti** pagal tą pačią taisyklę „jokių nekalibruotų tikimybių“.

## 4. Silpni arba nepatikimi komponentai (faktai iš V2–V4)

1. **Išlikimo šališkumas** – tickeriai imami iš dabartinio SEC sąrašo. Per 36 mėn. išbraukta 3,7 % eilučių su kainomis, o visoje tinkamoje visatoje – 8,2 % (V4). Įsigytos ir bankrutavusios įmonės beveik nepatenka į grąžos testus.
2. **Duomenų nestabilumas** – du V4 paleidimai tą pačią dieną skyrėsi 10 eilučių. Vien dėl to top 30 3× dažnis pasikeitė 8,0 % → 11,3 %. Top pasirinkimų metrikos per 5 metus – per maža imtis.
3. **Viena kohorta per metus** (gruodžio 31 d.) → 5 testo metai. Plačiausi PI kyla iš čia.
4. **Bootstrap PI per siauri** – neįvertina bendrų metų šokų.
5. **Prognozuojamoji galia:** V2–V4 modeliai nepranoko paprastų taisyklių (V3 – dydis; V4 – atsitiktinis pasirinkimas grupių viduje).
6. **Tikimybės nekalibruotos** (V3 BSS < 0).
7. **AI tezės be šaltinių** (worker) – neatitinka V5 reikalavimo „kiekvienas teiginys – su šaltiniu ir data“.

## 5. Ko dabartinė sistema patikimai NEGALI prognozuoti

- 3× / 5× / 10× grąžos geriau už paprastas taisykles (V3, V4).
- Kurios įmonės iš panašaus dydžio grupės pateks į top grąžas (V4: 11,3 % vs atsitiktinis 10,7 %).
- Akcijų grąžos iš verslo augimo (V4: greičiausiai augančių grąžos mediana 0,92×).
- Bet ką apie išbrauktas įmones (nėra kainų).
- 10× per 5–7 m. – per mažai atvejų (V4: 14 teigiamų testo metais).
- Kalibruotų tikimybių.

**Ką gali patikimai:** atpažinti didesnę finansinio žlugimo riziką (S2 AUC 0,70) ir būsimą pajamų augimą (SN_AUC 0,79). Tai verslo savybės, ne akcijų grąža.

## 6. Duomenų prieinamumas

| Duomenys | Yra? | PIT? | Kaina | Pastaba |
|---|---|---|---|---|
| Finansinės ataskaitos (XBRL) | ✅ 2009+ | ✅ pagal pateikimo datą | 0 | V3/V4 |
| Listingai, išėjimo tipai | ✅ | ✅ | 0 | V2 |
| Kainos (išlikusios) | ✅ Yahoo | ✅ | 0 | Nestabilu tarp atsisiuntimų |
| **Kainos (išbrauktos)** | ❌ | – | ~20 $ / mėn. (EODHD „All World“, tikslinti prieš perkant) | Didžiausia spraga |
| Insider sandoriai | ✅ SEC Form 3/4/5 | ✅ | 0 | V4 |
| 8-K punktai (sutartys 1.01, auditoriaus keitimas 4.01, ataskaitų taisymas 4.02, vadovų pokyčiai 5.02) | ⚠️ yra submissions JSON, dar nenaudojama | ✅ | 0 | Engine A katalizatoriai ir Engine E raudonos vėliavos – **nemokama ir PIT** |
| Klientų koncentracija, skolos grąžinimo grafikas (XBRL žymos) | ⚠️ nepatikrinta | ✅ | 0 | Aprėptį tikrinti 1 etape |
| Institucinė nuosavybė (13F) | ⚠️ nemokama nuo 2013 m. | ✅ | 0 | CUSIP → CIK susiejimas sudėtingas |
| Analitikų aprėptis (istorinė) | ❌ | – | mokama (I/B/E/S ir pan.) | Dabartinė – tik Yahoo, ne PIT |
| Short interest (istorinis) | ❌ | – | mokama | |
| Pokalbių su investuotojais stenogramos | ❌ | – | licencijuojama | Teisiškai ribota; galima naudoti 8-K priedus (pranešimus spaudai) |
| Pramonės augimas / TAM | ⚠️ | – | – | Galima apytiksliai: XBRL pajamų suma pagal SIC (PIT); išoriniai TAM – ne PIT |
| Dokumentų tekstas (10-K, 10-Q) | ✅ EDGAR | ✅ | 0 | Engine C pagrindas |

## 7. Siūloma V5 architektūra

**Pagrindinis principas:** V2–V4 parodė, kad grąžos prognozė iš kiekybinių duomenų nepranoksta paprastų taisyklių. Todėl V5 siūlau kurti kaip **tyrimų platformą**, ne kaip grąžos prognozę:

- kiekybinis sijojimas,
- AI analizė su šaltiniais,
- vertinimas pagal istorinius dažnius,
- žlugimo rizika.

Kiekvieną dalį reikia validuoti atskirai ir sąžiningai.

```
 Raw (nekeičiami, su SHA, šaltiniu, datomis)  →  Processed (PIT požymiai, versijuoti)  →  Engines  →  Sprendimų sluoksnis  →  Ataskaitos / snapshot'ai
   SEC XBRL, submissions (8-K items),            v3/v4 grandinė + nauji 8-K,                A Discovery
   Form 4, 13F*, EDGAR tekstai,                  koncentracijos, skolos grafiko             B Quant (V3/V4 požymiai)
   kainos (+ išbrauktos*), ETF                   požymiai                                   C AI Research (tik shortlist)
                                                                                             D Valuation (bazinės normos + scenarijai)
                                                                                             E Survival & Risk (V4 FS + raudonos vėliavos)
```

- **Engine A – Discovery:** PIT signalai iš 8-K punktų (naujos sutartys, plėtra), pajamų akceleracija, pramonės augimas pagal SIC, likvidumas, insider. Analitikų aprėpties istorijos nėra – „mažai sekama“ bus tik apytikslis rodiklis (dydis, likvidumas, 13F, jei bus). Balas nebus vadinamas prognoze.
- **Engine B – Quant:** V3 + V4 požymiai, atskiri balai (augimas, kokybė, vertinimas, momentum, rizika). Metrikos pritaikytos verslo modeliui (P/E tik pelningoms).
- **Engine C – AI Research Analyst:** tik 15–25 įmonių sąrašui per mėnesį. Šaltiniai: EDGAR 10-K / 10-Q / 8-K tekstai (atsisiunčiami ir saugomi su SHA bei data), IR medžiaga, patikimos naujienos. Struktūrinė ataskaita (15 skyrių), kiekvienas teiginys – šaltinis + data + tipas (faktas / vadovybės teiginys / interpretacija / AI hipotezė). Automatinis tikrinimas: skaičiai iš ataskaitos lyginami su XBRL; nuorodos be šaltinio atmetamos.
- **Engine D – Valuation:** scenarijų prielaidos ne „iš galvos“, o iš **bazinių normų** (reference class): kaip istoriškai augo panašaus dydžio, augimo ir maržos įmonės (mūsų PIT skydelis 2012–2021). Lokis / bazė / bulius = istorinio pasiskirstymo procentiliai. DCF ir palyginamieji – kaip patikra. Jautrumo lentelės. Jokių kainos tikslų.
- **Engine E – Survival & Risk:** V4 Financial Survival + raudonos vėliavos iš 8-K (4.01, 4.02, 5.02), praskiedimas, SBC, klientų koncentracija, skolos grafikas. Atskirai: žlugimo rizika, verslo sėkmė ir akcijų grąža.
- **Sprendimų sluoksnis:** du reitingai (Hidden Gems, Risk-Adjusted). Kombinavimas – tik po atskirų komponentų testų, svoriai – tik iš mokymo duomenų arba lygūs (be „gražinimo“). Klasifikacijos (High-priority / Interesting / Overvalued / High-risk / Avoid) – su priežasčių sąrašu.

## 8. Įgyvendinimo etapai, sudėtingumas, priklausomybės

| Etapas | Turinys | Sudėtingumas | Priklauso nuo | Validuojama |
|---|---|---|---|---|
| 1 Duomenų pagrindas | raw/processed atskyrimas, provenance, 8-K punktai, XBRL koncentracija / skola, aprėpties auditas; sprendimas dėl išbrauktų įmonių kainų | Vidutinis | (EODHD sprendimas) | Aprėptis, PIT testai |
| 2 Quant engine | V3/V4 požymiai + nauji, nauji tikslai (2×/3 m., 5×/5 m., 10×/7 m., sunkūs nuostoliai, MDD), nepriklausomi testai | Vidutinis | 1 | Istoriškai (walk-forward) |
| 3 AI Research | EDGAR tekstų atsisiuntimas, struktūrinė ataskaita, šaltinių tikrinimas, išlaidų limitai | **Didelis** | 1, AI raktas / worker | **Tik prospektyviai** (žr. 9 rizika) + šaltinių tikslumo auditas |
| 4 Valuation & Risk | bazinių normų scenarijai, DCF patikra, Survival + raudonos vėliavos | Vidutinis–didelis | 1, 2 | Bazinės normos ir Survival – istoriškai |
| 5 Hybrid ranking | du reitingai, klasifikacijos, kombinavimo testai | Vidutinis | 2, 4 | Istoriškai (be AI dalies) |
| 6 Istorinė validacija | visas karkasas, režimai, kaštai, likvidumas, Holm | Vidutinis | 1–5 | – |
| 7 Sąsaja | tik po 1–6 | Vidutinis | 6 + tavo pritarimas | – |
| 8 Prospektyvus testas | užšaldyti reitingai ir AI ataskaitos, vertinimas laikui bėgant | Mažas (bet ilgas) | 5 | 2027–2030 |

**Išlaidos:**
- AI analizė: apie 15–25 ataskaitų per mėnesį. Tiksli kaina priklauso nuo modelio ir paieškos kiekio, todėl siūlau griežtą mėnesio limitą workeryje (pvz., 10 $).
- Išbrauktų įmonių kainos: vienkartinis ~20 $ (pasirinktinai).

## 9. Pagrindinės rizikos

1. **AI „žiūrėjimas į ateitį“.** Kalbos modeliai žino, kas nutiko įmonėms po jų mokymo datos, o paieška grąžina vėlesnius straipsnius. Todėl Engine C **negalima sąžiningai patikrinti istoriškai**. Net anonimizuoti tekstai to visiškai nepašalina. Vienintelis švarus testas – užšaldytos ataskaitos ir laukimas (rezultatai po 3+ metų).
2. **Haliucinacijos.** Išgalvoti klientai, sutartys ar skaičiai. Apsauga: privalomi šaltiniai, skaičių sutikrinimas su XBRL, nepatvirtintų teiginių žymėjimas „AI hipotezė“, atsitiktinis rankinis auditas.
3. **Sudėtingumas be įrodyto pranašumo.** V2–V4 rodo, kad daugiau požymių ir modelių pranašumo nesukūrė. V5 rizikuoja tapti dar sudėtingesne sistema su tuo pačiu rezultatu. Todėl siūlomas tikslas – geresni **tyrimai** (greičiau rasti, suprasti ir atmesti), o ne „geresnė prognozė“.
4. **Išlikimo šališkumas** lieka, kol nėra išbrauktų įmonių kainų.
5. **Maža imtis ir režimai:** 2012–2021 m. – vienas ilgas augimo laikotarpis su 2020–2021 burbulu.
6. **Išlaidos ir limitai:** AI ir paieškos kaina, SEC užklausų limitai (10 per s), GitHub Actions laikas.
7. **Teisinės ribos:** stenogramos ir mokamos ataskaitos – tik su licencija. Ataskaitos – tyrimų klasifikacijos, ne rekomendacijos.
8. **Priklausomybė nuo nesujungtų PR** – V5 remiasi V2–V4 kodu.

## 10. Sprendimai, kurių reikia prieš 1 etapą

1. Ar pritari V5 kaip **tyrimų platformai** (su prospektyviu AI dalies testu), o ne kaip naujam grąžos prognozės modeliui?
2. Išbrauktų įmonių kainos: pirkti 1 mėn. EODHD (~20 $), ar tęsti be jų (su aiškiu šališkumo žymėjimu)?
3. Engine C: naudoti esamą workerį (OpenAI su paieška) ir kokį mėnesio AI biudžetą nustatyti?
4. PR sujungimo tvarka: signal-bot #2 → #3 → #4, investai #7 → #8. Sujungus V3, savaitinis V3 Telegram pranešimas įsijungs.

## 11. Papildymas po 2 etapo (2026-12-05)

Įgyvendinta kiekybinio variklio dalis (žr. `INVESTAI_V5_STAGE2_IMPLEMENTATION_REPORT.md`):

- **Duomenys:** V3/V4 grandinė (SEC companyfacts, submissions, Yahoo) nekeista; papildyta SEC FS&Notes (klientų koncentracija, 2011–2021, matrix job) ir 8-K įvykiais. Kilmė – `data_v5/raw_manifest.json`, `data_v5/processed_lineage.json`.
- **Visata:** įmonės su kainomis (V3 taisyklės) + įmonės be kainų pagal viešąją akcijų dalį ≤ 600 d. (V3/V4 500 d. klaidos pataisa V5 viduje; V3/V4 nekeisti).
- **Atskiri modeliai** (ne vienas bendras balas): augimas (biz25), kokybė (quality_next), žlugimas (distress36, bk36), sunkus nuostolis (severe36), grąžos (r2x36, r5x60; r10x84 – netestuojamas).
- **Apsaugos:** PIT visiems modelių požymiams (su kainomis ir be), 8-K ir FS&Notes nupjovimo testai, PIT visata, dublikatai, 2022+ draudimas, embargo = horizontas.
- **Radinys:** V4 `acq_int` nėra PIT (NaN / 0 priklauso nuo ateities žymų) – V5 modeliuose nenaudojamas.
- **Atranka:** finansiniai požymiai atskiria įmones su kainomis ir be jų (AUC ≈ 0,74), todėl visos visatos modelių rezultatai tikrinami ir atskirai pagal grupę.
- **Ne šio etapo dalis:** AI tyrimų variklis, hibridinis sprendimų variklis, reitingai, rekomendacijos, Telegram, svetainė.
