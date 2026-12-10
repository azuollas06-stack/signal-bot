# INVESTAI V7 – įgyvendinimo pasirengimas (specifikacija, ne įgyvendinimas)

- **Data:** 2026-12-10.
- **Pagrindas:** `INVESTAI_V7_RESEARCH_SPEC_DRAFT.md` (G0 kryptis patvirtinta 2026-12-10).
- **Statusas:** tik specifikacija. Šiame dokumente:
  - joks modelis nemokomas;
  - joks snapshot'as nevykdomas;
  - V7 kodas nerašomas;
  - duomenys neperkami.
- Kiekvienam svarbiam teiginiui nurodytas šaltinis.

## 1. Sąvokų atskyrimas (ar architektūra jų nepainioja)

| Sritis | Kintamasis | Kas tai | Kur V7 spec. |
|---|---|---|---|
| A. Verslo augimas | Pajamų augimas (`hg_biz_g12_v1`: TTM pajamos t+12 / t ≥ 1,25) | Įmonės veiklos rezultatas | V6 tikslas; V7 L2 balas |
| A′. Pelno augimas | EBIT / EPS augimas | Kitas kintamasis – **nelygus** pajamų augimui | V7 spec. neapibrėžtas (spraga) |
| B. Verslo kokybė | Marža, ROIC, FCF | Būklė, ne augimas | V6 `qv_q12_v1` (H1 neįtrauktas) |
| C. Akcijų grąža | Bendra 12 mėn. grąža (su dividendais ir delistingo grąža) | Investuotojo rezultatas | V7 L3 |
| C′. Perteklinė grąža | Grąža − etalonas (rinka arba charakteristikomis suderintas portfelis) | Santykinis rezultatas | V7 L3 |
| D. Rinkos lūkesčiai | Iš kainos išvestos **aproksimacijos** (EV/Sales, atvirkštinė DCF) | Ne tiesioginė prognozė | V7 L1 (patikslinta 2026-12-10) |
| D′. Augimo staigmena | Faktinis augimas − implikuotas augimas | Matuoja D, ne C | V7 L3 |
| E. Vertinimas | Daugikliai ir jų pokytis | Grąžos komponentas | V7 spec. neišskirtas (spraga) |

**Rasti painiojimo pavojai** (`INVESTAI_V7_RESEARCH_SPEC_DRAFT.md`):

1. **„Augimo staigmena“ lygina skirtingus dydžius.**
   - Faktinis augimas = **pajamų** augimas (g12).
   - Atvirkštinė DCF paprastai išveda **FCF** arba pelno augimą.
   - Kad atimtis turėtų prasmę, atvirkštinė DCF turi išvesti **pajamų** augimą, darant aiškią maržos prielaidą (3.3 sk.).
2. **Grąžos dekompozicija neišskirta.** Grąža ≈ pajamų augimas + maržos pokytis + daugiklio pokytis + dividendai. Teigiamas ryšys tarp balo ir grąžos gali kilti iš daugiklio plėtimosi (nuotaikos), o ne iš verslo augimo. V7.4 turi raportuoti dekompoziciją.
3. **Pelno augimas (A′) neapibrėžtas.** Siūloma: neįtraukti į V7.4 tikslų šeimą, kad ji nesiplėstų. Naudoti tik aprašomajai dekompozicijai.

## 2. V7.1 – perspektyvinis snapshot'as (2026-12-31 kohorta; paruošta, nevykdoma)

### 2.1 Duomenų kontraktas

| Laukas | Tipas | Taisyklė |
|---|---|---|
| `snapshot_id` | str | `v7s-2026-12-31-<kodo commit>-<duomenų SHA[:8]>` |
| `t` | date | 2026-12-31 (tik metų pabaiga) |
| `cik` | int | Unikalus kohortoje |
| Modelio požymiai | float / NaN | Tiksliai E2 `feature_lists.json` sąrašas ir eilė; tik užšaldytas V6.2 kodas |
| `score_<modelis>` | float | Tik užšaldyti E2 modeliai (`out_v6/h1_models`, manifestas `dc6eee5f…`) |
| `status_at_t` | str | Visatos ir tinkamumo būsena t datai (ne etiketė) |
| `feature_sha256`, `score_sha256` | str | Failų SHA |

### 2.2 Laiko žymų taisyklės

- **Požymiai:** tik faktai su `filed ≤ t`. Taisyklė vykdoma **dviem nepriklausomais keliais**: (a) užšaldytu kodu; (b) tuo pačiu kodu su `truncate_facts(s, t)`. Kiekvienai eilutei – jokių skirtumų (P1–P8, 2.3 sk.).
- **Paleidimo laikas:** po t, bet **iki** pirmųjų 2027 m. ketvirčio ataskaitų (rekomenduojama 2027-01-05…2027-01-20).
- **Įrašymas:** git commit su laiko žyma + SHA. Užrakinama iki 2028 m. įvertinimo.
- **8-K:** pagal `filing_date ≤ t`. Ataskaitos data nenaudojama.
- **Kainos:** šiam modeliui nereikalingos (modelio požymiai – tik SEC; E3 suvestinė `out_v6/h1_e3/e3_summary.json`, Q1). Tačiau Yahoo lemia, kurios eilutės patenka į lentelę (2.6 sk.).

### 2.3 SEC PIT patikros (pamoka iš E3)

- **E3 tikrintos:** P1–P7 (`v6/h1_e3.py` `pit_checks`).
- **Būtina papildyti:**
  - **P8 – V4 `extra()`:** E3 jo netikrino (spraga), o `eq_issue_assets` turi tokį patį 0 / NaN modelį kaip `n_quarters_hist` (`v4/features_v4.py` 126–127). Rezultatas – `out_audit/pit_v4_dev.json`.
  - **Visos eilutės, ne imtis** – snapshot'as nedidelis (~2 700 eilučių).

### 2.4 Modelio SHA manifestas ir užšaldyto E2 nuoroda

- **Snapshot'o manifeste:**
  - E2 manifesto SHA (`dc6eee5f…`);
  - kiekvieno modelio failo SHA;
  - požymių sąrašo SHA;
  - kodo commit;
  - `pip freeze` SHA;
  - duomenų šaltinių SHA.
- **Užkrovimas:** tik per `v6.h1_e2.deserialize` su SHA patikra. Nesutampa → snapshot'as nevykdomas.

### 2.5 Atkuriamumas ir audito pėdsakas

- **Šaltinių archyvavimas (pagrindinė A1 pamoka).** SEC bulk failai (`companyfacts.zip`, `submissions.zip`) keičiasi kasdien ir istorinių versijų nesaugo. E3 parodė:
  - V6.2 (2026-12-06) bulk kai kuriems emitentams turėjo per mažai 8-K;
  - Yahoo dingo vienos įmonės kainos.
- **Todėl snapshot'ui būtina:**
  - **išsaugoti naudotus bulk failus**: SHA + saugojimas ne trumpiau kaip iki įvertinimo, pvz., GitHub release asset arba išorinė saugykla – savininko sprendimas;
  - apskaičiuotą lentelę įrašyti į git (be etikečių).
- **Dvi nepriklausomos kopijos (kaip E2):**
  - požymiai ir balai turi sutapti bitų tikslumu;
  - modelio kaita (CatBoost GUID) netaikoma – modeliai neperskaičiuojami.

### 2.6 Trūkstamų duomenų taisyklės

- Trūksta → NaN, niekada 0.
- **Žinomos išimtys užšaldytame kode** (2.3 sk.) dokumentuojamos ir naudojamos taip pat, kaip mokyme. Jų nekeičiant, nes keistųsi įvesties semantika (C1, `INVESTAI_A1_C1_DECISION_PACK.md`).
- **Yahoo eilučių praradimas:** jei kainų užklausa negrąžina duomenų tickeriui, kuris turi aktyvų SEC listingą, žurnale įrašoma, o užklausa kartojama 2 kartus. Galutinis neatitikimas → eilutė pažymima `price_fetch_failed`, ne tyliai atmetama.

### 2.7 Išvesties schema ir klaidų valdymas

- **Išvestis:**
  - `out_v7/snapshots/2026-12-31/` – `features.csv.gz`, `scores.csv.gz`, `manifest.json`, `checks.json`;
  - jokių etikečių;
  - jokių viešų reitingų.
- **Bet kuri kritinė patikra nepraėjo** (SHA, PIT, unikalumas, kopijų sutapimas) → snapshot'as **neįrašomas**, `checks.json` su priežastimi, savininkui – ataskaita.
- Kartoti galima tik iki pirmųjų ketvirčio ataskaitų. Po to – „su nuokrypiu“.

## 3. Rinkos lūkesčių aproksimacijos (deterministinės formulės)

**Bendros taisyklės:**
- Visos įvestys – PIT (`filed ≤ t`; kaina – paskutinė prekybos diena ≤ t).
- Finansinės įmonės (`fin_class` bank / insurer) – neskaičiuojama.
- Trūksta → NaN.

### 3.1 EV/Sales

| Elementas | Specifikacija |
|---|---|
| Įvestys | Kaina P_t; akcijų skaičius (naujausias dei / us-gaap, filed ≤ t, ≤ 400 d.); skola (ilgalaikė + trumpalaikė); pirmenybinės akcijos; mažumos dalis; grynieji ir trumpalaikės investicijos; TTM pajamos |
| Formulė | EV = P_t · Shares + Debt + Pref + MinInt − Cash; EV/Sales = EV / Rev_TTM |
| Prielaidos | Balanso reikšmės – naujausios ≤ t; trūkstama pref. / mažumos dalis = 0 **tik** jei įmonė jų niekada neraportavo iki t (ne vėlesnių faktų pagrindu – E3 pamoka) |
| PIT | Visi faktai `filed ≤ t`; kaina ≤ t |
| Kraštutiniai atvejai | Rev ≤ 0 → NaN; EV ≤ 0 → NaN + žyma; TTM senesnis nei 200 d. → NaN; kelios akcijų klasės → suma, jei yra; kitaip NaN |
| Interpretacija | Santykinis įvertinimas; atspindi ir maržas, riziką, sektorių. **Ne** augimo prognozė |

### 3.2 EV/EBIT

| Elementas | Specifikacija |
|---|---|
| Formulė | EV / EBIT_TTM (operacinis pelnas) |
| Kraštutiniai atvejai | EBIT ≤ 0 → NaN + indikatorius `ebit_nonpos` (neigiami daugikliai neinterpretuojami) |
| Interpretacija | Pelningumo pagrindu; nelygintinas tarp sektorių be normalizavimo |

### 3.3 Atvirkštinė DCF – implikuotas pajamų augimas

| Elementas | Specifikacija |
|---|---|
| Įvestys | EV_t (3.1); Rev_0 = Rev_TTM; FCF maržos prielaida m; diskonto norma r; horizontas N; galutinis augimas g∞ |
| Formulė | Rasti g*: EV_t = Σₖ₌₁..ₙ [Rev_0 (1+g)ᵏ · m] / (1+r)ᵏ + [Rev_0 (1+g)ᴺ (1+g∞) · m / (r − g∞)] / (1+r)ᴺ |
| Sprendimas | Bisekcija g ∈ [−0,5; 1,0]; jei šaknies nėra – `no_root_low` / `no_root_high` (ne kraštinė reikšmė) |
| Prielaidos (registruojamos iš anksto) | N = 5; g∞ = 2,5 %; r ∈ {8 %, 10 %, 12 %}; m ∈ {įmonės 3 m. FCF maržos mediana ≤ t, sektoriaus mediana t datai}. **Pagrindinis variantas** – r = 10 %, m = sektoriaus mediana; kiti – jautrumui |
| PIT | Kaip 3.1; sektoriaus mediana – tik tos pačios datos įmonės |
| Kraštutiniai atvejai | m ≤ 0 → NaN (DCF neapibrėžta); r ≤ g∞ neleidžiama; EV ≤ 0 → NaN |
| Interpretacija | **Modelio išvestinė aproksimacija.** g* rodo augimą, kuris *pagal pasirinktas prielaidas* pateisintų kainą. **Tai nėra tiesioginė rinkos prognozė.** Kiekviena išvada turi išlikti ≥ 2 iš 3 r verčių ir abiem m variantais |

### 3.4 Lūkesčių jautrumas ir palyginimas su rinka / sektoriumi

- **Jautrumo lentelė:** g* kiekvienai (r, m) porai. Pateikiama mediana ir tarpkvartilinis plotis.
- **Palyginimas:**
  - procentilis tos pačios datos × sektoriaus viduje (kaip `v6/features_v6.cross_sectional`, tik tos pačios t eilutės);
  - santykis su įmonės 5 m. EV/Sales mediana (tik ≤ t kainos).
- **Augimo staigmena:** g12_faktinis − g*₁ₘ. Čia g*₁ₘ – vienų metų implikuotas augimas, imant pirmų metų g* iš tolygaus N metų kelio. Interpretuojama tik su jautrumo juosta.

## 4. V7.4 – istorinės validacijos preregistracijos projektas

| Elementas | Siūlymas |
|---|---|
| Kohortos | 2012–2021 (kūrimas). H1 2023–2024 – tik po E4 ir tik aprašomai |
| Etalonai | B0 rinka; B1 augimo tęstinumas (`last_growth` rangas, pirminis); B2 EV/Sales (atvirkštinis rangas) ir g*; B3 standartiniai veiksniai (dydis, B/M, 12–1 momentum, pelningumas, investicijos); B4 = B1 rangas − B2 rangas; B5 konsensusas – tik jei licencijuota |
| Tikslai | (1) 12 mėn. bendra grąža su delistingo grąža; (2) perteklinė prieš MKT; (3) perteklinė prieš charakteristikomis suderintą portfelį (dydis × B/M × momentum kvintiliai); (4) augimo staigmena (aprašomai) |
| Pašalinimas (purging) ir embargo | Mokymas tik su kohortomis, kurių 12 mėn. grąžos langas baigėsi iki testo datos. **Embargo = horizontas + 1 m.** (kaip projekto taisyklė, nemažinama) |
| Statistika | Rangų IC kohortos viduje (metų vidurkis – pirminis); Fama–MacBeth su HAC; kvintilių skirtumas; blokinis bootstrap pagal kohortos metus (≥ 2 000); įmonių klasterių jautrumas |
| Daugkartiniai testai | Holm per iš anksto užregistruotą šeimą (pirminis rodiklis × tikslai 2–3 × etalonai B1, B4); aprašomieji – už šeimos ribų |
| Sandorių kaštai | 50 ir 100 b. p. vienai krypčiai × faktinė apyvarta; likvidumo filtras (kaina ≥ USD 5, apyvarta – kohortos 20-as procentilis) |
| Išbrauktųjų aprėptis | D1 vartai (`v6/d1_gate.py`). Nepraėjus – rezultatai tik „išlikusiųjų viršutinė riba“; investicinė išvada negalima |
| Priėmimo kriterijai | Kaip V7 spec. G3: Fama–MacBeth balo koeficientas su B1–B3 kontrolėmis > 0 (PI apatinė riba > 0, Holm); IC prieš B1 ir B4 > 0; kvintilių skirtumas > 0 ≥ 70 % kohortų ir ne tik 2020–2021; išlieka visuose D1 scenarijuose ir po kaštų |
| Stabdymo taisyklė | Nepraėjus – „investicinės vertės neįrodyta“; tam pačiam signalui derinimas negalimas |

## 5. Blokatoriai ir priklausomybės

| # | Blokatorius | Ką blokuoja |
|---|---|---|
| 1 | D1 (išbrauktųjų kainos ir delistingo grąža) | V7.4 investicinę išvadą (ne V7.1) |
| 2 | Savininko sprendimas dėl šaltinių archyvavimo vietos | V7.1 atkuriamumą |
| 3 | P8 (V4 `extra()` PIT) rezultatas ir sprendimas | V7.1 patikras |
| 4 | Savininko leidimas V7 kodui | Viską |

**Išvada:** V7.1 techniškai pasiruošęs specifikacijos lygiu. Įgyvendinimas, testai ir paleidimas ~2027-01-05…20 – tik su leidimu. Laiko rezervas – mažas.
