# InvestAI V5 – 4.4 etapas: licencijų registro nuoseklumo auditas

> Tai **techninis registro auditas, ne teisinė išvada**. Kai teisės neaiškios, lieka REQUIRES_REVIEW. Nė vienas šaltinis nepakeistas į APPROVED be dokumentinio įrodymo.

Failai: `v5/data_sources.json` (schema v2, versija 2026-12-05-v2) ir `v5/data_sources.py`. Ankstesnė (v1) registro versija išsaugota kiekviename įraše, lauke `legacy_v1`.

## 1. Rasti neatitikimai (v1)

| # | Problema | Pasekmė |
|---|---|---|
| 1 | `anthropic_api` kategorija buvo COMMERCIAL_LICENSED, bet visos komercinės, rodymo ir išvestinių teisės – REQUIRES_REVIEW; licencijos dokumento repozitorijoje nėra. | Kategorija teigė daugiau, nei patvirtinta. |
| 2 | Tik trys teisių laukai (commercial_use, display_rights, derivative_outputs). Nebuvo atskirti vidiniai tyrimai, asmeninis naudojimas ir platinimas. | Negalima aiškiai pasakyti, kas leidžiama viduje ir kas viešai. |
| 3 | `yahoo_yfinance`: derivative_outputs = REQUIRES_REVIEW, nors savininko sprendimas D2 sako, kad šaltinis nepatvirtintas komerciniams ir viešiems rezultatams. | Paliktas kelias išvestiniams rezultatams skelbti. |
| 4 | Nebuvo CUSIP įrašo: 13F susiejimas naudoja CUSIP, kurių teisės priklauso CUSIP Global Services. | Neužfiksuota trečiųjų šalių teisių rizika. |
| 5 | Taisyklės netikrino, ar APPROVED pagrįstas dokumentu. | Būtų galima pažymėti APPROVED be įrodymo. |

## 2. Pakeitimai (schema v2)

- **Šešios teisių rūšys** kiekvienam šaltiniui (`rights`): internal_research, personal_use, commercial_use, public_display, derivative_outputs, redistribution. Reikšmės: APPROVED / NOT_APPROVED / REQUIRES_REVIEW / NOT_APPLICABLE.
- **`evidence`**: kiekvienai APPROVED teisei privalomas dokumentinis įrodymas, kitaip `problems()` grąžina klaidą.
- **Anthropic:** kategorija pakeista į UNCERTAIN. internal_research ir personal_use – APPROVED (įrodymas: savininko patvirtinti 3 etapo AI paleidimai ir biudžetas). Komercinis naudojimas ir viešas rodymas – REQUIRES_REVIEW (repozitorijoje nėra dokumento, kurios Anthropic sąlygos taikomos ir ar jos leidžia rodyti AI išvestis finansinėse paslaugose).
- **Yahoo / yfinance:** derivative_outputs pakeista iš REQUIRES_REVIEW į NOT_APPROVED (D2); internal_research – REQUIRES_REVIEW.
- **Pridėtas `cusip_identifiers`:** UNCERTAIN; viešas rodymas ir platinimas – NOT_APPROVED; kitos teisės – REQUIRES_REVIEW.
- **Nuoseklumo taisyklės (`problems`):**
  - PERSONAL_USE ir UNCERTAIN šaltiniai negali turėti patvirtintų išvesčių teisių;
  - COMMERCIAL_LICENSED reikalauja licencijos dokumento (`evidence.licence`);
  - approval_status turi atitikti teises;
  - nepirktas šaltinis negali turėti teisių.
- **Funkcijos:** `allowed(reg, šaltinis, rūšis)` – tik APPROVED; `public_output_allowed` – tik jei komercinis naudojimas, viešas rodymas ir išvestiniai rezultatai yra APPROVED.

## 3. Dabartinė būsena

| Šaltinis | Kategorija | Vidiniai tyrimai | Asmeninis | Komercinis | Viešas rodymas | Išvestiniai | Platinimas |
|---|---|---|---|---|---|---|---|
| SEC (companyfacts, submissions, 10-K, FSN, 13F, tickers) | PUBLIC | APPROVED | APPROVED | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW |
| Yahoo / yfinance | PERSONAL_USE | REQUIRES_REVIEW | APPROVED | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED |
| EODHD Personal | PERSONAL_USE | NOT_APPROVED | APPROVED | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED |
| Sharadar (kandidatas) | UNCERTAIN | NOT_APPLICABLE (nepirkta) | – | – | – | – | – |
| Anthropic API | UNCERTAIN | APPROVED | APPROVED | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | NOT_APPLICABLE |
| CUSIP identifikatoriai | UNCERTAIN | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | NOT_APPROVED | REQUIRES_REVIEW | NOT_APPROVED |

`public_output_allowed` = **ne** visiems šaltiniams (patikrinta testu).

## 4. Ar apriboti duomenys gali patekti į svetainę ar Telegram

- Produkcinis kodas (`export.py`, `telegram.py`, `public/`, `signals.py`, `scan.py` ir kt.) **neimportuoja V5 modulių**. Patikrinta paieška: `from v5` / `import v5` randama tik `v5/` ir `tests/`.
- V5 rezultatai įrašomi tik į `out_v5/` ir V5 šaką; produkcinės darbo eigos jų neskaito.
- Yahoo naudojimas esamame V3 produkciniame bote **nekeistas** (D2: esamų integracijų nekeisti). Tai lieka neišspręsta licencijavimo rizika, kurią reikia peržiūrėti atskirai.

## 5. Neišspręsta (reikia teisininko ar savininko dokumentų)

1. SEC duomenų ir jų išvestinių rezultatų komercinis rodymas SaaS produkte.
2. Anthropic sąlygos AI išvestims finansinėse paslaugose (taikomos sąlygos, atsakomybė, reguliavimas).
3. CUSIP naudojimas (CGS licencija) – net jei identifikatoriai paimti iš SEC 13F.
4. Yahoo / yfinance esamoje V3 produkcijoje (už V5 ribų, D2 – nekeista).
5. Komercinis kainų teikėjas – nepasirinktas (D1).

## 6. Testai

- `tests/test_v5_stage44.py::test_registry_v2_consistency_rules`: APPROVED be įrodymo, COMMERCIAL_LICENSED be licencijos ir nepirktas šaltinis su teisėmis – klaidos; niekas neviešinama.
- `tests/test_v5_stage4.py::test_data_source_registry_valid_and_conservative` pritaikytas v2 schemai. Tikrinamos tos pačios sąlygos, tik naujuose laukuose `rights.*`; tikrinimai nesusilpninti.
