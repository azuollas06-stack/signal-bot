# InvestAI V4 – įgyvendinimo ataskaita

Šaka `investai-v4-size-neutral` (nuo V3 šakos). Galutinis paleidimas su užšaldymu: GitHub Actions **47412085743** (2026-12-04), duomenų versija `v4-e4f9cb507f54bffe-597a3c42`, kodas `398b642`, registracija `cdc9ac091a2c979b`. Visi skaičiai – iš `INVESTAI_V4_VALIDATION_RESULTS.md`, `…_FEATURE_ANALYSIS.md`, `…_PORTFOLIO_RESULTS.md`, `…_DATA_QUALITY.md` ir `out_v4/v4_results.json`, kuriuos sugeneravo šis paleidimas. V2 / V3 ataskaitos, 2022 holdout ir V3 snapshot'ai nepakeisti (tikrina apsaugos testai).

Žymėjimas: **[faktas]** – išmatuota; **[prielaida]** – mūsų pasirinkimas; **[tiriamasis]** – 2017–2021 m., kurie jau buvo matyti V3 metu.

---

## Atsakymas į pagrindinį klausimą

> Ar InvestAI geriau nei paprasta kapitalizacijos taisyklė atrenka būsimas multibagger įmones, lyginant panašaus dydžio įmones?

**Ne – tai neįrodyta.** Iš šešių iš anksto užregistruotų kriterijų neįvykdyti trys (C3 pastovumas, C4 nuosmukis, C6 likvidumas). Dar svarbiau – du „įvykdyti“ kriterijai pasirodė netvirti:

1. **Modelis gerai rikiuoja grupių viduje, bet tai nevirsta geresniais pasirinkimais.** [faktas] AUC dydžio kvintilių viduje (SN_AUC) – 0,601 vs dydžio taisyklės 0,497 (skirtumas +0,094, 95 % PI 0,040…0,143). Šis rezultatas stabilus. Bet:
   - SN_AUC daugiausia iš didžiausių įmonių (K4: 0,776), kuriose 3× beveik nebūna (3,1 %). Mažiausiose dviejose grupėse, kur multibagger'ių daugiausia (8–9 %), AUC tik 0,52–0,53.
   - 2019, 2020 ir 2021 m. modelio top 30 (6 iš kiekvienos dydžio grupės) turėjo **0–1 3× įmonę**. Gerais metais buvo 2017 ir 2018 (po 26,7 %).
2. **Atsitiktinis pasirinkimas grupių viduje yra toks pat geras.** [faktas] WG top 30 3× dažnis: modelis 11,3 %, **atsitiktinis 10,7 %**, dydžio taisyklė 4,7 %. Skirtumas su atsitiktiniu – +1,1 p. p. (PI −5,3…+7,3). C2 „įvykdytas“ tik todėl, kad dydžio taisyklė grupių viduje (mažiausios kiekvieno kvintilio įmonės) pati prastesnė už atsitiktinumą.
3. **Grąža po kaštų – blogesnė už atsitiktinį pasirinkimą.** [faktas] Metinis perbalansavimas 2018–2022 m. (WG top 30): modelis +4,7 % per metus, nuosmukis −61 %; atsitiktinis +19,5 %, nuosmukis −28 %; momentum +20,9 %; SPY +9,3 %; IWM +4,0 %.
4. **Viršūnės rezultatai labai jautrūs smulkiems duomenų skirtumams.** Ankstesnis tos pačios dienos paleidimas (47406621692) turėjo 10 eilučių daugiau (Yahoo grąžino šiek tiek kitokį kainų rinkinį). SN_AUC beveik nepasikeitė (0,6005 → 0,6014), bet WG top 30 3× dažnis pasikeitė 8,0 % → 11,3 %, o atsitiktinio – 5,3 % → 10,7 %. Tada neįvykdyti buvo C2, C3, C4, C5, C6. **Sprendimas abiem atvejais tas pats**, bet tai rodo, kad 150 pasirinkimų per 5 metus yra per maža imtis tvirtoms išvadoms apie top pasirinkimus.

Todėl, kaip reikalauja specifikacija, **sudėtingesnis produkcinis modelis ir V4 sąsaja nekuriami; V3 lieka produkcijoje; V4 Telegram neįjungtas.**

---

## 0 etapas – V3 auditas ir išsaugojimas

- Pradžios būsena: `v4/START.json` (commit, V3 duomenų versija, 8 V3 snapshot'ų ir 2022 holdout protokolo SHA-256).
- Architektūra ir patikra kode: `v4/V3_ARCHITECTURE_AUDIT.md`. Patvirtinta: PIT finansiniai duomenys, embargo, 2022 neįtraukimas, snapshot'ų nekeičiamumas. Rasta:
  - V3 portfelio nuosmukis skaičiuotas tik išlikusioms pozicijoms, o kaštai – nuo galutinės vertės (optimistiška). V4 tai daro kitaip.
  - Bootstrap PI per siauri (neįvertina metų šokų).
  - **Mano ankstesnis teiginys „V3 Telegram išjungtas“ buvo netikslus**: sujungus V3 į `main`, savaitinis V3 pranešimas įsijungs.
  - Savaitiniai V3 paleidimai perrašydavo V3 ataskaitas – **pataisyta**, dabar rašo į `reports/v3_runs/<data>/`.
  - 1 eilutė su neįtikėtina kapitalizacija (YUM 2016 m., 2,3·10¹⁶ $ – akcijų skaičiaus vienetų klaida). V3 ją naudojo, V4 pašalina ir užrašo.
- Išankstinė registracija: `v4/preregistration.json`. **Atvirai:** dėl `.gitignore` taisyklės (`*.json`) failas į Git pateko ne pirmuoju „registracijos“ commit'u, o vėliau (`2e0512f`) – vis dar **prieš bet kokį V4 skaičiavimą su realiais duomenimis** (pirmas paleidimas sustojo ties testais). Turinys nuo to laiko nekeistas (apsauga `prereg_unchanged`). Vienas patikslinimas (λ parinkimas ankstyviems metams) padarytas prieš bet kokį paleidimą ir pažymėtas `amendments`.

## 1 etapas – dydžiui neutralus tyrimas

- **Dydžio grupės** [faktas]: kvintiliai kiekvienai gruodžio 31 d. atskirai, iš tos dienos kapitalizacijos (apsauga `size_groups_pit`). Ribos, pvz., 2021 m.: 30 / 304 / 1 219 / 3 697 / 12 196 mln. $. Absoliučios grupės: < 100 mln. – 1 424 eilutės, 100–300 mln. – 1 692, 0,3–1 mlrd. – 2 816, 1–2 mlrd. – 1 987, 2–10 mlrd. – 4 323, > 10 mlrd. – 3 124.
- **3× dažnis pagal kvintilį**: 7,9 % / 7,0 % / 5,0 % / 3,0 % / 2,3 %. Dydis tikrai paaiškina didelę dalį skirtumų tarp grupių.
- **Metodai**:
  - A – be `log_mcap`. **Neneutralus**: likę požymiai atkuria dydį (R² 0,92).
  - B – procentiliai (data × kvintilis) viduje, be `log_mcap` ir `liq`. Pirminis. Požymiai dydžio neatkuria (R² < 0), **bet modelio balas vis tiek koreliuoja su mažesniu dydžiu (ρ −0,37)**, greičiausiai per trūkstamų duomenų žymes (mažos įmonės turi daugiau spragų). Tai dokumentuojama, ne slepiama. SN_AUC tai beveik neveikia, nes jis matuojamas grupių viduje.
  - R – rezidualizuota pagal dydį (koeficientai tik iš mokymo duomenų). Antrinis.
- **Rezultatai (3×)**: visi 6 algoritmai su B turi SN_AUC 0,598–0,641; po Holm korekcijos prieš dydį reikšmingi 16 iš 41 antrinių palyginimų (visi – 3× ir 5×; 10× – nė vienas). Prieš momentum ir kokybę SN_AUC taip pat didesnis, bet WG top 30 – ne (prieš momentum −0,6 p. p., PI −6…+7).
- **5×**: SN_AUC 0,660 vs 0,471; WG top 30 – 6,0 % vs 0,7 % (dydis) ir 3,3 % (atsitiktinis); 2019–2021 m. – 0 %.
- **10×**: tik 1 testo metai (2020), 14 teigiamų; SN_AUC 0,506 – signalo nėra.

## 2 etapas – Growth Detector

[faktas] Atpažįsta būsimą **verslo** augimą: TTM pajamos po metų ≥ 1,25× – SN_AUC 0,793. WG top 30 tikslumas 67,3 %, atsitiktinai – 26,7 %. Bet **akcijų 3× – ne**: SN_AUC 0,531. Daugiausia augimo prognozuojamas kvintilis turi **mažiausią** grąžos medianą (0,92× vs 1,23× lėčiausio). Rinka augimą jau būna įkainojusi. Organinio augimo atskirti tiksliai neįmanoma; įsigijimų intensyvumas (įsigijimų išlaidos / pajamos) turimas 79 % eilučių. Darbuotojų skaičius (dei) – tik 1 % eilučių, todėl praktiškai nenaudingas.

## 3 etapas – Financial Survival

- Tikslai atskirai. S1 – bankrotas. S2 – bankrotas arba išbraukimas be įsigijimo (pirminis). S3 – grąža ≤ 0,2× (tik su kainomis).
- Visata: visos tinkamos listinguotos įmonės, su kainomis ir be (17 396 eilutės). Todėl S1/S2 neturi išlikimo šališkumo.
- Požymiai: tik finansiniai santykiai be kainos ir be kapitalizacijos.
- [faktas] S2 AUC 0,695 (SN_AUC 0,677), S1 AUC 0,699. 30 saugiausių (6 per kvintilį) – žlugimų 0,7 % vs 3,5 % vidutiniškai; 30 rizikingiausių – 11,3 %.
- **Modelis veikia**, bet S3 (didelio akcijų kritimo) nenuspėja (AUC 0,44).

## 4 etapas – vertinimas ir nuosavybė

- **Vertinimas** [faktas]: pridėtas prie [dydis, momentum] logit modelio, SN_AUC +0,068 (PI 0,023…0,113), bet WG top 30 +1,3 p. p. (PI −4,7…+7,3). Kryžminė lentelė: pigios ir lėtai augančios – 7,6 % 3×, brangios ir greitai augančios – 7,3 %, vidutinės – 2,4–4,7 %. 3× labiau siejasi su kraštutinumais nei su „pigu“.
- **Insider** (SEC Form 3/4/5, 61 ketvirtis, 2,8 mln. įrašų, PIT pagal pateikimo datą): aprėptis 98,8 % eilučių, atviros rinkos pirkimai – 46 %. **Prieaugio nėra**: SN_AUC −0,005 (PI −0,013…+0,004). Pagal taisyklę („tik požymiai su prieaugiu“) būsimuose modeliuose jų nereikėtų.
- **Neintegruota, tik auditas** (žr. ROADMAP): institucinė nuosavybė (13F – nemokama, bet sudėtingas susiejimas), short interest (ilga istorija mokama), analitikų revizijos (mokama, mažos įmonės dažnai be analitikų).

## Požymių analizė

- [faktas] Iš 66 požymių po Holm korekcijos reikšmingi grupių viduje 8. Stipriausi: 12 mėn. volatilumas (SN_AUC 0,648), pelno pajamingumas (0,376 – nuostolingos dažniau tampa 3×), 12 mėn. nuosmukis (0,396 – giliau kritusios dažniau tampa 3×), EBITDA/EV, atstumas nuo 52 sav. žemumos. Daugelis jų – „loterijos“ savybės: jos didina ir 3×, ir sunkaus nuostolio tikimybę.
- Ablation: pašalinus bet kurią grupę, SN_AUC kinta ≤ 0,01. Augimo grupė pirminiam modeliui nepadeda (be jos – 0,611).
- 21 pora su |ρ| ≥ 0,8 (pvz., `ps`–`ev_sales` 0,95).

## 5 etapas – kombinuotas ir rizikos koreguotas

- **Kombinuotas** (logit ant GD, FS, vertinimo, momentum; svoriai iš mokymo duomenų): SN_AUC 0,578, WG top 30 – 7,3 %. Ne geriau už pirminį modelį. Ansamblis savaime nepranašesnis.
- **Rizikos koreguotas** (λ parinkti tik mokymo duomenimis; 2017 m. nevertinama – per mažai duomenų): sunkių nuostolių dalis tarp top 30 – 10,0 % vs pirminio 13,3 %. Bet naudingumas −0,025 vs atsitiktinio +0,017, grąžos mediana 0,96× vs atsitiktinio 1,19×. **Nepranašesnis.** Abu reitingai lieka atskiri ir nelygiaverčiai.

## 6 etapas – portfeliai

Visata – įmonės su kainomis. [faktas] Per 36 mėn. iš jų išbraukta 3,7 %, o visoje tinkamoje visatoje – 8,2 %. Todėl visos grąžos optimistinės.

| WG top 30 | Metinis perbalansavimas: CAGR po kaštų | Didž. nuosmukis | 36 mėn. kohortos: vidurkis / mediana / blogiausia | 3× | ≤ 0,2× |
|---|---|---|---|---|---|
| Size-Neutral Ranker | +4,7 % | −61 % | 1,58× / 1,13× / 0,54× | 11,3 % | 11,3 % |
| Dydžio taisyklė | +1,5 % | −43 % | 1,17× / 1,09× / 1,00× | 4,7 % | 6,7 % |
| Momentum | +20,9 % | −41 % | 1,36× / 1,34× / 0,71× | 9,3 % | 16,0 % |
| Atsitiktinis | +19,5 % | −28 % | 1,85× / 1,57× / 0,97× | 10,7 % | 6,7 % |
| Kokybė | +8,1 % | −27 % | 1,31× / 1,26× / 1,08× | 6,7 % | 4,7 % |
| V3 HGB | +13,5 % | −47 % | 1,70× / 1,09× / 0,86× | 12,7 % | 9,3 % |
| SPY / IWM | +9,3 % / +4,0 % | −24 % / −32 % | 1,47× / 1,25× | | |

Su likvidumo filtru (≥ 1 mln. $ per dieną): modelis +7,9 %, dydžio taisyklė +9,3 %, atsitiktinis +25,0 %. Top 10 / 50 ir „visos visatos“ režimai – `INVESTAI_V4_PORTFOLIO_RESULTS.md`. Mėnesinis perbalansavimas nevertintas: požymiai skaičiuojami tik metų pabaigai.

## 7 etapas – produktas

**Nekurtas.** Specifikacija leidžia jį kurti tik tada, kai tyrimas tai pagrindžia, o tyrimas to nepagrindė. V3 sąsaja nepakeista. V4 Telegram neįjungtas.

## 8 etapas – prospektyvus testavimas

- Užšaldytas modelis (tas pats, kas užregistruotas) įrašė du nekeičiamus snapshot'us į `prediction_snapshots/v4/`, su SHA-256 manifestu:
  - `2023-12-31_confirmatory` – 2 229 įmonės. Modelis mokytas tik 2012–2020 m. kohortomis, pirminio modelio maiša `341ed0e0ccc2e1d7`. 68 tinkamos įmonės be kainų įvertinti negalėjo – tai užrašyta.
  - `2026-11-30_live` – 2 459 įmonės, mokyta 2012–2021 m., maiša `2393dbadadd038d7`.
- Kiekvienoje eilutėje: CIK, tickeris, kapitalizacija, visi 66 požymiai, komponentų balai (augimas, išgyvenimas, vertinimas, momentum, rizika, duomenų kokybė), bendras ir rizikos koreguotas reitingas, trūkstami duomenys. Meta faile: modelių maišos, parametrai, mokymo metai, duomenų versija, commit, registracijos maiša, protokolas.
- Pastaba: pavadinimai – dabartiniai SEC pavadinimai (pvz., 2023 m. snapshot'e Glatfelter rodomas kaip „Magnera Corp“).
- V3 2026-11-30 snapshot'as nepakeistas.
- **2023 kohortos vertinimas** – vieną kartą, ne anksčiau kaip 2027-01-05 (K1–K4). Pagal registraciją net teigiamas rezultatas nebus „patvirtintas pranašumas“, nes tiriamieji C kriterijai neįvykdyti. Jis patikrins, ar SN_AUC radinys išlieka naujais duomenimis.

## Testai

`tests/test_v4.py` – 16 testų: dydžio grupės PIT, SN_AUC prieš gryną dydžio efektą, B transformacija, rezidualizavimas tik iš mokymo, embargo ir 2022, bootstrap ir determinizmas, Holm, V4 požymių PIT, verslo tikslas ≠ požymis, insider PIT, išgyvenimo etiketės, snapshot'ų nekeičiamumas, portfelio kaštai ir nutrūkusios pozicijos, λ tik iš mokymo, patvirtinamojo testo laukimas, registracijos ir V3 snapshot'ų apsauga. CI paleidžia V2 + V3 + V4 testus – iš viso 46; visi praeina. Realiame paleidime – 33 apsaugos patikros, visos ✅.

## Klaidos, rastos ir pataisytos per V4 (tik klaidos, ne modelio keitimai)

1. Eilutės su nebaigtine ar neįtikėtina kapitalizacija lūždavo dydžio grupavime – dabar pašalinamos ir užrašomos (1 eilutė).
2. Workflow neįrašydavo rezultatų, jei trūko bent vieno failo. Todėl pirmasis sėkmingas paleidimas (47398546985) neišliko; jo kriterijų sprendimas žurnale matomas tik iš log'o (C2–C6 neįvykdyti).
3. `.gitignore` neleido įrašyti registracijos JSON (žr. 0 etapą).

## Ką tai reiškia praktiškai

- Paprasta „rinkis mažiausias“ taisyklė dydžio grupių viduje neveikia: mažiausios kiekvienos grupės įmonės yra prastesnės už atsitiktines.
- Modelis grupių viduje ranguoja geriau nei atsitiktinumas, bet tik ten, kur multibagger'ių beveik nėra. Viršutinių pasirinkimų kokybė ir grąža nėra geresnės už atsitiktinį pasirinkimą tarp tokio pat dydžio įmonių.
- Patikimiausiai veikiantis komponentas – **Financial Survival** (žlugimo rizikos įvertinimas). Jis gali būti naudingas kaip įspėjimas, ne kaip grąžos prognozė.
- Ateities rizikos ir siūlomi darbai – `INVESTAI_V4_ROADMAP.md`.
