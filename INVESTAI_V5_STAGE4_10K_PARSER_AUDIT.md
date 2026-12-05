# InvestAI V5 – 4.3 etapas: 10-K skaidytuvo patikra

Sugeneruota 2026-12-05T20:18:20.322655+00:00 · sėkla `investai-v5-stage4-parser-audit-1`

## Imties metodika

SEC `company_tickers_exchange.json` (NYSE, Nasdaq, NYSE American, CBOE) → tvarka pagal sha256(sėkla + CIK) → pirmos ≤ 500 įmonių, kurių naujausias originalus 10-K pateiktas per 30 mėn. → SIC skyrių kvotos (po 8), likutis – eilės tvarka. Įvertinimas – automatinės euristikos (ilgis, raktažodžiai, kryžminės nuorodos, parašų / įgaliojimų / auditoriaus išvados tekstas, kitų punktų antraštės), ne rankinė peržiūra.

- Dokumentų: **80** (išanalizuota 80); patikrinta kandidatų: 500.
- Pasirinktas originalus 10-K: 80/80; atvejų, kai naujausias metinis buvo 10-K/A (pasirinktas originalas): 7.
- Pateikimo data teisinga (≤ šiandien, atitinka priėmimo datą ± 3 d.): 80/80.
- Imtis pagal SIC skyrių: {'H': 13, 'D': 15, 'I': 14, 'F': 8, 'E': 8, 'G': 8, 'B': 8, 'C': 5, 'A': 1}.

## Ištraukimo kokybė pagal dalį

| Dalis | ok | kryžminė nuoroda | nereikalaujama | per trumpa | nėra | įtartinas priskyrimas | užteršta | ribos nuotėkis | ok dalis |
|---|---|---|---|---|---|---|---|---|---|
| Item 1 Business | 75 | 0 | 0 | 2 | 3 | 0 | 0 | 0 | 93,8 % |
| Item 1A Risk Factors | 73 | 0 | 0 | 6 | 1 | 0 | 0 | 0 | 91,2 % |
| Item 7 MD&A | 74 | 0 | 0 | 4 | 0 | 1 | 1 | 0 | 92,5 % |
| Item 8 / pastabos | 78 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 97,5 % |

Visos keturios dalys tinkamos (ok arba nereikalaujama): **69/80**.

## Pagal SIC skyrių (ne-ok būsenos)

| Skyrius | Ne-ok būsenos |
|---|---|
| A | – |
| B | {'7:short': 1, '1a:short': 1, '1:short': 1} |
| C | {'7:short': 1, '1:missing': 1, '1a:short': 1} |
| D | {'8:cross_reference': 1, '7:short': 1, '1:missing': 1, '1a:short': 1} |
| E | – |
| F | – |
| G | – |
| H | {'1a:missing': 1, '7:contaminated': 1, '7:suspect_assignment': 1, '7:short': 1, '1a:short': 2, '1:short': 1, '8:short': 1} |
| I | {'1:missing': 1, '1a:short': 1} |

## Pagal pateikimo agentą (accession prefiksas)

Nesėkmės labiau priklauso nuo to, kas paruošė HTML (pateikimo agentas), nei nuo pramonės šakos.

| Agentas (CIK) | Dokumentų | Su ne-ok dalimi |
|---|---|---|
| 0001193125 | 13 | 5 |
| 0001628280 | 15 | 1 |
| 0001493152 | 5 | 1 |
| 0001385613 | 1 | 1 |
| 0000731012 | 1 | 1 |
| 0001999371 | 1 | 1 |
| 0001393726 | 1 | 1 |
| 0001104659 | 3 | 0 |

## Prieš ir po pataisymų (ta pati imtis)

| Dalis | ok prieš | ok po |
|---|---|---|
| 1 | 70 | 75 |
| 1a | 68 | 73 |
| 7 | 69 | 74 |
| 8 | 77 | 78 |

Visos keturios dalys tinkamos: prieš 64/80, po 69/80.

Pasikeitę dokumentai:

| Tickeris | Prieš (1 / 1A / 7 / 8) | Po |
|---|---|---|
| ALIS | missing / missing / missing / ok | ok / ok / ok / ok |
| BCTX | missing / missing / missing / suspect_assignment | ok / ok / ok / cross_reference |
| HOUR | missing / missing / missing / ok | ok / ok / ok / ok |
| CDNL | ok / short / short / ok | missing / short / short / ok |
| GNLN | missing / contaminated / missing / missing | ok / ok / ok / ok |
| VNOM | suspect_assignment / ok / ok / ok | ok / ok / ok / ok |
| IVF | missing / missing / missing / ok | ok / ok / ok / ok |
| HCSG | cross_reference / ok / ok / ok | missing / ok / ok / ok |
| RCKT | contaminated / short / short / ok | missing / short / short / ok |
| GJH | short / missing / missing / missing | short / short / short / short |

## Priežastys ir pataisymai

Įgyvendinta (V5 šaka, variklis 1.13, su regresiniais testais):

1. `ITEM_RE` skaitydavo „Item 10“–„Item 16“ kaip „Item 1“ (pvz., VNOM 1 punktu laikytas 15 punktas, HCSG – 10 punktas, CDNL – 16 punktas). Pataisyta: 10–15 tikrinami pirmi, po numerio negali eiti skaitmuo.
2. Kai kurių pateikimo agentų (pvz., 0001493152) HTML lentelėse „Item“, numeris ir pavadinimas yra atskirose ląstelėse – antraštės nebuvo atpažįstamos (visi 5 šio agento dokumentai be 1, 1A, 7 dalių). Pataisyta: tokios antraštės sujungiamos (`merge_split_headings`).
3. „Items 1 and 2. Business and Properties“ (nafta ir dujos, kasyba) laikoma 1 punktu.

Liko (nepataisyta, rekomenduojama kitame etape):

- 0001193125 (Donnelley) dokumentai (CDNL, NB, RCKT, HCSG): atpažįstamas tik turinys (antraštė „Item 1.“, pavadinimas, puslapio numeris); tekste skyriai pažymėti kitaip (tikėtina – tik pavadinimu be „Item“ arba suskaidytu stiliumi). Reikia pavadinimais grįsto atsarginio skaidymo.
- GJH (trust sertifikatai, SIC 6189): dauguma punktų „Not applicable“ – trumpumas teisėtas; tokie emitentai turėtų būti žymimi atskirai.
- CHCI: dokumente iš viso nėra 1A punkto (mažesnė ataskaitas teikianti įmonė) – „missing“ teisėtas, turėtų būti „not_required“.
- OSW, TIPT 1A „short“: tikėtina, kad 1A tekste nurodoma kita vieta arba antraštė yra turinyje – reikia rankinės peržiūros.
- GLRE 7 „contaminated“, CXW 7 „suspect_assignment“: euristikos gali klysti (tekstas ilgas ir, tikėtina, teisingas) – reikia rankinės peržiūros.

Apribojimai: būsenos nustatomos automatinėmis euristikomis, ne rankine peržiūra; „ok“ gali būti klaidinga (pvz., CDNL prieš pataisymą: 1 punktu laikytas 16 punktas buvo pažymėtas „ok“). Imtis – 80 dokumentų, naujausi originalūs 10-K; išvados apie visus 10-K negalimos.

## Nesėkmių pavyzdžiai

| Tickeris | SIC | Skyrius | 1 | 1A | 7 | 8 | Pirmos eilutės (1 / 7) |
|---|---|---|---|---|---|---|---|
| CHCI | 6500 | H | ok | missing | ok | ok | 'As used herein, "Comstock", "CHCI", "the Company," "we," "us' / 'The following discussion and analysis should be read in conj' |
| GLRE | 6331 | H | ok | ok | contaminated | ok | 'Unless otherwise indicated or unless the context otherwise r' / 'The following is management’s discussion and analysis (“MD&A' |
| BCTX | 2834 | D | ok | ok | ok | cross_reference | 'BUSINESS' / 'The' |
| CDNL | 1600 | C | missing | short | short | ok | '' / '47' |
| NB | 1000 | B | short | short | short | ok | 'Introduction' / '44' |
| CXW | 6798 | H | ok | ok | suspect_assignment | ok | 'Over view' / 'The following discussion should be read in conjunction with ' |
| HCSG | 8050 | I | missing | ok | ok | ok | '' / 'You should read the following discussion and analysis of our' |
| RCKT | 2834 | D | missing | short | short | ok | '' / '67' |
| GJH | 6189 | H | short | short | short | short | 'Not' / 'Not' |
| OSW | 7997 | I | ok | short | ok | ok | 'General' / 'General' |
| TIPT | 6331 | H | ok | short | ok | ok | 'OVERVIEW' / 'Our Management’s Discussion and Analysis of Financial Condit' |
