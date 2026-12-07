# InvestAI V6 – validacijos protokolas

Būsena: **projektas, laukia savininko patvirtinimo.** Patvirtinus, protokolas užfiksuojamas commit'u (SHA į eksperimentų žurnalą) ir **nekeičiamas**. Pakeitimai – tik nauja versija su data ir priežastimi; rezultatai vertinami pagal tą versiją, kuri galiojo iki jų skaičiavimo.

## 1. Duomenų padalijimas

| Rinkinys | Kohortos | Paskirtis | Taisyklės |
|---|---|---|---|
| Kūrimo (walk-forward) | 2012–2021 metų pabaigos | Mokymas, hiperparametrų parinkimas (tik vidinėse dalyse), modelių palyginimas | Šios kohortos matytos V2–V5 – rezultatai yra **tiriamieji**, ne patvirtinimas |
| Užšaldytas holdout H1 | 2023-12-31, 2024-12-31 (≤ 24 mėn. tikslams) | Vienkartinis galutinis patikrinimas | Užšaldomas manifestu (SHA) **prieš** pirmą V6 eksperimentą; prieiga registruojama |
| Pusiau holdout H0 | 2022-12-31 (36 mėn. tikslams) | Antrinis įrodymas | Jau naudotas V2 – tik antrinis |
| Perspektyvūs | Nuo patvirtinimo, kas ketvirtį | Vienintelis visiškai švarus įrodymas; 60 mėn. tikslams – vienintelis | Write-once snapshot'ai (esama `prediction_snapshots/` praktika) |

**Holdout taisyklės:**
1. H1 manifestas (įmonės, datos, požymių ir tikslų versijos, SHA) sukuriamas V6.4 žingsnyje. Tikslų reikšmės H1 kohortoms **neskaičiuojamos** iki galutinio vertinimo.
2. Galutiniam vertinimui iš anksto pasirenkama ne daugiau kaip 1 modelis kiekvienam tikslui ir šeimai. Pasirinkimas registruojamas prieš atidarymą.
3. H1 atidaromas vieną kartą. Jei po atidarymo modelis keičiamas, H1 nebelaikomas holdout'u to modelio versijai – reikia perspektyvaus įrodymo.
4. Kiekviena prieiga prie H1 tikslų registruojama: data, kodo commit, kas paleido, ką skaičiavo.

**Pastaba:** V3 snapshot'ai 2023–2025 (`prediction_snapshots/`) jau egzistuoja. Jų 12 mėn. rezultatai V6 kūrime nenaudojami. Jei kas nors jau buvo peržiūrėta, tai registruojama H1 manifeste kaip rizika.

## 2. Walk-forward ir embargo

- Plečiamas langas: testo metams Y mokoma kohortomis ≤ Y − E.
- Embargo E ≥ tikslo horizontas metais: 12 mėn. → 1; 36 mėn. → 3; 60 mėn. → 5. Taip mokymo etiketės pasibaigia iki testo datos.
- **Valymas (purge):** iš mokymo pašalinamos eilutės, kurių etiketės langas persidengia su testo data. Ketvirtinėms kohortoms – taip pat ir gretimi ketvirčiai.
- Minimalūs reikalavimai testo metams: mokyme ≥ 20 teigiamų ir ≥ 2 kohortos. Kitaip metai praleidžiami ir tai registruojama.

| Horizontas | Testo metai (kūrimo) | Pirmieji mokymo metai |
|---|---|---|
| 12 mėn. | 2014–2021 | 2012–2012 |
| 36 mėn. | 2015–2021 | 2012–2012 |
| 60 mėn. | 2017–2020 | 2012–2012 |

## 3. Hiperparametrų parinkimas

- Tik mokymo kohortose, vidiniu laiko padalijimu: paskutinė mokymo kohorta (su tuo pačiu embargo) – vidinė validacija.
- Iš anksto apibrėžti, maži tinkleliai (eksperimentų plane), ne daugiau kaip 12 konfigūracijų vienam algoritmui ir tikslui.
- Ankstyvas sustabdymas – tik pagal vidinę validaciją.
- Testo metai ir holdout derinimui **niekada** nenaudojami.
- Visos išbandytos konfigūracijos registruojamos – jos įeina į daugkartinių testų skaičių.

## 4. Etalonai (baseline'ai)

| Šeima | Pirminis | Kiti (stipriausias nustatomas kūrimo rinkinyje) |
|---|---|---|
| A verslas | `last_growth` | Akceleracija, dydis, parsimoninis logit (5–8 požymiai), atsitiktinis pasiskirstymas |
| B kokybė | Kokybės taisyklė (ROA, GP/turtas, CFO dalis) | FCF maržos taisyklė, Piotroski F-score, parsimoninis logit, atsitiktinis |
| C grąža | Atsitiktiniai portfeliai iš tos pačios dydžio grupės (≥ 1 000) | Dydis, vertinimas, momentum, volatilumas, kokybės taisyklė, lygiavertis visų tinkamų portfelis, SPY / IWM / sektoriaus ETF |
| C rizika | Volatilumas | `mdd12`, dydis, pinigų rezervo taisyklė, parsimoninis logit |

Atsitiktinis etalonas – **tik pasiskirstymas** (≥ 1 000 sėklų arba analitinė nulinė hipotezė), niekada viena sėkla (4.4.1). Etalonų rinkinys užfiksuojamas prieš eksperimentus.

## 5. Statistinis palyginimas ir daugkartiniai testai

- Skirtumai prieš etalonus: **blokinis bootstrap** (blokas – kohortos metai), 2 000 kartų, 95 % PI ir vienpusė p.
- **Šeima** = visi šeimos tikslai × algoritmai × požymių variantai × etalonai × konfigūracijos, kurie pateko į palyginimą.
- Korekcija:
  - Holm (FWER, α = 0,05) sprendimams;
  - Benjamini–Hochberg (FDR, q = 0,10) – tik informacijai.
- Grąžos strategijoms – **Deflated Sharpe Ratio** (Bailey & López de Prado), atsižvelgiant į visų išbandytų variantų skaičių.
- Eksperimentų žurnalas (`v6_experiment_log.jsonl`, papildomas): ID, data, commit, tikslas, algoritmas, konfigūracija, požymių versija, rezultatas. Šalinti negalima.

## 6. Ablacijos ir pogrupiai

**Ablacijos** (kiekvienam galutiniam kandidatui):
- be kiekvienos požymių grupės;
- tik `fund` prieš `all`;
- be 8-K, koncentracijos ir ketvirtinių požymių;
- be trūkumo indikatorių;
- su dydžiui neutraliais požymiais;
- be sąveikų;
- be naujų V6 požymių.

**Pogrupiai** (tos pačios metrikos, PI, imties žyma: < 10 teigiamų – „per maža“, < 30 – „ribota“):
- kainų buvimas (su / be);
- dydžio kvintiliai (abiem grupėms – vienodas matas);
- sektorius (istorinis SIC);
- metai ir režimai (2012–16, 2017–19, 2020–21);
- įmonės istorijos ilgis (< 3 m., 3–7 m., > 7 m.);
- 10-K skaidytuvo kokybė (kai naudojami teksto požymiai).

**Atrankos zondas:** galutinio požymių rinkinio AUC kainų buvimui registruojamas. Jei > 0,65, rezultatai pažymimi kaip galimai atrankos paveikti.

## 7. Priėmimo taisyklė (jokio modelio vien pagal AUC)

Modelis priimamas **tolesniam tyrimui** (ne naudojimui) tik jei įvykdyti visi punktai:

1. **Rikiavimas:** AUC ir PR-AUC skirtumas prieš pirminį **ir** stipriausią etaloną > 0 (bootstrap PI apatinė riba > 0) ir reikšmingas po Holm.
2. **Ekonominė reikšmė:** Precision@K (K = kohortos top 25 ir top 10 %) didesnis už stipriausią etaloną bent 3 p. p. (verslo tikslams).
3. **Stabilumas:** geriau už stipriausią etaloną ≥ 70 % testo metų; nė vienas režimas neturi reikšmingai blogesnio rezultato.
4. **Pogrupiai:**
   - rezultatas išlieka abiejose kainų grupėse (verslo tikslams) arba aiškiai pažymimas, kur neišlieka;
   - jokio pogrupio su „pakankama“ imtimi, kur modelis reikšmingai blogesnis už etaloną.
5. **Ablacija:** pranašumas neišnyksta pašalinus vieną požymių grupę (kitaip – priklauso nuo vienos grupės, žymima).
6. **Kalibracija** (tik jei rodoma tikimybė): BSS > 0 ir priimtina patikimumo kreivė bent dviejose ne kūrimo kohortose. Kitaip – tik rangai.
7. **Grąžos tikslams papildomai:** visi grąžos metrikų reikalavimai (8 sk.), visi išlikimo scenarijai ir D1 duomenų vartai. Kol D1 neišspręstas – rezultatas tiriamasis.
8. **Holdout H1:** teigiamas skirtumas prieš stipriausią etaloną (antrinis kriterijus). Neigiamas H1 rezultatas atmeta modelį.

Kitaip – **„pranašumas NEĮRODYTAS“**, ir tai skelbiama taip pat aiškiai. „Patvirtintu“ modelis vadinamas tik pasikartojus perspektyviose kohortose.

## 8. Metrikos pagal šeimą

| Metrika | A verslas | B kokybė | C grąža | C rizika | Strategija |
|---|---|---|---|---|---|
| AUC, PR-AUC | ✓ | ✓ | Dvejetainiams | ✓ | – |
| Precision@K, Recall@K (K = 25, 50, 10 %) | ✓ | ✓ | ✓ | ✓ | – |
| Lift (top dešimtadalis) | ✓ | ✓ | ✓ | ✓ | – |
| Kalibracija (Brier, BSS, patikimumo kreivė) | Jei rodoma tikimybė | Jei rodoma | Jei rodoma | ✓ (rizikos tikimybės) | – |
| Realizuotas verslo rezultatas top-K (mediana augimo / maržos) | ✓ | ✓ | – | – | ✓ |
| Rank IC (Spearman) kohortoje, IC t-stat | – | – | ✓ | – | – |
| Top-K portfelio perteklinė grąža prieš SPY / IWM / sektorių | – | – | ✓ | – | ✓ |
| Maksimalus nuosmukis (MDD), Sortino | – | – | ✓ | – | ✓ |
| Apyvarta (perbalansavimo dalis) | – | – | ✓ | – | ✓ |
| Grąža po kaštų (2 % / 1 % / 0,3 % už pilną ciklą pagal dydį, kaip V4) ir talpa (≤ 5 % ADV) | – | – | ✓ | – | ✓ |
| Deflated Sharpe | – | – | ✓ | – | ✓ |
| Sunkaus nuostolio dažnis top-K | – | – | ✓ | ✓ | ✓ |
| NO ACTION dalis ir „pinigai etalone“ laikotarpiai | – | – | – | – | ✓ |

## 9. PIT ir nuotėkio apsaugos (automatiniai testai kiekviename paleidime)

- **Esamos:**
  - požymiai nesikeičia pašalinus vėliau pateiktus faktus;
  - 8-K ir koncentracija – tik iki t;
  - visata – tik listinguotos datai t;
  - tikslai ne tarp požymių;
  - write-once snapshot'ai;
  - nulis ≠ trūksta.
- **Naujos V6:**
  - holdout'o tikslai neprieinami kūrimo kode (atskiras katalogas, prieiga per žurnalą);
  - mokymo etikečių langai baigiasi iki testo datos (purge testas);
  - skerspjūvio normalizavimas tik su `filed ≤ t` įmonėmis;
  - istorinis SIC datai t;
  - hiperparametrai parinkti be testo metų (testas tikrina, kad vidinė validacija < testo metai);
  - atsitiktinis etalonas – pasiskirstymas.

## 10. Išjungtos ir apribotos dalys

- Financial Survival, `distress36`, `bk36`, `distress36_clean_v1` – nevertinami kaip V6 tikslai ir nenaudojami reitinguose.
- 13F – ne požymis.
- AI tyrimų sluoksnis – ne modelio įvestis.
- Jokių viešų išvesčių.

## Versija 1.1 (2026-12-07) – embargo verslo tikslams

- **Pakeitimas:** 2 skyriaus taisyklė „E ≥ horizontas“ verslo tikslams pakeičiama į **E = horizontas + 1 m.** (12 mėn. → 2, 36 mėn. → 4, 60 mėn. → 6). Papildomai kiekviename padalijime tikrinama, kad mokymo etiketė žinoma (vėliausio fakto pateikimo data) ir jos langas pasibaigęs iki testo datos.
- **Priežastis:** V6.3 parodė, kad verslo etiketės paaiškėja vidutiniškai po 310 d. (12 mėn. tikslas), maksimaliai po 484 d. Su E = horizontas 90 mokymo etikečių būtų nežinomos testo dieną.
- **Patvirtinimas:** savininko sprendimas 2026-12-07 (V6.4, sprendimas 2).
- **Įgyvendinimas:** `v6/embargo_v64.json`, `v6/validation_v64.py`.
- **Taisyklė:** embargo niekada nemažinamas, kad padidėtų imtis.
