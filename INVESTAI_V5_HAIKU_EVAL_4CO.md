# INVESTAI V5 – Claude Haiku 5.5 vertinimas, 4 bendrovės (užklausa research-prompt-1.1)

Tyrimo data: 2026-12-05. Modelis: `claude-haiku-5-5`. Variklis: v5-research-engine-1.8.
Ataskaitos užšaldytos: `research_registry/{MO_764180,SNOW_1640147,JPM_19617,PLUG_1093691}/2026-12-05/v1`.
Produkcija, Telegram, main – nekeista.

## 1. Kaina ir tokenai

| Bendrovė | Profilis | Įvestis | Išvestis | Kaina |
|---|---|---|---|---|
| MO | brandi, dividendai, skola, neigiamas kapitalas | 22 806 | 15 750 | $0,0102 |
| SNOW | augimas, nuostolis, didelis SBC | 27 052 | 17 614 | $0,0115 |
| JPM | bankas | 23 523 | 14 806 | $0,0098 |
| PLUG | „degina“ pinigus | 23 564 | 10 486 | $0,0076 |
| **Iš viso** | | | | **$0,0390** |

Papildomai: pirmas PLUG paleidimas (~$0,008) apmokėtas, bet ataskaita ir apskaitos įrašas prarasti dėl git konflikto
(4 paleidimai vienu metu – mano klaida; vėliau leista po vieną). Šio kvietimo `data_v5/ai_usage.json` neturi.
Visa AI išlaidų suma iki šiol ≈ $0,077.

## 2. Teiginiai

| | MO | SNOW | JPM | PLUG | Iš viso |
|---|---|---|---|---|---|
| Priimta (be K) | 8 | 22 | 12 | 17 | 59 |
| Paneigimo sąlygos (K) | 6 | 5 | 3 | 4 | 18 |
| Atmesta | 6 | 3 | 2 | 1 | 12 |
| – iš jų dublikatai | 1 | 0 | 0 | 0 | 1 |
| Išmesti neišspręsti klausimai | 1 | 1 | 1 | 0 | 3 |
| Scenarijai bear/base/bull | 3/3 | 3/3 | 3/3 | 3/3 | |

Palyginimas su AXON v8 (užklausa 1.0): ten 11 iš 32 priimtų AI teiginių tik kartojo deterministinius skaičius, E ir H buvo tušti.
Dabar dublikatų beveik nėra (1), E, G ir H užpildyti visose 4 ataskaitose, 73 % priimtų teiginių – ANALYST_INTERPRETATION.

## 3. Atmetimų teisingumas (12)

| Priežastis | Kiek | Vertinimas |
|---|---|---|
| Tikras dublikatas (MO I) | 1 | teisinga |
| Išvestinis skaičius, nėra įrodymuose (MO: 2024 FCF ≈ 8,6 mlrd.; bendrojo ir veiklos pelno tarpo augimas ≈ 1,5 mlrd.) | 2 | skaičiai teisingi, bet atmesti pagal griežtą taisyklę (taip suprojektuota) |
| „Duomenų nėra“ klaidingai laikytas prieštaravimu | 6 | **validatoriaus klaida** – žodžiai „savikaina“, „kainodara“, „P/E“ kitame sakinyje sukėlė atmetimą, nors teiginiai teisingi |
| Sąrašas „2025-12-11, 2026-01-29, …“ perskaitytas kaip vienas skaičius | 1 | **validatoriaus klaida** (MO 8-K datos teisingos) |
| Tyrimo data tekste (2026-12-05) laikyta nepagrįstu skaičiumi | 1 | **validatoriaus klaida** (PLUG kaina 1,09 $ teisinga) |
| „nuo 469,32 iki 343,34 mlrd. $“ – pirmam skaičiui nepritaikytas mastelis | 1 | **validatoriaus klaida** (JPM skaičiai teisingi) |

Išmesti 3 neišspręsti klausimai – visi trys iš tikrųjų teisingi (validatoriaus klaida, ta pati kaip aukščiau).
Išvada: validatorius pernelyg griežtas ne ten, kur reikia – 9 iš 12 atmetimų ir 3 iš 3 išmetimų klaidingi. Klaidingų faktų jis nepraleido.

## 4. Faktinės klaidos priimtuose teiginiuose (rankinė patikra, 59 teiginiai)

| Bendrovė | Teiginys | Tikrovė |
|---|---|---|
| SNOW E | nuosavas kapitalas sumažėjo „labiau nei vien dėl grynojo nuostolio“ | sumažėjo 1,08 mlrd., nuostolis 1,33 mlrd. – sumažėjo **mažiau** |
| PLUG G | „pajamų augimas be bruto pelno augimo“ | bendrasis pelnas pagerėjo nuo −624,9 iki −242,0 mln. $ |
| PLUG E | „didžioji dalis nuostolio atrodo piniginė“ | CFO −536 mln., grynasis nuostolis −1,63 mlrd. – didžioji dalis **nepiniginė** (SBC maža, bet kitos nepiniginės eilutės didelės) |
| PLUG E | bendrasis pelnas neigiamas, „nes savikaina sumažėjo mažiau nei galėtų lemti pajamų dinamika“ | painus priežastinis aiškinimas; praleistas didelis pagerėjimas |
| MO H (smulki) | „santykinai aukštas P/E“ (18,3) | palyginimo bazės pakete nėra – nepagrįstas vertinimas |
| SNOW E (smulki) | debesijos sąnaudų šuolis dėl „investicijų į reguliuojamus segmentus“ | įrodymuose minimi tik regioniniai diegimai |

4 aiškios klaidos iš 59 (≈ 7 %), visos – **krypties ar palyginimo klaidos interpretacijose**. Skaičių patikra jų pagauti negali
(skaičių juose nėra arba jie teisingi). Tai pagrindinė likusi kokybės problema.

## 5. Skyrių kokybė

- **MO** – stiprūs E (pinigų konversija dėl pelno kritimo), F (likvidumas, neigiamas kapitalas), D (dažni 5.02). G silpnas:
  vienas teiginys – metateiginys pažymėtas VERIFIED_FACT, o pajamų kritimas (−3,1 %) G neanalizuotas. A teisingai nurodo, kad verslo teksto nėra.
- **SNOW** – geriausia ataskaita: G (veiklos svertas beveik nulinis), H (FCF − SBC < 0), E (debesijos sąnaudų dalis 67→65→71 %),
  F (68 % pajamų – grupė, ne vienas klientas). Viena faktinė klaida E.
- **JPM** – teisingai neperkėlė gamybinės įmonės rodiklių bankui; D (išmokos/pelnas 57 %→84 %), E, H (laiko neatitikimas tarp kainos ir pelno). G silpnas (nėra segmentų duomenų).
- **PLUG** – F stiprus (vandenilio įrenginiai + pinigų srautas), H teisingas (žemas P/S nereiškia pigumo). E ir G – 3 klaidos.

## 6. Variklio (deterministinės dalies) klaidos, kurias pastebėjo AI

1. **MO** – paimtas 10-K/A (pakeitimas su tik priedais), o ne originalus 10-K → verslo, rizikų ir MD&A teksto nėra.
   `available_data.annual_report_text` vis tiek rodė „yra“.
2. **PLUG** – 10-K punktų skaidymas klaidingas: „Item 1“ ištraukos yra parašai, įgaliojimai ir auditoriaus išvada.

Abiem atvejais Haiku teisingai pasakė, kad verslo aprašymo nėra – tai geras ženklas.

## 7. Siūlomi pataisymai (nemokami, su testais; ataskaitų nekeičia)

1. Validatorius: „duomenų nėra“ tikrinti tik tame pačiame sakinyje ir tik konkrečioms frazėms (rinkos kaina, kapitalizacija, vertinimo daugikliai).
2. Skaičių skaitymas: kablelis su tarpu skiria skaičius; ISO datos tikrinamos kaip datos (turi būti įrodymuose arba lygios tyrimo datai); „nuo X iki Y mlrd.“ – mastelis abiem.
3. Krypties patikra: interpretacijoje „X augo/krito/pagerėjo“ žinomiems rodikliams lyginama su deterministinėmis reikšmėmis; prieštaravimas → atmetama.
4. 10-K pasirinkimas: originalus 10-K pirmenybėje prieš 10-K/A; `annual_report_text` – pagal rastus punktus (1, 1A, 7).
5. 10-K punktų skaidymas: neimti skyriaus su parašais ar auditoriaus išvada kaip „Item 1“.
6. Deterministinis variklis: pridėti praėjusių metų FCF (kad pagrįsta AI analizė nebūtų atmesta).
7. Workflow: neleisti lygiagrečių paleidimų prarasti rezultatų (vienas tickerių sąrašas vienu paleidimu).

Pataisymus galima patikrinti nemokamai – pervertinant šių 4 ataskaitų užšaldytus AI atsakymus (be naujų kvietimų).

## 8. Pataisymai atlikti (validatorius ai-validator-1.2, variklis v5-research-engine-1.9)

Visi 7 punktai įgyvendinti, testai 130/130. Užšaldytos ataskaitos nekeistos; mokamų užklausų nebuvo.

**Pakartotinis užšaldytų AI atsakymų įvertinimas nauju validatoriumi** (fcf_prev imituotas pagal variklį 1.9):

| | Priimta (buvo) | Atmesta (buvo) | Išmesta klausimų (buvo) |
|---|---|---|---|
| MO | 11 (8) | 3 (6) | 1 (1) |
| SNOW | 25 (22) | 0 (3) | 0 (1) |
| JPM | 14 (12) | 0 (2) | 0 (1) |
| PLUG | 17 (17) | 1 (1) | 0 (0) |

- Teisingi, bet anksčiau atmesti teiginiai dabar priimami (MO kapitalo grąžinimas su 2024 FCF, MO E ir H, SNOW C/E/H, JPM E/G, PLUG kaina).
- Likę atmetimai pagrįsti: MO 8-K datų ir I skyriaus teiginiai – dublikatai; MO „≈ 1,5 mlrd.“ – išvestinis skaičius, kurio nėra įrodymuose.
- Krypties patikra pagavo PLUG G klaidą („be bruto pelno augimo“). SNOW E (dydžio palyginimas) ir PLUG E („nuostolis piniginis“) –
  ne krypties klaidos, jų automatiškai pagauti nepavyksta; lieka rankinės peržiūros sritis.
- MO išmestas klausimas lieka, nes užšaldytoje ataskaitoje 10-K/A priedų eilutės pažymėtos kaip „Item 1“. Naujuose paleidimuose to nebus.

**10-K patikra realiais SEC duomenimis** (`mode=diag10k`, be AI, be įrašų):

| | Pasirinkta | Item 1 | Item 1A | Item 7 | Item 8 |
|---|---|---|---|---|---|
| MO | 10-K (ne 10-K/A) | 23 tūkst. simb., verslo tekstas | 69 tūkst. | 148 tūkst. | 212 tūkst. |
| PLUG | 10-K | 40 tūkst., verslo tekstas (ne parašai) | 163 tūkst. | 117 tūkst. | F puslapiai, 229 tūkst. |
| SNOW | 10-K | 52 tūkst. | 165 tūkst. | 81 tūkst. | 189 tūkst. |
| JPM | 10-K | 5 tūkst. | 5 tūkst. | tik nuoroda | F puslapiai |
| AXON | 10-K | 37 tūkst. | 119 tūkst. | 48 tūkst. | 159 tūkst. |

Žinomas apribojimas: JPM 10-K MD&A pateikia ne 7 punkte, o kitoje dokumento vietoje (kryžminė nuoroda) – MD&A ištraukų nebus.

**Workflow:** kiekvienas paleidimas ima naujausią šakos būseną; vieno tickerio klaida nestabdo kitų; rezultatai visada įkeliami
kaip atsarginė kopija (30 d.). GitHub eilėje laiko tik vieną laukiantį paleidimą, todėl kelias bendroves reikia leisti vienu
paleidimu (tickeriai per kablelį).

## 9. Pakartotinis paleidimas (v2: variklis 1.9, validatorius 1.2)

Ataskaitos užšaldytos: `research_registry/<TICKER>/2026-12-05/v2`. Vienas paleidimas visoms 4 bendrovėms – be konfliktų.

| | Įvestis | Išvestis | Kaina | Priimta (v1) | Atmesta (v1) |
|---|---|---|---|---|---|
| MO | 29 002 | 17 106 | $0,0115 | 20 (8) | 1 (6) |
| SNOW | 27 212 | 17 326 | $0,0114 | 20 (22) | 1 (3) |
| JPM | 20 478 | 17 223 | $0,0107 | 11 (12) | 4 (2) |
| PLUG | 25 843 | 15 275 | $0,0102 | 20 (17) | 4 (1) |
| **Iš viso** | | | **$0,0437** | 71 (59) | 10 (12) |

Visa AI išlaidų suma iki šiol ≈ $0,12.

**MO ir PLUG su tikru 10-K tekstu** – A, B, C skyriai dabar turiningi (MO: produktų kategorijos, FDA reguliavimas, du klientai 23 % ir 19 %
pajamų; PLUG: vertikali integracija, platus konkurentų ratas, vandenilio tiekimo rizika).

**Atmetimai (10):** 5 pagrįsti (2 dublikatai, išgalvota diena „2026-11-30“, supainiotos 8-K datos, neegzistuojantis įrodymo ID);
3 – teisingi išvestiniai skaičiai (JPM išmokos 34→48 mlrd. ir 57 %→84 % pelno, JPM grynoji marža 32,9 %→31,3 %, SNOW CFO ir veiklos
rezultato tilto likutis ≈ 0,8 mlrd.), atmesti pagal taisyklę; 2 – klaidingi „duomenų nėra“ („P/E nėra prasmingas“,
„nėra interpretuojamas“) – **pataisyta** po paleidimo.

**Faktinės klaidos (rankinė patikra, 71 teiginys): skaičių ar krypties klaidų nerasta** (v1 – 4). Likę silpnumai – logika ir kalba:
PLUG E „pagerėjo, nors savikaina sumažėjo“ (turėtų būti „nes“), PLUG E apie SBC ir pinigų deginimą – painus samprotavimas,
PLUG G „veiklos sverto nematyti“ (veiklos nuostolis sumažėjo 0,55 mlrd. – diskutuotina), SNOW H „kaina atrodo aukšta“ be palyginimo,
SNOW C – gramatiškai sugadintas sakinys.

**JPM** – šiame paleidime 10-K tekstas dar buvo silpnas (JPM kiekviename puslapyje kartoja „Part I“ antraštę, kuri nutraukdavo punktą).
Pataisyta po paleidimo: dabar Item 1 – 39 tūkst. simb., Item 1A – 112 tūkst. simb. (patikrinta `diag10k`).

**Kitas siūlomas žingsnis:** leisti AI naudoti tik iš anksto apibrėžtus, variklio apskaičiuotus išvestinius skaičius (pokyčiai %,
maržos, išmokos / pelnas, išmokos / FCF, CFO ir veiklos rezultato skirtumas, FCF − SBC). Taip nebūtų atmetama teisinga analizė,
o atsitiktinis skaičius nepraeitų (sąrašas baigtinis, ne bet kokios kombinacijos).

## 10. Trečias paleidimas (v3: išvestiniai rodikliai, užklausa 1.2, validatorius 1.3)

Pilna ataskaita – `INVESTAI_V5_DERIVED_METRICS_VALIDATION.md`. Santrauka:

| | v1 | v2 | v3 |
|---|---|---|---|
| Priimta / atmesta | 59 / 12 | 71 / 10 | 86 / 7 |
| Teisingi, bet atmesti | 11 | 5 | 3 |
| Klaidos priimtuose (iš jų skaičių / palyginimo) | 4 (2) | 0 (0) | 2 (2) |
| Išvestinių rodiklių naudojimas | – | – | 43 % teiginių, 68 % interpretacijų |
| Kaina | $0,0390 | $0,0437 | $0,0445 |

- Haiku cituoja išvestinių rodiklių ID (visi galiojantys), bet reikšmių į tekstą beveik nerašo – rašo žodinius palyginimus.
- JPM: rodikliai 57,49 % ir 84,52 % teisingi; Haiku nerašė „84 %“, bet viename teiginyje teigė, kad išmokos „viršijo grynąjį pelną“
  (klaida, cituojant 84,5 % rodiklį). MO: „savikaina mažėjo labiau“ prieštarauja cituotiems absoliutiems pokyčiams.
- Rekomendacija: reikalauti reikšmės tekste ir tikrinti žodinius palyginimus pagal cituotus rodiklius; tada vienas kontrolinis paleidimas.

## 11. Pataisymai po v3 (užklausa 1.3, validatorius 1.4) – be mokamų užklausų

Reikšmė tekste privaloma, žodiniai palyginimai tikrinami pagal apskaičiuotus rodiklius, neprieinamą rodiklį galima cituoti tik aiškinant,
datos žodžiais tikrinamos kaip datos. Ant užšaldytų v1–v3 atsakymų: pažymėtos visos 4 žinomos palyginimų / krypties klaidos (v3: 2, v1: 2),
klaidingų žymėjimų 0 (v2 – 0 iš 54). Testai 148/148. Detalės – `INVESTAI_V5_DERIVED_METRICS.md`, 9 skyrius.

## 12. Kontrolinis paleidimas v4 (užklausa 1.3, validatorius 1.4)

JPM, MO, SNOW – $0,0390; PLUG nevykdytas (suveikė $0,05 riba). Haiku rašo reikšmes ir cituoja ID: 25 teiginiai su skaičiais, 0 skaičių ar
palyginimo klaidų; JPM sakinys „84,5 % grynojo pelno, kai 2024 m. buvo 57,5 %“ – teisingas. 4 teisingi teiginiai atmesti (validatoriaus
spragos), SNOW variklio koncentracijos klaida. Detalės – `INVESTAI_V5_DERIVED_METRICS_VALIDATION.md`, 2 dalis.
