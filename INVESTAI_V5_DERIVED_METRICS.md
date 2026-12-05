# InvestAI V5 – deterministiniai išvestiniai rodikliai (DERIVED_METRIC)

Modulis `v5/research/derived.py`. Variklis `v5-research-engine-1.10`, užklausa `research-prompt-1.2`, validatorius `ai-validator-1.3`.

## 1. Kam to reikia

AI anksčiau pats skaičiuodavo santykius ir pokyčius (pvz., „išmokos sudarė 84 % pelno“). Tokie skaičiai nebūdavo įrodymuose,
todėl validatorius juos teisingai atmesdavo, net kai jie buvo teisingi. Dabar skaičiuoja variklis: baigtinis rodiklių sąrašas,
kiekvienas su formule, įvestimis ir įrodymais. AI gali naudoti tik šiuos skaičius ir privalo cituoti jų ID.

## 2. Keturios teiginių rūšys (atskirtos)

| Rūšis | Kas tai | Kur |
|---|---|---|
| Ataskaitos faktas (`VERIFIED_FACT`) | Reikšmė tiesiogiai iš SEC XBRL ar 10-K | `claims[]`, kategorija `VERIFIED_FACT` |
| Apskaičiuotas rodiklis (`DERIVED_METRIC`) | Aritmetika iš ataskaitos faktų; **ne SEC faktas** | `derived_metrics[]` (atskiras laukas) |
| AI interpretacija (`ANALYST_INTERPRETATION`) | AI samprotavimas iš įrodymų; gali cituoti `derived_metric_ids` | `claims[]`, `origin: ai` |
| AI hipotezė (`AI_HYPOTHESIS`) | Nepatikrinta galimybė (scenarijai) | `claims[]`, `sections.J.scenarios` |

Pastaba: senesni variklio išvestiniai teiginiai (`revenue_growth`, `gross_margin`, `fcf` ir kt.) lieka `claims[]` su lauku
`derivation` (atgalinis suderinamumas). Naujas `derived_metrics[]` paketas – atskiras ir išsamesnis.

## 3. Rodiklių žodynas

Kiekvienam metiniam laikotarpiui (dabartiniam ir ankstesniam), jei įvestys yra:

| ID šablonas | Pavadinimas | Formulė | Rūšis |
|---|---|---|---|
| `DM-fcf-<pabaiga>` | Laisvasis pinigų srautas | `cfo − capex` | USD |
| `DM-shareholder_returns-<pabaiga>` | Akcininkams grąžinta | `dividends + buybacks` | USD |
| `DM-fcf_minus_sbc-<pabaiga>` | Koreguotas FCF (**analitinis, ne ataskaitinis FCF**) | `(cfo − capex) − sbc` | USD |
| `DM-gross_margin-<pabaiga>` | Bendroji marža | `gross_profit / revenue` | santykis |
| `DM-operating_margin-<pabaiga>` | Veiklos marža | `operating_income / revenue` | santykis |
| `DM-net_margin-<pabaiga>` | Grynoji marža | `net_income / revenue` | santykis |
| `DM-fcf_margin-<pabaiga>` | FCF marža | `fcf / revenue` | santykis |
| `DM-returns_to_net_income-<pabaiga>` | Grąžinta / grynasis pelnas | `(dividends + buybacks) / net_income` | santykis |
| `DM-returns_to_fcf-<pabaiga>` | Grąžinta / FCF | `(dividends + buybacks) / (cfo − capex)` | santykis |

Tarp dviejų gretimų metinių laikotarpių, kiekvienai iš: revenue, gross_profit, cogs, operating_income, net_income, cfo, capex, sbc,
da, buybacks, dividends, acquisitions, cash, lt_debt, cur_debt, assets_cur, liab_cur, equity, fcf, shareholder_returns, fcf_minus_sbc:

| ID šablonas | Formulė |
|---|---|
| `DM-chg_abs_<m>-<ankstesnė>_<dabartinė>` | `m[dabartinė] − m[ankstesnė]` (USD) |
| `DM-chg_pct_<m>-<ankstesnė>_<dabartinė>` | `(m[dabartinė] − m[ankstesnė]) / m[ankstesnė]` |

Įvestys – tik deterministiniai XBRL teiginiai (`origin: deterministic`, be `derivation`). AI teiginiai skaičiavimui įtakos neturi.

## 4. Kilmė (kiekvienam rodikliui)

`metric_id`, `type: DERIVED_METRIC`, `name`, `formula`, `kind` (usd / ratio / pct_change), `inputs[]` (metrika, teiginio ID arba
kito rodiklio ID, reikšmė, laikotarpio pradžia ir pabaiga, vienetas), `input_evidence_ids`, `periods`, `currency` ir `scale`
(USD rodikliams: USD, 1), `value`, `display` (pvz., „84,5 %“), `status` (`ok` / `unavailable`), `reason`, `as_of` (tyrimo data),
`sign_change` (absoliučiam pokyčiui, kai keičiasi ženklas).

## 5. Ribiniai atvejai

Rodiklis pažymimas `unavailable` su priežastimi; pakaitalas neskaičiuojamas, trūkstama reikšmė niekada nelaikoma nuliu.

| Atvejis | Elgsena |
|---|---|
| Trūksta įvesties | `trūksta įvesties: <metrika>` (pvz., nėra supirkimų → nėra ir grąžintos sumos, ir jos santykių) |
| Vardiklis = 0 | `… lygus 0 – santykis neapibrėžtas` |
| Vardiklis < 0 | `… neigiamas – santykis neprasmingas` (pvz., išmokos / neigiamas pelnas) |
| Neigiamas FCF | FCF ir FCF marža skaičiuojami (neigiami); `returns_to_fcf` – neprieinamas |
| Ženklo pokytis (− → + arba + → −) | absoliutus pokytis skaičiuojamas su `sign_change`; procentinis – neprieinamas |
| Neigiama bazė (abu neigiami) | absoliutus pokytis skaičiuojamas; procentinis – neprieinamas (būtų klaidinantis) |
| Ankstesnė reikšmė = 0 | procentinis pokytis neprieinamas |
| Valiuta / vienetas ne USD arba skiriasi | `valiutos / vieneto neatitikimas` |
| Skirtingi įvesčių laikotarpiai | `skirtingi įvesčių laikotarpiai` (pvz., GP iki 09-30, pajamos iki 12-31) |
| Ne metinis laikotarpis | `ne metinis laikotarpis` (trukmė ne 330–400 d.) |
| Nepalyginami metai | `laikotarpiai nepalyginami` (tarp pabaigų ne 330–400 d.) |

## 6. Validatorius (ai-validator-1.3)

AI atsakymo teiginys turi lauką `derived_metric_ids` (gali būti tuščias). Kiekvienam cituotam ID:

1. ID egzistuoja ataskaitos `derived_metrics[]` – kitaip „nežinomas išvestinis rodiklis“.
2. `status == ok` – kitaip „neprieinamas: <priežastis>“.
3. Skaičiavimas pakartojamas (`derived.verify` iš naujo skaičiuoja iš ataskaitos faktų ir lygina) – kitaip „nepakartojamas“.
4. Visi įvesties įrodymų ID yra ataskaitoje.
5. Teiginys su išvestiniais rodikliais negali būti `VERIFIED_FACT` (išvestinis rodiklis nėra SEC faktas).
6. Kiekvienas teksto skaičius turi atitikti įrodymą, deterministinį teiginį **arba cituoto** rodiklio reikšmę.
   Apvalinimo tolerancija – pusė paskutinio parašyto skaitmens vieneto: 0,5748 → „57 %“, „57,5 %“, „57,48 %“ tinka; „58 %“, „57,4 %“ – ne.
   Necituoti rodikliai skaičių nepagrindžia (validatorius nesusilpnintas).
7. Priimto teiginio `evidence_ids` papildomi cituotų rodiklių įvesčių įrodymais (kilmės grandinė).

`validate_report` papildomai tikrina rodiklių struktūrą ir kad teiginiai necituotų neegzistuojančių ar neprieinamų rodiklių.
Laukas neprivalomas – senesnės (užšaldytos) ataskaitos lieka tinkamos.

## 7. JPM patikra (iš užšaldytų XBRL faktų, be AI ir be tinklo)

| Laikotarpis | Dividendai | Supirkimai | Iš viso | Grynasis pelnas | Santykis |
|---|---|---|---|---|---|
| 2024-01-01–2024-12-31 | 14 783 mln. $ | 18 830 mln. $ | 33 613 mln. $ | 58 471 mln. $ | **57,49 %** |
| 2025-01-01–2025-12-31 | 16 625 mln. $ | 31 591 mln. $ | 48 216 mln. $ | 57 048 mln. $ | **84,52 %** |

- Laikotarpiai sutampa (abi įvestys – tie patys kalendoriniai metai), skaitiklio sudedamosios dalys abiem metams tos pačios
  (`PaymentsOfDividends` + `PaymentsForRepurchaseOfCommonStock`), vardiklis – tų pačių metų `NetIncomeLoss`.
- ID: `DM-returns_to_net_income-2024-12-31`, `DM-returns_to_net_income-2025-12-31`, `DM-shareholder_returns-2024-12-31`,
  `DM-shareholder_returns-2025-12-31`.
- Pradinis AI sakinys „apie 57 % … apie 84 %“: 57 % teisinga; **84 % – apvalinimo klaida** (84,52 % → 85 %). Su cituotais ID
  sakinys „apie 57 % … apie 84,5 %“ priimamas, „apie 84 %“ – atmetamas. Testas: `test_jpm_shareholder_returns_from_frozen_source_data`.

## 8. Žinomi apribojimai

- Tik metiniai (10-K) duomenys ir du laikotarpiai; ketvirtinių ir ilgesnių eilučių nėra.
- Bankams (JPM) dalis rodiklių neprieinama (nėra bendrojo / veiklos pelno, capex XBRL žymų) – pažymima priežastimi.
- Maržos pokyčio procentiniais punktais atskiro rodiklio nėra (galima cituoti abiejų metų maržas).
- AI turi pats įrašyti ID; jei necituoja, skaičius atmetamas (kaip anksčiau). Kaip Haiku tai daro, dar nepatikrinta (reikia mokamo paleidimo).
- Įrodymų paketas padidėja ~13–17 tūkst. simbolių (~4–5 tūkst. žetonų, ≈ $0,0005 už kvietimą).

## 9. Validatorius 1.4 ir užklausa 1.3 (po Haiku v3 patikros)

1. **Reikšmė tekste privaloma.** Cituojamo prieinamo rodiklio reikšmė turi būti parašyta tekste apvalinimo tikslumu
   (ženklą galima išreikšti žodžiu: „sumažėjo 2,4 %“). Kitaip: „cituojamas X, bet jo reikšmė tekste nenurodyta“. Tai pašalina ir
   nesusijusius citavimus (negalima cituoti rodiklio, kurio sakinys nenaudoja).
2. **Žodiniai palyginimai tikrinami** (`comparison_conflicts`):
   - „akcininkams grąžinta … viršijo grynąjį pelną / FCF“ ↔ `returns_to_net_income` / `returns_to_fcf` > 100 %;
     „buvo mažesni už / neviršijo / buvo padengti“ ↔ < 100 %; metai – iš sakinio (paveldimi tarp sakinio dalių), kitaip naujausi;
     tikrinama ir be citavimo;
   - „X mažėjo labiau / augo greičiau / sparčiau / stipriau nei Y“, „lėčiau / mažiau“ ↔ |pokytis X| prieš |pokytis Y|; naudojama
     cituota rūšis (% ar absoliutus), o jei necituota – klaida tik kai abi rūšys prieštarauja.
   - Krypties patikra (`augo / krito / pagerėjo`) išplėsta maržoms, FCF, koreguotam FCF ir grąžintoms sumoms (abu laikotarpiai iš rodiklių).
3. **Neprieinamą rodiklį galima cituoti tik aiškinant**, kodėl jis neprasmingas (tekste žodžiai „neprasmingas“, „neigiama bazė“,
   „neapibrėžtas“ ir pan.); jo reikšmė neegzistuoja, todėl skaičiaus pagrįsti negali.
4. **Datos žodžiais** („2026 m. kovo 10“, „kovo 10, birželio 4 ir rugsėjo 23 dienomis“, „March 10, 2026“) verčiamos į ISO ir tikrinamos
   kaip datos; be metų – tikrinama mėnuo ir diena.

Patikra be mokamų užklausų (užšaldyti atsakymai):
- v3 priimti teiginiai (55, be vadovybės teiginių): palyginimų ir krypties patikra pažymėjo lygiai 2 – abi rankiniu būdu rastas klaidas
  (JPM „viršijo grynąjį pelną“ – 84,5 %; MO „savikaina mažėjo labiau“ – cituoti absoliutūs pokyčiai). Klaidingų žymėjimų – 0.
- v2 (54): 0 žymėjimų (v2 rankinėje patikroje klaidų nerasta). v1 (47): 2 žymėjimai – abu žinomos v1 klaidos (PLUG).
- v3 atsakymai su nauju validatoriumi: dauguma rodiklius cituojančių teiginių būtų atmesti, nes reikšmių tekste nėra (tai buvo v3 užklausos
  spraga; užklausa 1.3 to reikalauja aiškiai). Tikrasis efektas paaiškės tik kitame paleidime.

## 10. Validatorius 1.5 / variklis 1.11 (po v4)

1. **Neprieinamumo aiškinimai** atpažįstami natūralia kalba (LT ir EN): „nėra pateikti“, „negali būti apskaičiuotas“,
   „neįmanoma apskaičiuoti“, „trūksta capex“, „neapskaičiuojamas“, „cannot be calculated“, „not reported“, „unavailable“, „missing input“ ir kt.
   Tai tik leidžia cituoti NEPRIEINAMĄ rodiklį; jo reikšmės nėra, todėl jokio skaičiaus jis nepagrindžia (testas: „negali būti apskaičiuotas,
   bet jis siekia -12,3 mlrd. $“ – atmetama). Prieinamo rodiklio reikšmės reikalavimas nesikeičia.
2. **Kainos tikslo neigimas.** Kainos tikslo frazės (LT su linksniais, EN „price target“, „target price“) leidžiamos tik paneigtos toje
   pačioje sakinio dalyje („ši interpretacija nėra kainos tikslas“, „kainos tikslas nenustatomas“, „this is not a price target“).
   „Tai ne rekomendacija, o kainos tikslas 300 $“, „ne tik …, bet ir kainos tikslas“ – atmetama. Kitos draudžiamos frazės (strong buy,
   rekomenduojame pirkti, tikimybė) – kaip anksčiau, be neigimo išimčių.
3. **Klientų koncentracija** (`evidence.classify_concentration`): vieno kliento (raudona vėliava, jei ≥ 10 %), klientų grupės (`customer_group_share`,
   be vėliavos), ne klientų (sąnaudos, infrastruktūra, tiekėjai – praleidžiama), paneigta („no other customer“ pridėta). Vėliavoje – pirmasis
   (naujausių metų) procentas, ne didžiausias sakinyje. Jei rasta tik grupė – `customer_concentration` pažymima kaip nežinoma, vėliavos nėra.

Užšaldytų v4 atsakymų pakartotinis įvertinimas: JPM 14 → 16 (abu teisingi neprieinamumo aiškinimai), SNOW 18 → 19 („nėra kainos tikslas“),
MO be pokyčių. Likę atmetimai – dublikatai ir JPM H (cituotas rodiklis be reikšmės – taisyklė išlaikyta).
