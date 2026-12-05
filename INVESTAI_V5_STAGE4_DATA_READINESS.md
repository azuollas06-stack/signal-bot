# InvestAI V5 – 4 etapas: duomenų pasirengimas ir licencijos

Tikslas – įvertinti, kokie duomenys jau yra, kokie trūksta Hidden Gems / Quality & Value strategijoms ir kokias licencijas reikėtų turėti
komerciniam produktui. **Tai ne teisinė išvada** – prieš bet kokį komercinį naudojimą sąlygas reikia patvirtinti su tiekėjais ir teisininku.

## 1. Esamų duomenų inventorius

| Šaltinis | Kas naudojama | Aprėptis | PIT | Šališkumas | Licencijos būsena |
|---|---|---|---|---|---|
| SEC companyfacts (XBRL) | Finansinės ataskaitos, akcijų skaičius | Visa SEC registruota visata, 2009+ | ✅ pagal `filed` (anksčiausia versija) | Mažai (visa visata) | Vieša, nemokama; laikytis SEC sąžiningos prieigos taisyklių |
| SEC submissions | Pateikimai, 8-K punktai, išėjimų tipai | Visa visata | ✅ pagal pateikimo datą | Nėra | Kaip aukščiau |
| SEC 10-K HTML | Verslo, rizikų, MD&A tekstas (AI tyrimui) | Visos įmonės su 10-K | ✅ pagal pateikimo datą | 10-K/A ir kryžminės nuorodos (JPM) – žinomos ribos | Kaip aukščiau |
| SEC Financial Statement and Notes | Klientų koncentracija | 2011+; atskleista 6 % (2012) → 45 % (2021) eilučių | ✅ | Žymėjimo praktika keitėsi laike | Kaip aukščiau |
| SEC company_tickers_exchange | CIK ↔ tickeris | Tik **dabartiniai** tickeriai | ❌ istorinių nėra | Išbrauktos įmonės neturi tickerio → be kainų | Kaip aukščiau |
| Yahoo Finance per `yfinance` | Mėnesinės kainos, dividendai, splitai; tyrimo kaina | Daugiausia išlikusios įmonės | ✅ (as-traded rekonstrukcija) | **Stiprus išlikimo šališkumas** | **Tik asmeniniam naudojimui** (žr. 4 sk.) |
| EODHD (asmeninis planas) | Tik aprėpties auditas, duomenys **neatsisiųsti** | Išbrauktos: 59,3 %, bankrutavusios: 22,4 % | – | Dalinis rinkinys šališkumą padidintų | **Asmeninis, nekomercinis**; prenumerata turėjo būti atšaukta |
| Anthropic / OpenAI API | AI tyrimo tekstas | – | – | Modelių žinių užteršimas istoriniams testams | Pagal API sąlygas; išvestys – mūsų atsakomybė |

Neapdorotų duomenų kilmė ir SHA – `data_v5/raw_manifest.json`, `data_v5/processed_lineage.json`.

## 2. Visatos aprėptis (V5 2 etapas)

| Rodiklis | Reikšmė |
|---|---|
| Tinkamos įmonės-metai (viešoji dalis ≥ 30 mln. $, PIT listingas, 2012–2021) | 26 069 (su kainomis 15 385, be kainų 10 684) |
| Dalis su grąžos etikete iš visų tinkamų | 44,1 % (2012) → 74,9 % (2021) |
| Išėjimai per 36 mėn.: be kainų / su kainomis | 4 736 / 570 |
| Bankrotai per 36 mėn.: be kainų / su kainomis | 601 / 8 |
| Atrankos diagnostika (požymiai atskiria „su kainomis“ nuo „be kainų“) | AUC 0,736 |

Išvada: grąžų tiksluose trūksta būtent tų įmonių, kurios dažniausiai baigiasi blogai. Bet kokia grąžos strategijos istorinė išvada be
išbrauktų įmonių kainų yra **optimistinė ir negali būti laikoma sprendimo lygio įrodymu**.

## 3. Ko trūksta pagal strategiją

| Poreikis | HG 1–3 m. | HG 3–10 m. | QV 1–3 m. | QV 3–10 m. | Dabartinė būsena | Galimas sprendimas |
|---|---|---|---|---|---|---|
| Išbrauktų įmonių kainos (be išlikimo šališkumo) | kritinis | kritinis | kritinis | kritinis | **nėra** | Sharadar SEP (Nasdaq Data Link) ar kitas tiekėjas su delisted; aprėpties auditas prieš pirkimą |
| Istoriniai tickeriai / identifikatoriai (CUSIP, permaticker) | kritinis | kritinis | svarbus | svarbus | **nėra** (1 159 CIK – keli vienalaikiai simboliai) | Ateina kartu su Sharadar / komerciniu tiekėju |
| Analitikų aprėptis (istorinė) | kritinis („underfollowed“) | kritinis | nebūtinas | nebūtinas | **nėra** | Mokami (I/B/E/S, FactSet, Zacks ir pan.) arba proxy |
| „Dėmesio“ proxy | svarbus | svarbus | – | – | iš dalies (kapitalizacija, apyvarta – Yahoo) | SEC 13F institucinių turėtojų skaičius (nemokama, reikia integruoti) |
| Ketvirtiniai PIT požymiai | svarbus (ketv. perbalansavimas) | – | svarbus | – | metinis (gruodžio 31) | companyfacts turi ketvirčius – reikia skaičiavimo |
| Dienos likvidumas (apyvarta $) | svarbus | svarbus | svarbus | – | Yahoo (asmeniniam) | Komercinis kainų tiekėjas |
| Sektorių klasifikacija | svarbus | svarbus | kritinis (santykinis vertinimas) | kritinis | SEC SIC | SIC pakanka pradžiai; GICS – mokama |
| ROIC / investuotas kapitalas | – | svarbus | svarbus | kritinis | nėra DERIVED_METRIC | Naujas išvestinis rodiklis iš XBRL |
| Konkurenciniai pranašumai | svarbus | svarbus | svarbus | svarbus | tik AI tyrimas, perspektyviai | Lieka kokybinis; istoriškai netestuojamas |
| Bankų ir draudikų specifiniai rodikliai | – | – | svarbus | svarbus | nėra (bendrieji požymiai bankams netinka) | Atskiras rinkinys arba neįtraukti |

## 4. Licencijos

### 4.1 Esami šaltiniai

| Šaltinis | Ką leidžia | Ko neleidžia / rizika | Komerciniam SaaS |
|---|---|---|---|
| SEC EDGAR / data.sec.gov | Nemokama prieiga ir atsisiuntimas; automatizuota prieiga su deklaruotu User-Agent | ≤ 10 užklausų/s; nedeklaruoti botai ribojami | Tinka (laikantis prieigos taisyklių; teisinį statusą patvirtinti) |
| Yahoo Finance per `yfinance` | Asmeninis tyrimas | `yfinance` nėra Yahoo produktas; Yahoo API skirta asmeniniam naudojimui; pajamų siekimas be Yahoo rašytinio leidimo – draudžiamas (pagal trečiosios šalies santrauką) | **Netinka** – reikia keisti |
| EODHD asmeninis planas | Vienam asmeniui, savo kapitalui ir tyrimui | Nemokama svetainė, skydelis, Telegram botas ar bendruomenės projektas, kai kiti gali pasiekti duomenis ar paslaugą, – nepadengiama (net jei nemokama ar tik pakviestiems); dalintis lentelėmis, grafikais, ataskaitomis su duomenimis – negalima; reitingų, signalų, backtest statistikos skelbimas – atskiras atvejis, derinamas su tiekėju; verslo naudojimas – komercinis net prieš paleidimą | **Netinka**; reikia komercinės licencijos |
| Sharadar (Nasdaq Data Link) | Išlikimo šališkumo neturintys kainų ir fundamentų duomenys | Draudžiama parduoti, licencijuoti ar komerciškai platinti duomenis; profesionalūs vartotojai perka per Nasdaq Data Link | Tik su atitinkama (profesionalia / komercine) licencija; viešam rodymui – atskiras susitarimas |
| AI API (Anthropic, OpenAI) | Išvesčių naudojimas pagal API sąlygas | Išvestys gali klysti; atsakomybė už viešinimą – mūsų | Tinka techniškai; reikalinga atsakomybės ir finansinių patarimų teisinė peržiūra |

### 4.2 Esamos rizikos (dabar)

1. **V3 Telegram ir svetainė** naudoja Yahoo duomenis (V3 modelio balai). Kol tai – savininko asmeninis kanalas ir slaptažodžiu
   apsaugota svetainė, tai artima asmeniniam naudojimui; jei auditorija plečiasi ar atsiranda pajamos – reikia keisti duomenų šaltinį.
   Šis dokumentas nieko nekeičia (produkcija nepaliesta) – tik pažymi riziką.
2. **EODHD**: auditas atliktas asmeniniu planu, pilnas rinkinys neatsisiųstas. Jokie EODHD duomenys ar jų išvestiniai rezultatai neturi
   patekti į viešas išvestis ar repozitoriją nešifruoti (repozitorija vieša; `v5/store.py` šifruoja).
3. **Repozitorija vieša.** `research_registry/` ataskaitose yra Yahoo mėnesio kaina ir iš jos skaičiuoti daugikliai. Kol projektas
   asmeninis – rizika nedidelė, bet komerciniam keliui ataskaitas su licencijuotų tiekėjų duomenimis reikėtų laikyti privačiai.

### 4.3 Komerciniam SaaS reikėtų

| Poreikis | Licencijos tipas | Pastabos |
|---|---|---|
| Kainos, dividendai, splitai su išbrauktomis įmonėmis | Komercinė / redistribucijos (display) licencija | Kainų rodymas vartotojams paprastai reikalauja „display“ teisių; neapdorotų duomenų perdavimas – „redistribution“ |
| Fundamentai | SEC (nemokama) + pasirinktinai komercinis tiekėjas standartizavimui | SEC duomenų pakanka, jei patys standartizuojame |
| Analitikų aprėptis / prognozės | Komercinė | Jei „underfollowed“ apibrėžiamas analitikų skaičiumi |
| Realaus laiko ar uždelstos kotiruotės | Biržų (Nasdaq / NYSE / CTA) licencijos per tiekėją | Jei rodomos kainos |
| AI išvestys | API komercinės sąlygos + finansinių paslaugų reguliavimo peržiūra | Lietuvoje / ES – investicinių rekomendacijų taisyklės (MiFID II / MAR) – savininkas turi finansinę licenciją, bet produktui reikia atskiro vertinimo |

Rekomendacija: kol D2 (asmeninis ar komercinis) nenuspręstas – **viskas lieka vidinis asmeninis tyrimas**; joks Hidden Gems
rezultatas nerodomas viešai ar kitiems asmenims.

## 5. Duomenų darbai prieš modeliavimą (siūloma seka)

| # | Darbas | Kaina | Priklauso nuo |
|---|---|---|---|
| R1 | Sprendimas dėl išbrauktų įmonių kainų (D1) | 0 $ (sprendimas) | Savininkas |
| R2 | Jei pirkti – aprėpties auditas pagal EODHD metodiką (CIK ↔ identifikatorius, kainos iki išbraukimo, bankrutavusių aprėptis ≥ 80 %) | tiekėjo kaina | R1 |
| R3 | SEC 13F institucinių turėtojų skaičius (PIT pagal pateikimo datą, 45 d. vėlavimas) | 0 $ | – |
| R4 | Ketvirtiniai PIT požymiai iš companyfacts | 0 $ | – |
| R5 | Nauji DERIVED_METRIC: ROIC proxy, maržų pokytis p. p., išmokos / FCF 2 m. | 0 $ | – |
| R6 | Financial Survival perskaičiavimas su pilna visata (V5 600 d. taisyklė) | 0 $ | – |
| R7 | Bankų / draudikų atskyrimas (SIC 60–64) ir sprendimas D5 | 0 $ | Savininkas |
| R8 | 10-K skaidymo patikra didesnėje imtyje (`diag10k`, 50–100 įmonių) | 0 $ (SEC) | – |

## Šaltiniai

- [SEC – Accessing EDGAR Data](https://www.sec.gov/os/accessing-edgar-data) (≤ 10 užklausų/s, User-Agent)
- [SEC – Accessing EDGAR Data (fair access)](https://www.sec.gov/edgar/searchedgar/accessing-edgar-data.htm)
- [yfinance README](https://raw.githubusercontent.com/ranaroussi/yfinance/main/README.md) (nesusijęs su Yahoo; asmeniniam naudojimui)
- [Massive vs yfinance](https://massive.com/compare/massive-vs-yfinance.md) (Yahoo API sąlygų santrauka – trečiosios šalies)
- [EODHD – Personal use](https://eodhd.com/help/personal-use), [EODHD – Commercial use](https://eodhd.com/help/commercial),
  [EODHD – Terms and Conditions](https://eodhd.com/financial-apis/terms-conditions)
- [QuantRocket – Sharadar](https://quantrocket.com/pricing/data/sharadar) (be išlikimo šališkumo; licencijos ribojimai)
- [Nasdaq Data Link – pricing](https://help.data.nasdaq.com/article/568-how-much-does-nasdaq-data-link-data-cost-how-do-i-find-pricing)
