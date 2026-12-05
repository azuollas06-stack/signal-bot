# InvestAI V5 – 4 etapas: Hidden Gems atradimo architektūra

Būsena: **tik architektūra ir pasirengimas**. Šiame etape nėra reitingų, rekomendacijų, signalų, naujo modelių mokymo, mokamų
užklausų ar produkcijos pakeitimų. Šaka `investai-v5-hybrid-intelligence`. Susiję dokumentai:
`INVESTAI_V5_STAGE4_DATA_READINESS.md` (duomenys, licencijos), `INVESTAI_V5_STAGE4_VALIDATION_PLAN.md` (iš anksto registruojamas vertinimas).

## 1. Pagrindiniai principai

1. **Verslo kokybė ≠ investicinė grąža.** V5 įrodė, kad galima prognozuoti verslo rezultatus (augimą, pelningumą, žlugimą), bet
   NEįrodė, kad galima prognozuoti akcijų grąžą geriau už dydžio ar vertinimo taisyklę. Architektūra šiuos du klausimus laiko atskirai:
   „ar tai geras verslas?“ ir „ar tai patraukli investicija?“ – skirtingi sluoksniai su skirtingais įrodymais.
2. **Keturios nepriklausomos strategijos**, be bendro „universalaus balo“.
3. **Susilaikymas (abstention) – normalus rezultatas.** Jei įrodymų nepakanka, įmonė nepatenka į kandidatus; jei kandidatų nėra –
   rezultatas „jokio veiksmo“.
4. **Kiekvienas teiginys atsekamas** iki SEC šaltinio, datos ir skaičiavimo (esami Stage 3 įrodymų ir DERIVED_METRIC sluoksniai).
5. **Jokios ateities informacijos** (PIT) istoriniuose požymiuose; vertinimas – tik iš anksto užregistruota tvarka.
6. **Licencijos lemia, kas gali būti parodyta kam.** Kol nėra komercinių licencijų, visi rezultatai – tik savininko asmeniniam tyrimui.

## 2. Esamų V5 komponentų auditas

### 2.1 Modeliai (V5 2 etapas, walk-forward su embargo, iš anksto nustatyta taisyklė + Holm korekcija)

| Modelis (tikslas) | Testo AUC (hgb) | Stipriausias baseline | Verdiktas | Ką tai iš tikrųjų reiškia |
|---|---|---|---|---|
| Augimas (`biz25`: pajamos +25 % per 4 ketv.) | 0,829 (PR 0,544; bazė 20,6 %) | `last_growth` 0,601 | **įrodytas** | Gerai rikiuoja būsimą pajamų augimą. NE grąžos prognozė. |
| Kokybė (`quality_next`: po 4 ketv. veiklos pelnas > 0 ir FCF > 0) | 0,902 (bazė 56,9 %) | `quality` taisyklė 0,836 | **įrodytas** | Didelė dalis – esamos būklės tęstinumas (taisyklė jau 0,836); modelio prieaugis +0,066. |
| Žlugimas (`distress36`) | 0,696 (l1 0,721; bazė 5,9 %) | `runway_rule` 0,593 | **įrodytas** | Naudingas rizikos filtrui. Atrankos rizika (žr. 2.4). |
| Bankrotas (`bk36`) | 0,822 (l1 0,842; bazė 2,4 %) | `size` 0,731 | **įrodytas** | Teigiamų mažai (609), PI plačios; rizikos filtrui. |
| Sunkus nuostolis (`severe36`: ≤ 0,2× per 36 mėn.) | 0,861 (bazė 6,3 %) | `volatility` 0,818 | **įrodytas (tik hgb)** | Tik išlikusioms įmonėms su kainomis – per optimistinis (bankrutavusios neįtrauktos). |
| Grąža 2× / 36 mėn. (`r2x36`) | 0,533 | `valuation` 0,564, `size` 0,540 | **NEįrodytas** | Modelis blogesnis už paprastą vertinimo ar dydžio taisyklę. |
| Grąža 5× / 60 mėn. (`r5x60`) | 0,594 | `volatility` 0,629, `size` 0,625 | **NEįrodytas** | Tas pats. |
| Grąža 10× / 84 mėn. (`r10x84`) | – | – | **nevertinta** | Per mažai pilnų langų. |
| V3 HGB (3× / 36 mėn.) | 0,614 | „mažiausios“ 0,623 | **NEįrodytas** | Produkcijoje rodomas tik su įspėjimu. |
| V4 dydžiui neutralus reitingas | SN_AUC 0,094 virš dydžio, bet | – | **NEįrodytas** (C3, C4, C6 neįvykdyti) | Nestabilus per metus (2020 SN_AUC 0,479), didesnis nuosmukis už dydžio taisyklę. |
| V4 Financial Survival | – | – | **perskaičiuotinas** | Sukurtas su klaidinga visata (V3/V4 500 d. taisyklė atmesdavo 81,5 % įmonių be kainų). |

**Svarbu:** aukštas AUC verslo tiksluose (0,83–0,90) nereiškia grąžos prognozavimo. Grąžos tiksluose visi modeliai yra 0,53–0,61 ir
nė vienas neįveikė dydžio / vertinimo / volatilumo taisyklės. Tai – pagrindinis 4 etapo apribojimas.

### 2.2 Kiti komponentai

| Komponentas | Failai | Pakartotinai naudojama? | Pastabos |
|---|---|---|---|
| PIT XBRL požymiai (107) | `v5/features_v5.py`, `INVESTAI_V5_FEATURE_DICTIONARY.md` | **Taip** | PIT apsaugos ✅ (400 eilučių, 0 skirtumų). `acq_int` (V4) – ne PIT, nenaudoti. |
| 8-K įvykių požymiai | `v5/event_features.py`, `v5/events_8k.py` | **Taip** | Tik įvykio tipas, ne turinys. |
| Klientų koncentracija (FS&Notes) | `v5/fsn_concentration.py` | **Iš dalies** | Atskleista 6 % (2012) → 45 % (2021); „neatskleista“ ≠ „nėra“. |
| Tikslai ir išėjimų tipai | `v5/targets.py` | **Taip** | SEC išėjimai be išlikimo šališkumo; grąžos – su šališkumu. |
| Walk-forward / embargo / Holm karkasas | `v5/models_s2.py` | **Taip** | Tinka 4 etapo vertinimui. |
| Strategijų konfigūracija | `v5/strategies.py` | **Taip, plečiama** | 4 strategijos, `min_candidates = 0`, svoriai nenustatyti. |
| Deterministinis vertinimas (P/S, P/E, EV/EBITDA, FCF yield ir kt.) | `v5/research/deterministic.py` | **Taip** | Kaina – mėnesio uždarymas (Yahoo); PIT. |
| DERIVED_METRIC sluoksnis | `v5/research/derived.py` | **Taip** | Baigtinis, pakartojamas, su kilme. |
| AI tyrimų variklis + validatorius 1.5 | `v5/research/ai.py` | **Taip, tik vėlesniame žingsnyje** | Tik perspektyviai (žinių užteršimas istoriniams testams). v4: 0 skaičių klaidų iš 25, bet imtis maža (3–4 įmonės). |
| Užšaldytas tyrimų registras | `research_registry/` | **Taip** | Write-once, SHA-256. |
| Write-once prognozių snapshot'ai | `prediction_snapshots/`, `future_validation_protocol.md` | **Taip** | 2023/2024/2025 retrospektyvūs PIT + 2026-11-30 live. |
| Šifruota licencijuotų duomenų saugykla | `v5/store.py` | **Taip** | AES-256-GCM; EODHD duomenų neatsisiųsta. |

### 2.3 Požymių patikimumas

| Grupė | Trūksta (vid.) | Vertinimas |
|---|---|---|
| Augimas (pajamų augimas, CAGR, akceleracija) | 21,4 % | Patikima (pajamos); `rnd_g` 66,6 %, `gp_g` 47,6 % – silpna aprėptis |
| Kokybė (maržos, FCF konversija) | 23,7 % | Vidutiniška; `gm` 43,7 % trūksta (daug įmonių be bendrojo pelno žymos) |
| Finansinė sveikata (skola, likvidumas, runway) | 29,2 % | Pagrindiniai – patikimi; `lease_to_assets` 72 %, `debt_due12_to_cash` 60,9 % – silpni |
| Praskiedimas (akcijų skaičius, SBC) | 18,9 % | Patikima |
| Koncentracija | 56,7 % | Silpna ir nestabili laike – tik papildoma informacija, ne atrankos kriterijus |
| Rinka (grąža, volatilumas, santykinis stiprumas) | 26,9 % | Tik įmonėms su kainomis → atrankos šališkumas |
| 8-K | 11,8 % | Patikima (tipas); turinys – ne |
| Analitikų aprėptis / dėmesys | **nėra** | Kritinis trūkumas „underfollowed“ apibrėžimui (žr. duomenų dokumentą) |
| Konkurenciniai pranašumai | **nėra struktūrinių** | Tik AI tyrimas iš 10-K, perspektyviai, kokybinis |

### 2.4 Šališkumo rizikos

1. **Išlikimo šališkumas grąžų tiksluose.** Įmonės su kainomis per 36 mėn. išėjo 570 kartų (8 bankrotai), be kainų – 4 736 (601 bankrotas).
   EODHD auditas: išbrauktų aprėptis 59,3 %, bankrutavusių – tik 22,4 % → dalinis rinkinys šališkumą padidintų. Nenaudojama.
2. **Atrankos šališkumas visos visatos modeliuose.** Finansiniai požymiai atskiria „su kainomis“ nuo „be kainų“ AUC 0,736, o „be kainų“
   dažniausiai reiškia, kad įmonė vėliau išbraukta. Žlugimo modeliai gali iš dalies mokytis šios atrankos.
3. **Etikečių atranka verslo tiksluose.** `biz25`, `quality_next` žinomi tik įmonėms, kurios toliau teikė ataskaitas.
4. **Koncentracijos žymėjimo pokytis laike** (6 % → 45 % atskleidimas) – ne verslo pokytis, o XBRL praktikos pokytis.
5. **Tyrėjo laisvės laipsniai.** 2012–2021 kohortos jau matytos V2–V5 metu; bet kokia nauja taisyklė, sukurta jas žinant, turi būti
   vertinama perspektyviai ir būsimose kohortose; 2022 V2 holdout'as jau vieną kartą panaudotas V2 (rezultatai matyti), todėl tinka tik kaip antrinis įrodymas.
6. **AI žinių užteršimas.** Haiku / kiti modeliai žino istorinius rezultatus – AI dalis istoriniuose testuose nenaudojama.

## 3. Atradimo konvejeris

```
Visata → Tinkamumas → Fundamentinė atranka → Rizikos filtrai → Kandidatų atradimas → AI tyrimas → Įrodymų patikra → Peržiūra
   │          │               │                     │                  │                 │               │              │
   └──────────┴──── kiekviename žingsnyje: ATMESTA (su priežastimi) arba SUSILAIKYTA (nepakanka duomenų) ─────────────────┘
```

| Žingsnis | Įvestis → išvestis | Esami komponentai | Susilaikymo / atmetimo sąlygos |
|---|---|---|---|
| 1. Visata | Visos SEC registruotos įmonės, listinguotos datai t (PIT) | `v5/features_v5.py` visata, SEC submissions | Nėra listingo t datai; nėra CIK ↔ tickerio |
| 2. Tinkamumas | Strategijos taisyklės (dydis, likvidumas, istorija, sektorius) | `v5/strategies.py` | Neatitinka strategijos ribų; finansų sektorius ten, kur požymiai neprasmingi (bankai) – atskira šaka arba susilaikymas |
| 3. Fundamentinė atranka | PIT požymių grupės → grupės procentiliai sektoriaus / dydžio viduje | 107 požymių; DERIVED_METRIC | Trūksta ≥ N iš privalomų grupių (N iš anksto užregistruotas) → susilaikoma, ne 0 |
| 4. Rizikos filtrai | Įrodyti rizikos modeliai + taisyklės | `distress36`, `bk36`, `severe36`, runway, going concern, 8-K (4.02, 1.03, 3.01) | Viršija strategijos rizikos ribą → atmesta |
| 5. Kandidatų atradimas | Strategijos atrankos taisyklė (žr. 4 skyrių) → kandidatų sąrašas (gali būti tuščias) | naujas, tik po validavimo | Nepatenka į iš anksto nustatytą slenkstį; kandidatų 0 → „jokio veiksmo“ |
| 6. AI tyrimas | Tik kandidatams, tik perspektyviai | Stage 3 variklis, ≤ 10 $/mėn. | AI klaida / biudžetas / pasitikėjimas „insufficient“ |
| 7. Įrodymų patikra | Validatorius 1.5, DERIVED_METRIC, užšaldymas | `ai.validate_ai`, `derived.verify`, registras | Kritiniai skyriai nepagrįsti → kandidatas „neįvertintas“ |
| 8. Peržiūra | Savininko sprendimas, vidinis | – | Jokių automatinių veiksmų, signalų ar viešų rezultatų |

Konvejerio rezultatas kiekvienai įmonei: `ATMESTA (priežastis)`, `SUSILAIKYTA (trūkstami duomenys)`, `KANDIDATAS (strategija, įrodymai)`
arba `NEVERTINTA`. Kiekviename žingsnyje saugomi atmetimai – kad būtų galima matuoti klaidingai atmestus (FN).

## 4. Strategijos (atskiros)

Bendros taisyklės visoms: PIT požymiai; trūkstama reikšmė niekada nėra 0; jokio universalaus balo; `min_candidates = 0`;
svoriai ir slenksčiai NEnustatyti – jie bus pasirinkti tik validavimo plane aprašyta tvarka.

### 4.1 Hidden Gems 1–3 m. (`hg_short`)

| Sritis | Projektas |
|---|---|
| Hipotezė | Mažai sekamos įmonės su įsibėgėjančiu pajamų augimu ir pakankama finansine sveikata per 1–3 m. lenkia tos pačios dydžio grupės etaloną. |
| Tinkamumas | Kapitalizacija (siūloma 50 mln. – 2 mlrd. $, galutinai – iš anksto užregistruoti), likvidumas ≥ 1 mln. $/d., ≥ 8 ketv. XBRL istorijos, ne SPAC / tuščios bendrovės |
| Požymių grupės | Augimas ir akceleracija; maržų kryptis; runway; praskiedimas; „dėmesio“ proxy (žr. duomenų dok.); vertinimas tik kaip ribotuvas |
| Svoriai | Pirmas variantas – lygūs grupių procentilių vidurkiai (iš anksto fiksuoti), alternatyva – `biz25` modelio balas; jokių optimizuotų svorių |
| Rizikos atmetimas | `distress36` / `bk36` viršutinis dešimtadalis, going concern, 4.02 per 12 mėn., runway < 1 m., praskiedimas > slenksčio |
| Trūkumai | Trūksta augimo arba sveikatos grupės → susilaikoma |
| Etalonai | IWM; atsitiktinė tos pačios dydžio grupės imtis; dydžio taisyklė; vertinimo taisyklė (stipriausias istoriškai); momentum |
| Perbalansavimas | Kas ketvirtį (planuojama), laikymas 12 ir 36 mėn. vertinimui |
| Pagrindinis tikslas | 36 mėn. perteklinė grąža prieš tos pačios dydžio grupės etaloną; antriniai – `r2x36`, `severe36` dažnis |

### 4.2 Hidden Gems 3–10 m. (`hg_long`)

| Sritis | Projektas |
|---|---|
| Hipotezė | Ilgalaikis augimas + gerėjanti vieneto ekonomika + išlikimas → didelė ilgalaikė grąža (5×, 10×). |
| Tinkamumas | Kaip 4.1, likvidumas ≥ 250 tūkst. $/d., ≥ 12 ketv. istorijos |
| Požymių grupės | Ilgalaikis augimas (CAGR 3 m., pastovumas); bendrosios maržos lygis ir kryptis; reinvesticijos (R&D, capex) – su aprėpties įspėjimu; SBC ir praskiedimas; išlikimas |
| Rizikos atmetimas | Kaip 4.1 + nuolatinis neigiamas FCF be pakankamo runway |
| Etalonai | IWM; tos pačios dydžio grupės atsitiktinė imtis; dydžio taisyklė |
| Perbalansavimas | Kas metus |
| Pagrindinis tikslas | 60 mėn. perteklinė grąža; `r5x60`. **10× / 84 mėn. istoriškai neįvertinamas** – tik perspektyviai |
| Ypatinga rizika | Mažiausiai istorinių nepriklausomų langų (2012–2019 kohortos persidengia) → išvados silpniausios |

### 4.3 Quality & Value 1–3 m. (`qv_short`)

| Sritis | Projektas |
|---|---|
| Hipotezė | Pelningos, pinigus generuojančios įmonės, kurių vertinimas žemas palyginti su sektoriumi, per 1–3 m. lenkia rinką su mažesniu nuosmukiu. |
| Tinkamumas | Kapitalizacija ≥ 300 mln. $, likvidumas ≥ 1 mln. $/d., teigiamas TTM veiklos pelnas ir FCF |
| Požymių grupės | Kokybė (`quality_next` balas, maržų stabilumas, FCF konversija); vertinimas (FCF yield, EV/EBITDA, P/E – sektoriaus procentiliai); balansas; kapitalo grąžinimas (DERIVED_METRIC: išmokos / pelnas, išmokos / FCF) |
| Rizikos atmetimas | `severe36`, `distress36` viršutinis dešimtadalis; išmokos > 100 % FCF du metus iš eilės (taisyklė – iš anksto užregistruota); „vertės spąstai“ – pajamų kritimas + maržų kritimas |
| Etalonai | SPY, IWM, kokybės taisyklė, vertinimo taisyklė |
| Perbalansavimas | Kas ketvirtį |
| Pagrindinis tikslas | 12 ir 36 mėn. perteklinė grąža, maksimalus nuosmukis |

### 4.4 Quality & Value 3–10 m. (`qv_long`)

| Sritis | Projektas |
|---|---|
| Hipotezė | Ilgalaikė kokybė ir protingas kapitalo paskirstymas už priimtiną kainą sudaro kapitalą ilgu laikotarpiu. |
| Tinkamumas | Kaip 4.3, ≥ 5 m. teigiamas FCF istorija (kai yra) |
| Požymių grupės | Kokybės pastovumas; ROIC proxy (veiklos pelnas / investuotas kapitalas – reikia naujo DERIVED_METRIC); kapitalo paskirstymas; vertinimas |
| Etalonai | SPY, kokybės taisyklė |
| Perbalansavimas | Kas metus |
| Pagrindinis tikslas | 60 mėn. perteklinė grąža, nuosmukis |

## 5. Atskirti sluoksniai kiekvienam kandidatui

| Sluoksnis | Klausimas | Įrodymo tipas | Būsena |
|---|---|---|---|
| Verslo kokybė | Ar verslas auga / pelningas / išliks? | Įrodyti modeliai + PIT faktai | Galima naudoti |
| Rizika | Ar yra žlugimo / sunkaus nuostolio ženklų? | Įrodyti rizikos modeliai | Galima naudoti kaip filtrą |
| Vertinimas | Kiek už tai mokama? | Deterministiniai daugikliai | Galima naudoti, bet NEįrodyta, kad prognozuoja grąžą |
| Grąžos potencialas | Ar akcija lenks etaloną? | **Nėra įrodyto modelio** | Tik hipotezė, vertinama perspektyviai |
| Kokybinė analizė | Kodėl? Kas gali sugriauti tezę? | AI tyrimas su įrodymais | Tik perspektyviai, tik kandidatams |

Peržiūros lange šie sluoksniai rodomi atskirai; jie niekada nesujungiami į vieną skaičių.

## 6. Rizikos ir neišspręsti sprendimai (savininkui)

| # | Sprendimas | Variantai | Poveikis |
|---|---|---|---|
| D1 | Išbrauktų įmonių kainos | (a) be jų – grąžos išvados tik „išlikusių“; (b) Sharadar per Nasdaq Data Link (asmeninis / profesionalus); (c) kitas tiekėjas su komercine licencija | Be (b)/(c) negalima patikimai įvertinti nė vienos grąžos strategijos |
| D2 | Asmeninis ar komercinis projektas | Asmeninis tyrimas / būsimas SaaS | Komercinis kelias reikalauja kitų duomenų licencijų (Yahoo ir EODHD asmeninis planas netinka) |
| D3 | „Mažai sekama“ apibrėžimas | Analitikų aprėpties duomenys (mokami) / proxy (13F turėtojų skaičius, kapitalizacija, apyvarta) | Proxy nėra validuotas |
| D4 | Visatos ribos | Kapitalizacijos ir likvidumo slenksčiai | Turi būti užregistruoti prieš testą |
| D5 | Bankai ir finansai | Atskiras modelis / neįtraukti | Daug požymių bankams neprasmingi (JPM patirtis) |
| D6 | AI tyrimų biudžetas | ≤ 10 $/mėn. (~0,011 $ už įmonę) | ~900 įmonių / mėn. teoriškai; praktiškai – tik kandidatams |
| D7 | Perbalansavimo dažnis | Ketvirtis / metai | Daugiau testų → daugiau Holm korekcijos |

## 7. Rekomenduojama įgyvendinimo seka (kiekvienas žingsnis – tik su patvirtinimu)

1. **4.1 Pre-registracija** – užrašyti ir užfiksuoti (commit + SHA) `INVESTAI_V5_STAGE4_VALIDATION_PLAN.md` sprendimus: visata,
   tikslai, etalonai, taisyklės, slenksčiai, sprendimo kriterijai. Be kodo.
2. **4.2 Duomenų sprendimai** – D1 (išbrauktų kainos), D2 (licencijos), D3 (dėmesio proxy). Jei D1 = (b) – aprėpties auditas tuo pačiu
   metodu kaip EODHD (≥ 90 % / 80 %, bankrutavusių aprėptis atskirai).
3. **4.3 Duomenų paruošimas** – 13F turėtojų skaičius (SEC, nemokama), ketvirtiniai PIT požymiai, nauji DERIVED_METRIC (ROIC proxy,
   maržų pokytis p. p.), Financial Survival perskaičiavimas su pilna visata.
4. **4.4 Konvejeris be reitingų** – žingsniai 1–4 (visata, tinkamumas, atranka, rizikos filtrai) su atmetimų žurnalu; testai.
5. **4.5 Istorinis vertinimas pagal planą** – tik užregistruotos taisyklės; rezultatas gali būti „NEĮRODYTA“.
6. **4.6 Perspektyvūs write-once snapshot'ai** – nepriklausomai nuo 4.5 rezultato (vienintelis švarus įrodymas).
7. **4.7 AI tyrimas kandidatams** – tik jei 4.5 arba 4.6 duoda pagrindą; biudžetas ir validatorius kaip dabar.
8. **4.8 Peržiūros sąsaja** – vidinė, savininkui; jokių viešų reitingų ar signalų, kol neišspręstas D2 ir nėra perspektyvių įrodymų.

Hidden Gems reitingų įgyvendinimas, signalai ir viešos išvestys – **nepradėti**.
