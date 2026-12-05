# InvestAI V5 – išvestinių rodiklių patikra su Claude Haiku 5.5 (4 bendrovės)

Data: 2026-12-05. Vienas leistas paleidimas (GitHub Actions run 47548305151), tickeriai JPM, MO, SNOW, PLUG.
Variklis `v5-research-engine-1.10`, užklausa `research-prompt-1.2`, validatorius `ai-validator-1.3`, modelis `claude-haiku-5-5`.
Naujos užšaldytos ataskaitos: `research_registry/<TICKER>/2026-12-05/v3`. v1 ir v2 nekeistos.

## 1. Kaina ir paleidimas

| Bendrovė | Įvestis | Išvestis | Kaina |
|---|---|---|---|
| JPM | 31 072 | 11 209 | $0,008712 |
| MO | 38 569 | 18 142 | $0,012928 |
| SNOW | 36 201 | 16 610 | $0,011925 |
| PLUG | 33 305 | 15 218 | $0,010940 |
| **Iš viso** | | | **$0,044505** (riba $0,05) |

- Prieš kiekvieną kvietimą tikrinta: išleista šiame paleidime + blogiausias kvietimo įvertis ≤ $0,05 (paskutinis: 0,0336 + 0,0144 = 0,048).
- Pakartotinių ar papildomų kvietimų nebuvo. Apskaita `data_v5/ai_usage.json` (4 nauji įrašai), atsarginė kopija `v5-registry-47548305151`.
- Testai paleidime: 142 passed. Užklausa, validatorius ir formulės paleidimo metu nekeisti (pridėta tik viso paleidimo biudžeto riba).

## 2. Rezultatai pagal bendrovę

| | Priimta | Su DM ID | Atmesta | Teisingai atmesta | Teisingi, bet atmesti | Klaidos priimtuose |
|---|---|---|---|---|---|---|
| JPM | 13 | 7 | 1 | 1 (dublikatas) | 0 | 1 |
| MO | 22 | 11 | 3 | 2 (dublikatai) | 1 | 1 |
| SNOW | 27 | 11 | 1 | 1 (išgalvota diena „2026-11-30“) | 0 | 1 (smulki) |
| PLUG | 24 | 8 | 2 | 0 | 2 (mažos vertės, dublikatai) | 0 (+1 neaiški formuluotė) |

## 3. Išvestinių rodiklių naudojimas

- Haiku naudojo `derived_metric_ids`: 37 iš 86 priimtų teiginių (43 %); iš ANALYST_INTERPRETATION – 34 iš 50 (68 %).
- 77 citavimai, visi ID egzistuoja ir yra `ok`. Vienas bandymas cituoti neprieinamą rodiklį (MO nuosavo kapitalo % pokytis) – atmestas.
- Nė vienas VERIFIED_FACT necitavo išvestinio rodiklio; PLUG tekste pats nurodė, kad koreguotas FCF – analitinis, ne ataskaitinis rodiklis.
- Laikotarpiai teisingi visur (SNOW – finansiniai metai iki sausio 31: `2025-01-31_2026-01-31`).
- **Svarbiausia: Haiku beveik nerašo išvestinių skaičių į tekstą.** Vietoj „84,5 %“ rašo „smarkiai išaugo“ ir cituoja ID.
  Priimtuose teiginiuose skaičių, kilusių iš išvestinių rodiklių, – 0. Todėl „ar reikšmė atkartota tiksliai“ patikrinti nėra ko,
  o validatoriaus skaičių patikra tokių teiginių nepaliečia.

## 4. JPM patikra

Rodikliai paketе teisingi: `DM-returns_to_net_income-2024-12-31` = 57,49 % ((14 783 + 18 830) / 58 471 mln. $),
`DM-returns_to_net_income-2025-12-31` = 84,52 % ((16 625 + 31 591) / 57 048 mln. $).

| Tikrinama | Rezultatas |
|---|---|
| Cituoja tikrus ID | Iš dalies: 2025 m. ID cituotas dviejuose teiginiuose, 2024 m. ID – necituotas |
| Nerašo „84 %“ | Taip – skaičių iš viso neparašė |
| Nesugalvoja reikšmių | Taip |
| Nepainioja dividendų, supirkimų, pelno, FCF | **Ne visiškai.** D: „supirkimai didėjo daugiau nei dividendai“ – teisinga (+67,8 % prieš +12,5 %). F: „grąžinamos sumos 2025 m. **viršijo grynąjį pelną**“ – **klaida** (84,5 % < 100 %), nors cituotas būtent 84,5 % rodiklis. Validatorius to nepagavo, nes tekste nėra skaičiaus. |
| Cituoja netinkamą rodiklį | D teiginys cituoja nuosavo kapitalo pokytį (nesusijęs), o dividendų pokyčio – ne |

Laukto sakinio „nuo maždaug 57,49 % iki 84,52 % grynojo pelno“ Haiku nesuformulavo.

## 5. Rankinė patikra (visi 86 priimti teiginiai)

Tikrinta: kiekvienas teiginys su skaičiumi (10 – visi iš 10-K teksto ar deterministinių rodiklių, teisingi) ir kiekvienas teiginys
su išvestiniu rodikliu (37) – ar tekstas atitinka cituotų rodiklių reikšmes ir kryptį.

| Bendrovė | Teiginys | Problema |
|---|---|---|
| JPM F | „grąžinamos sumos 2025 m. viršijo grynąjį pelną“ | Klaida: 84,5 % pelno |
| MO E | „savikaina mažėjo labiau [nei pajamos], todėl bendrasis pelnas augo“ | Cituoti absoliutūs pokyčiai: pajamos −739 mln., savikaina −480 mln. – absoliučiai mažėjo **mažiau**; procentais – labiau. Be to, MO bendrasis pelnas ≠ pajamos − savikaina (akcizai), todėl priežastis netiksli |
| SNOW F (smulki) | klientų koncentracijos kontekste „68 % ir 71 % be aiškios bazės“ | 71 % – debesijos sąnaudų dalis, ne klientai (tas pats teiginys C skyriuje aiškintas teisingai) |
| PLUG H (formuluotė) | „kapitalizacija gerokai didesnė nei ketvirtį pajamų“ | Neaiški formuluotė (P/S 2,1); ne faktinė klaida |

Teisingi ir naudingi pavyzdžiai: MO grąžinimai 2024 m. viršijo FCF (119 %), 2025 m. – ne (87,7 %), bet viršijo pelną (114,6 %);
SNOW koreguotas FCF neigiamas abu metus (−566 → −479 mln. $), veiklos marža −40,2 % → −30,6 %, bet absoliutus nuostolis beveik nepakito;
PLUG bendroji marža −99,4 % → −34,1 %, veiklos nuostolio sumažėjimas (552 mln.) viršija pajamų augimą (81 mln.);
PLUG neigiamas FCF – `returns_to_fcf` neprieinamas ir nenaudotas, FCF marža (−91,1 %) naudota teisingai.

## 6. Validatoriaus efektyvumas (v3)

| Rodiklis | Kiekis |
|---|---|
| Teisingi teiginiai priimti | 82 iš 86 priimtų (2 klaidos + 1 smulki + 1 neaiški formuluotė) |
| Neteisingi teiginiai atmesti | 4 (3 dublikatai, 1 išgalvota data) |
| Teisingi teiginiai klaidingai atmesti | 3: MO – teisingai paaiškino, kodėl % pokytis neprasmingas, bet cituodavo neprieinamą ID; PLUG ×2 – datos parašytos žodžiais („kovo 10“), validatorius jų neatpažįsta (be to, tai dublikatai) |
| Neteisingi skaičiai priimti | 0 (neteisingų skaičių tekste nėra) |
| Neteisingi palyginimai priimti | 2 (JPM F, MO E) – be skaičių tekste, validatorius jų netikrina |
| Neegzistuojantys ar netinkami ID | 0 neegzistuojančių; 1 neprieinamas (atmestas); 1 nesusijęs citavimas (JPM D) |
| Neteisingas apvalinimas | 0 (skaičių nebuvo) |

## 7. Palyginimas su v1 ir v2 (ta pati metodika)

| | v1 (užklausa 1.1, valid. 1.1) | v2 (valid. 1.2, variklis 1.9) | v3 (išvestiniai rodikliai) |
|---|---|---|---|
| Priimta | 59 | 71 | 86 |
| Atmesta | 12 | 10 | 7 |
| Teisingi, bet atmesti | 11 (+3 išmesti klausimai) | 5 | 3 |
| Faktinės / logikos klaidos priimtuose | 4 (+2 smulkios) | 0 skaičių ar krypties (3 logikos / kalbos silpnumai) | 2 (+1 smulki, +1 formuluotė) |
| iš jų skaičių / palyginimo klaidos | 2 | 0 | 2 |
| Išvestinių rodiklių naudojimas | – | – | 43 % teiginių, 68 % interpretacijų |
| Kaina | $0,0390 (+~$0,008 prarasta) | $0,0437 | $0,0445 |

Išvada: daugiau priimtų teiginių nereiškia geresnio rezultato. v3 analizė turiningesnė ir dažniau pagrįsta apskaičiuotais rodikliais,
bet klaidų skaičius ne mažesnis nei v2. Išvestiniai rodikliai pašalino AI aritmetiką, tačiau atsirado naujas klaidų tipas – žodiniai
palyginimai („viršijo“, „mažėjo labiau“), kurie prieštarauja cituotam rodikliui ir kurių validatorius netikrina.

## 8. Likę apribojimai

1. Teiginys gali cituoti rodiklį, bet tekste nerašyti jo reikšmės – tada nei skaičius, nei palyginimas netikrinamas.
2. Žodiniai palyginimai („viršijo pelną“, „labiau nei“) prieš cituotus rodiklius netikrinami.
3. Cituoti neprieinamą rodiklį draudžiama net tada, kai teiginys teisingai paaiškina, kodėl jis neprieinamas.
4. Datos žodžiais („kovo 10“) neatpažįstamos.
5. Citavimų tinkamumas (ar cituotas tas rodiklis) netikrinamas.
6. Imtis maža (4 bendrovės, 1 paleidimas) – klaidų dažnis gali svyruoti tarp paleidimų.

## 9. Rekomendacija

**Reikia dar vieno pataisymo prieš kitą etapą.** Siūlomi pakeitimai (neįgyvendinti, laukia patvirtinimo):

1. Užklausa: teiginys, cituojantis išvestinį rodiklį, privalo tekste nurodyti jo reikšmę (pvz., „84,5 % grynojo pelno“) – tada
   veikia esama tiksli skaičių patikra.
2. Validatorius: krypties ir palyginimo patikra pagal cituotus rodiklius („viršijo“ ↔ santykis > 100 %, „augo/krito“ ↔ pokyčio ženklas,
   „labiau nei“ ↔ dviejų cituotų pokyčių palyginimas).
3. Leisti cituoti neprieinamą rodiklį, jei teiginyje nėra jo reikšmės ir jis aiškina neprieinamumą.
4. Datos žodžiais (lietuviškų mėnesių pavadinimai) – tikrinti kaip datas.

Po to – vienas kontrolinis paleidimas (~$0,045) tomis pačiomis 4 bendrovėmis. Hidden Gems reitingavimo ir rinkos signalų kol kas nepradėti.

---

# 2 dalis: kontrolinis paleidimas v4 (užklausa 1.3, validatorius 1.4)

Paleidimas 47551085320, eiliškumas JPM, MO, SNOW, PLUG, riba $0,05. Ataskaitos `…/2026-12-05/v4` (užšaldytos).

## Kaina

| Bendrovė | Įvestis | Išvestis | Kaina |
|---|---|---|---|
| JPM | 31 236 | 18 095 | $0,012171 |
| MO | 38 733 | 20 962 | $0,014354 |
| SNOW | 36 365 | 17 583 | $0,012428 |
| PLUG | – | – | **nevykdyta** |
| **Iš viso** | | | **$0,038953** |

PLUG kvietimas nedarytas: išleista 0,0390 + blogiausias įvertis 0,0144 = 0,0534 > 0,05 – biudžeto riba suveikė, kaip suprojektuota
(išvestis šį kartą ilgesnė: 18–21 tūkst. žetonų). Pakartotinių kvietimų nebuvo. Workflow būsena „failure“ – tik dėl šio sustabdymo.
Apskaita: 3 nauji įrašai; gruodžio AI išlaidos iš viso $0,1955 (+~$0,008 neužfiksuotas v1 PLUG kvietimas).

## Rezultatai

| | Priimta | Su DM ID | Atmesta | Teisingai atmesta | Teisingi, bet atmesti | Klaidos priimtuose |
|---|---|---|---|---|---|---|
| JPM | 14 | 5 | 4 | 1 (dublikatas) | 3 | 0 |
| MO | 19 | 6 | 2 | 2 (dublikatai) | 0 | 0 |
| SNOW | 18 | 8 | 4 | 3 (dublikatai) | 1 | 0 (1 kalbos netikslumas) |

**Pagrindinis pokytis: Haiku dabar rašo reikšmes.** Visi 19 rodiklius cituojančių teiginių turi reikšmes tekste, ir jos sutampa
su apskaičiuotomis (validatoriaus ir rankinė patikra). Iš 25 priimtų teiginių su skaičiais 19 (76 %) pagrįsti DM ID; likę 6 – skaičiai
iš įrodymų ar deterministinių rodiklių (10-K tekstas, P/E, kaina). AI paties apskaičiuotų skaičių be DM ID – 0.

## JPM

> „Akcininkams 2025 m. grąžinta 48,22 mlrd. $ (dividendai ir supirkimai), o tai sudaro 84,5 % grynojo pelno, kai 2024 m. buvo 57,5 %.
> Grynasis pelnas per tą patį laikotarpį sumažėjo 2,4 % …“ – cituoti `DM-shareholder_returns-2025-12-31`, `DM-returns_to_net_income-2025-12-31`,
> `DM-returns_to_net_income-2024-12-31`, `DM-chg_pct_net_income-…`.

Visi skaičiai teisingi (57,49 % → „57,5 %“, 84,52 % → „84,5 %“), komponentai nesupainioti, „84 %“ nėra, klaidingo „viršijo pelną“ nėra.

## Rankinė patikra (visi 51 priimtas teiginys; 25 su skaičiais)

Skaičių ar krypties klaidų nerasta. Smulkmenos: SNOW F „kapitalas sumažėjo …, **nors** grynasis rezultatas buvo neigiamas“ – turėtų būti
„nes / kartu su“; JPM D „supirkimai padidėjo daugiau nei 12,76 mlrd. $“ – pokytis 12,761 mlrd. (formaliai teisinga, bet „daugiau nei“ perteklinis);
MO G „savikaina krito greičiau, todėl bruto marža pagerėjo“ – procentais teisinga, bet MO bendrasis pelnas skaičiuojamas be akcizų,
todėl priežastis supaprastinta.

## Teisingi, bet atmesti (4) – validatoriaus spragos

1. JPM E – neprieinamą veiklos maržą aiškino „nėra pateikti“; šios frazės nėra aiškinimo sąraše.
2. JPM E – koreguotą FCF aiškino „negali būti apskaičiuotas, nes capex nėra“; sąraše tik „negalima apskaičiuoti“.
3. JPM H – cituotas grynojo pelno pokytis, bet tekste „mažėjo“ be reikšmės (taisyklė veikė, kaip numatyta; turinys teisingas).
4. SNOW H – sakinys „ši interpretacija **nėra** kainos tikslas“ atmestas kaip kainos tikslas (draudžiamų frazių filtras neatpažįsta neigimo).

## Variklio klaida, kurią pastebėjo AI

SNOW deterministinis variklis rodo dvi klaidingas „klientų koncentracijos“ raudonas vėliavas: 71 % (tai debesijos sąnaudų dalis) ir 68 %
(tai visų didžiųjų klientų grupė, ne vienas klientas). Haiku F skyriuje tai teisingai pataisė. Nepataisyta (laukia patvirtinimo).

## Palyginimas (tos pačios 3 bendrovės: JPM, MO, SNOW)

| | v2 | v3 | v4 |
|---|---|---|---|
| Priimta | 51 | 62 | 51 |
| Atmesta | 6 | 5 | 10 |
| Teisingi, bet atmesti | 3 | 1 | 4 |
| Klaidos priimtuose (skaičių / palyginimo) | 0 | 2 (+1 smulki) | 0 |
| Teiginių su skaičiais | ~10 | 7 | 25 |
| DM ID naudojimas (interpretacijose) | – | 26 / 38 | 19 / 34 |
| AI apskaičiuoti skaičiai be pagrindo | 3 atmesti | 0 | 0 |
| Kaina (3 bendr.) | $0,0336 | $0,0336 | $0,0390 |

## Išvada

v4 – pirmas paleidimas, kuriame AI pateikia apskaičiuotus skaičius ir visi jie patikrinti automatiškai bei rankiniu būdu:
0 skaičių ar palyginimo klaidų iš 25 teiginių su skaičiais. Analizė konkretesnė nei v2 (25 prieš ~10 teiginių su skaičiais).
Likę trūkumai – validatoriaus perteklinis griežtumas (4 teisingi atmesti) ir viena variklio klaida (SNOW koncentracija).

**Rekomendacija:** išvestinių rodiklių sluoksnis veikia ir yra paruoštas. Prieš kitą etapą verta (nemokamai) sutvarkyti 3 smulkius dalykus:
aiškinimo frazių sąrašą („nėra pateikti“, „negali būti apskaičiuotas“), draudžiamų frazių neigimą („nėra kainos tikslas“) ir SNOW
koncentracijos taisyklę. PLUG šiame paleidime nepatikrintas (v3 neigiamo FCF atvejai buvo teisingi); jei reikia – atskiras kvietimas ~$0,011.
