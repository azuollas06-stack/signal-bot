# InvestAI V5 – 4.4.1 etapas: nepriklausoma 10-K skaidytuvo validacija

Paleidimas 47634630054.

| Failas | Turinys |
|---|---|
| `out_v5/stage441/tenk_indep_manifest.json` | Užšaldytas manifestas |
| `out_v5/stage441/tenk_indep_results.json` | Automatinis vertinimas |
| `out_v5/stage441/tenk_indep_manual/*.json.gz` | Rankinės peržiūros skeletai |

## 1. Nepriklausomumas

| Reikalavimas | Kaip užtikrinta |
|---|---|
| Nauja sėkla | `investai-v5-stage441-independent-10k-2026-12-06` (4.3 / 4.4 – `investai-v5-stage4-parser-audit-1`) |
| Nenaudoti 80 ankstesnių dokumentų | Neįtrauktos visos 80 ankstesnės imties **įmonės** (CIK), ne tik dokumentai |
| Užšaldyta prieš vertinimą | Manifestas (100 dokumentų, SHA-256 `287af7324b5b0300…`) įrašytas į šaką atskiru commit'u `a344a83` **prieš** vertinimą; vertinimo kodas tikrina, ar maiša nepakito |
| Skaidytuvas nekeistas | Vertinta skaidytuvo versija `v5-research-engine-1.14`, užfiksuota commit'e `16b980b` prieš atranką (`a344a83` pridėjo tik manifestą) |
| Rankinės peržiūros poaibis | Nustatytas atrankos metu (po 4 pirmus kiekviename sluoksnyje pagal sėklos tvarką; 32 dokumentai), ne pagal rezultatus |
| Imtis netobulinimui | Rasti defektai tik registruojami (5 sk.). Skaidytuvas šiame etape **nekeistas** |

## 2. Imtis

- Kandidatai: 5 951 listinguotos įmonės (NYSE, Nasdaq, NYSE American, CBOE); patikrintos 849 submissions.
- Kiekvienai įmonei atsitiktinai (pagal sėklą) parinktas vienas originalus 10-K, pateiktas 2019–2026 m.

| Pateikimo agentas (accession prefiksas) | Dokumentų |
|---|---|
| Donnelley (0001193125, 0000950170, 0001564590) | 20 |
| Workiva (0001628280) | 20 |
| Toppan Merrill (0001104659, 0001558370) | 12 |
| Broadridge (0001140361) | 10 |
| M2 Compliance (0001493152) | 6 |
| EdgarAgents (0001213900) | 6 |
| Savarankiškai pateikta | 10 |
| Kiti agentai | 16 |

Agentų pavadinimai priskirti pagal viešai žinomus EDGAR agentų CIK; SEC dokumentu nepatvirtinta.

Pateikimo metai:

| Metai | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Dokumentų | 11 | 9 | 8 | 8 | 12 | 12 | 13 | 27 |

Dydis – public float (SEC frames, metai prieš pateikimą):

| Grupė | Riba | Dokumentų |
|---|---|---|
| Maža | < 137 mln. $ | 23 |
| Vidutinė | 137 mln. – 1 mlrd. $ | 24 |
| Didelė | ≥ 1 mlrd. $ | 24 |
| Nežinoma | – | 29 |

## 3. Rankinė peržiūra (32 dokumentai, visi 8 sluoksniai)

Kiekvienam dokumentui ir punktui tikrinta:
- ar pradžia yra tikra skyriaus antraštė tekste (ne turinyje);
- ar pabaiga yra kito punkto antraštė;
- ar viduje nėra kitų punktų antraščių, parašų, įgaliojimų ar priedų sąrašo;
- 8 punktui – ar F puslapiai prijungti ir nesiekia parašų.

| Punktas | Teisingai (ribos ir klasė) | Wilson 95 % PI | Pastabos |
|---|---|---|---|
| Item 1 | 32 / 32 | [0,893; 1,000] | KTTA, NKTR – automatinė žyma `suspect_assignment` klaidinga (ribos teisingos) |
| Item 1A | 32 / 32 | [0,893; 1,000] | PLAG – tikrai nėra („not required“ mažai įmonei), teisingai atpažinta |
| Item 7 | 32 / 32 | [0,893; 1,000] | – |
| Item 8 | 31 / 32 | [0,843; 0,994] | PLTM – finansinės ataskaitos F puslapiuose neprijungtos (defektas D3) |

- Parašų, įgaliojimų ar auditoriaus išvados 1, 1A ir 7 skyriuose rasta **0**.
- 14 dokumentų 8 punktas yra nuoroda į F puslapius; visi 14 prijungti teisingai, be parašų ir priedų sąrašo.

## 4. Automatinis vertinimas (visi 100)

Automatinės būsenos yra euristikos, ne tiesa. `ok` reiškia „euristika neprieštarauja“. Klaida (COPL) skaičiuojama kaip nesėkmė.

| Punktas | ok | Tikrai nėra (not_required / not_applicable) | Problema | ok arba tikrai nėra [Wilson 95 %] |
|---|---|---|---|---|
| Item 1 | 96 | 0 | 1 missing (EOSE), 2 suspect (rankiniu būdu – teisinga), 1 klaida | 96 / 100 [0,902; 0,984] |
| Item 1A | 96 | 3 (AMPG, PLAG, CCEL) | 1 klaida | 99 / 100 [0,946; 0,998] |
| Item 7 | 98 | 0 | 1 suspect (TMC, nepatikrinta), 1 klaida | 98 / 100 [0,930; 0,994] |
| Item 8 | 97 | 0 | 1 suspect (PLTM), 1 short (BEEM), 1 klaida | 97 / 100 [0,915; 0,990] |
| Visos 4 | – | – | – | 93 / 100 [0,863; 0,966] |

**INSUFFICIENT_DATA:** 0 skyrių pažymėta `uncertain`.

**Pagal agentą (visos 4 dalys ok arba tikrai nėra):**

| Agentas | Rezultatas | Pastaba |
|---|---|---|
| Broadridge | 10 / 10 | – |
| Savarankiškai | 10 / 10 | – |
| Donnelley | 19 / 20 | – |
| Workiva | 19 / 20 | – |
| Toppan Merrill | 11 / 12 | – |
| EdgarAgents | 5 / 6 | ribos teisingos, euristikos žyma |
| M2 Compliance | 5 / 6 | – |
| Kiti | 14 / 16 | 1 klaida |

Sluoksniai maži (6–20 dokumentų) – PI kiekvienam agentui plačios, tiksliai palyginti agentų negalima.

**Pagal metus:** 2019–2021 m. – 28 / 28; 2022–2024 m. – 29 / 32; 2025–2026 m. – 36 / 40.

**Pagal dydį:** maža – 20 / 23, vidutinė – 21 / 24, didelė – 23 / 24, nežinoma – 29 / 29.

## 5. Registruoti defektai (netaisyti – imtis lieka nepriklausoma)

| # | Dokumentas | Agentas | Defektas | Patikrinta |
|---|---|---|---|---|
| D1 | COPL 0001829126-26-002944 (2026) | kitas | Skaidytuvas meta išimtį `IndexError: list index out of range` – dokumentas neapdorotas | Automatiškai; priežastis neištirta |
| D2 | EOSE 0001628280-23-005647 (2023) | Workiva | Item 1 nerastas (missing), nors 1A, 7, 8 rasti | Automatiškai; skeletas neišsaugotas, priežastis nežinoma |
| D3 | PLTM 0001493152-24-032635 (2024, prekių trust) | M2 | Item 8 turi tik ketvirtinius duomenis (2,9 tūkst. simb.), o finansinės ataskaitos F puslapiuose neprijungiamos. F puslapių kelias įjungiamas tik kai Item 8 < 2 000 simb. | Rankiniu būdu |
| D4 | BEEM 0001683168-23-002090 (2023) | kitas | Item 8 – 141 simb. („short“), F puslapiai nerasti | Automatiškai |
| D5 | TMC 0001104659-26-037863 (2026) | Toppan Merrill | Item 7 `suspect_assignment` (91 tūkst. simb.) – tikėtina euristikos žyma | Nepatikrinta |
| E1 | KTTA, NKTR | EdgarAgents, Donnelley | Euristikos klaidinga `suspect_assignment` Item 1 (ribos teisingos) | Rankiniu būdu |

Pataisyti D1–D4 galima tik kitame etape. Tada reikės **dar vienos naujos imties** – ši jau bus panaudota tobulinimui.

## 6. Išvada

- Nepriklausomoje imtyje rankiniu būdu patikrinti Item 1, 1A ir 7 – 32 / 32 teisingi (apatinė 95 % riba 0,89); Item 8 – 31 / 32.
- Automatiškai visos keturios dalys tinkamos arba tikrai nėra 93 iš 100 (95 % PI 86–97 %). Rankiniu būdu bent 2 iš 7 neatitikimų yra euristikos klaidos, ne skaidymo.
- **100 % sėkmė nepasiekta ir neteigiama.** Rezultatas taikomas 2019–2026 m. dabartinių listinguotų įmonių originaliems 10-K. Delistinguotų įmonių ir 10-K/A neapima.
