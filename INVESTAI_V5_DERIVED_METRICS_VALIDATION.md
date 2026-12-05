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
