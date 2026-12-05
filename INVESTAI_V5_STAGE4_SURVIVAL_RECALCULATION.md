# InvestAI V5 – 4.3 etapas: Financial Survival perskaičiavimas pilnoje visatoje

Paleidimas: 2026-12-05T20:19:49.323731+00:00 → 2026-12-05T20:33:28.724693+00:00 · duomenų versija `v5s4-v4-d01cd16b41ff42ff-22206450` · būsena **ok**

> Tai **finansinio žlugimo** (bankrotas arba išbraukimas be įsigijimo per 36 mėn.) modelio vertinimas, **ne grąžos prognozė**. Tik walk-forward vertinimas su embargo; modelis neišsaugomas ir nenaudojamas jokiems reitingams ar signalams. Specifikacija ta pati kaip V4 (požymiai, HGB / logit); pakeista tik visata.

## Visatos pokytis

| | V4 (užšaldyta) | V5 4.3 |
|---|---|---|
| Eilučių su etikete | 17386 | 26059 |
| Dalis su kainomis | 88,3 % | 59,0 % |
| Žlugimo dažnis (S2) | 3,8 % | 5,8 % |
| Bankrotų (S1) teigiamų | – | 609 |

V4 visata atmesdavo ~81,5 % įmonių be kainų (500 d. viešosios dalies taisyklė); V5 naudoja ≤ 600 d. Įmonės be kainų lieka – jų išėjimai iš SEC duomenų, todėl žlugimo etiketėms išlikimo šališkumas netaikomas.

## Etikečių ir požymių prieinamumas

| Grupė | n | S2 teigiamų | S1 teigiamų | S2 dažnis | be etiketės |
|---|---|---|---|---|---|
| be kainų | 10674 | 1013 | 601 | 9,5 % | 9 |
| su kainomis | 15385 | 511 | 8 | 3,3 % | 0 |

Išėjimų tipai per 36 mėn. (SEC duomenys; iš jų – S1 ir S2):

| Grupė | Tipai |
|---|---|
| be kainų | {'none': 5947, 'acquired': 3418, 'bankrupt': 601, 'delisted_other': 412, 'went_private': 296, 'unknown': 9} |
| su kainomis | {'none': 14815, 'delisted_other': 503, 'acquired': 54, 'bankrupt': 8, 'went_private': 5} |

| Požymis | trūksta (su kainomis) | trūksta (be kainų) |
|---|---|---|
| `cash_runway_y` | 3,2 % | 2,6 % |
| `current_ratio` | 15,7 % | 13,1 % |
| `quick_ratio` | 15,7 % | 13,1 % |
| `current_ratio_chg` | 19,2 % | 14,1 % |
| `netdebt_ebitda` | 34,8 % | 40,8 % |
| `debt_equity` | 35,4 % | 42,4 % |
| `neg_equity` | 1,5 % | 3,6 % |
| `liab_assets` | 24,3 % | 21,3 % |
| `int_cov` | 47,3 % | 44,9 % |
| `debt_g` | 45,7 % | 47,4 % |
| `fcf_margin` | 1,8 % | 1,9 % |
| `burn_to_cash` | 0,3 % | 0,3 % |
| `cfo_pos_share` | 2,1 % | 0,2 % |
| `fcf_conv` | 34,8 % | 40,6 % |
| `dilution` | 5,1 % | 10,1 % |
| `sbc_rev` | 13,7 % | 10,4 % |
| `eq_issue_assets` | 32,6 % | 31,5 % |
| `gm_chg` | 46,7 % | 48,3 % |
| `opmargin_chg` | 23,1 % | 18,3 % |
| `roa` | 0,4 % | 0,6 % |
| `roic` | 23,9 % | 23,4 % |
| `gm_stab` | 32,4 % | 36,0 % |
| `asset_turn` | 0,1 % | 0,2 % |
| `rev_g` | 7,6 % | 5,5 % |

## A. V4 specifikacija pilnoje visatoje (tas pats kodas: fs_hgb, fs_logit, atsitiktinis; testas 2017–2021)

| Modelis | S2 n / teig. | S2 AUC | S2 AUC dydžio grupėse | S2 tikslumas top 30 dydžio grupėse | S1 AUC | V4 (užšaldyta) S2 AUC |
|---|---|---|---|---|---|---|
| fs_hgb | 13653 / 807 | 0,726 | 0,729 | 19,3 % | 0,789 | 0,695 |
| fs_logit | 13653 / 807 | 0,694 | 0,704 | 17,3 % | 0,751 | 0,665 |
| random | 13653 / 807 | 0,460 | 0,458 | 4,0 % | 0,467 | – |

fs_hgb prieš atsitiktinį (S2, AUC dydžio grupėse): Δ 0,271 [95 % PI 0,238; 0,303]; geriau 4 iš 5 metų.
Bazinis S2 dažnis teste 5,9 %; 30 rizikingiausių pagal fs_hgb kiekvienoje dydžio grupėje – S2 dažnis 19,3 %, 30 saugiausių – 0,0 %.
Pastaba: V4 dydžio grupės įmonėms be kainų skaičiuojamos pagal public float (ne rinkos kapitalizaciją) – grupių palyginimas apytikslis.

## B. Žlugimas (S2 = distress36) – V5 vertinimo karkasas, V4 požymiai, testas 2015–2021, embargo 3 m.

| Modelis / baseline | n | teig. | AUC | PR-AUC | top 10 % tikslumas |
|---|---|---|---|---|---|
| logit | 18757 | 1114 | 0,693 | 0,128 | 16,2 % |
| l1 | 18757 | 1114 | 0,696 | 0,131 | 16,1 % |
| hgb | 18757 | 1114 | 0,694 | 0,139 | 19,0 % |
| size | 18757 | 1114 | 0,559 | 0,087 | 11,2 % |
| random | 18757 | 1114 | 0,468 | 0,054 | 5,0 % |
| runway_rule | 18757 | 1114 | 0,593 | 0,085 | 13,3 % |

| Palyginimas | ΔAUC [95 % PI] | p |
|---|---|---|
| hgb_vs_runway_rule | 0,101 [0,081; 0,122] | 0,000 |
| hgb_vs_size | 0,134 [0,107; 0,160] | 0,000 |
| hgb_vs_random | 0,226 [0,201; 0,250] | 0,000 |
| l1_vs_runway_rule | 0,103 [0,085; 0,121] | 0,000 |
| l1_vs_size | 0,136 [0,111; 0,160] | 0,000 |
| l1_vs_random | 0,229 [0,205; 0,253] | 0,000 |
| logit_vs_runway_rule | 0,100 [0,081; 0,118] | 0,000 |
| logit_vs_size | 0,133 [0,107; 0,156] | 0,000 |
| logit_vs_random | 0,225 [0,202; 0,249] | 0,000 |

Pagal grupę (AUC):

- be kainų: logit 0,705, l1 0,709, hgb 0,732, size 0,650, random 0,469, runway_rule 0,627
- su kainomis: logit 0,621, l1 0,623, hgb 0,612, size 0,267, random 0,466, runway_rule 0,489
- Teigiamų pagal grupę (testas): {'0': 737, '1': 377}

## B. Bankrotas (S1 = bk36) – V5 vertinimo karkasas, V4 požymiai, testas 2015–2021, embargo 3 m.

| Modelis / baseline | n | teig. | AUC | PR-AUC | top 10 % tikslumas |
|---|---|---|---|---|---|
| logit | 18757 | 452 | 0,815 | 0,105 | 11,6 % |
| l1 | 18757 | 452 | 0,821 | 0,109 | 12,2 % |
| hgb | 18757 | 452 | 0,804 | 0,140 | 13,8 % |
| size | 18757 | 452 | 0,731 | 0,049 | 5,2 % |
| random | 18757 | 452 | 0,476 | 0,022 | 1,9 % |
| runway_rule | 18757 | 452 | 0,675 | 0,049 | 7,2 % |

| Palyginimas | ΔAUC [95 % PI] | p |
|---|---|---|
| hgb_vs_runway_rule | 0,129 [0,099; 0,158] | 0,000 |
| hgb_vs_size | 0,073 [0,045; 0,099] | 0,000 |
| hgb_vs_random | 0,329 [0,295; 0,362] | 0,000 |
| l1_vs_runway_rule | 0,146 [0,121; 0,171] | 0,000 |
| l1_vs_size | 0,090 [0,065; 0,115] | 0,000 |
| l1_vs_random | 0,345 [0,312; 0,380] | 0,000 |
| logit_vs_runway_rule | 0,139 [0,113; 0,165] | 0,000 |
| logit_vs_size | 0,083 [0,058; 0,109] | 0,000 |
| logit_vs_random | 0,338 [0,305; 0,373] | 0,000 |

Pagal grupę (AUC):

- be kainų: logit 0,766, l1 0,773, hgb 0,790, size 0,647, random 0,478, runway_rule 0,647
- Teigiamų pagal grupę (testas): {'0': 447, '1': 5}

## Atrankos šališkumas

- Ar V4 žlugimo požymiai atskiria „su kainomis“ nuo „be kainų“ (HGB, mokymas ≤ 2016, testas 2017–2021): AUC **0,707** (0,5 – neatskiria). Kuo aukštesnis, tuo labiau modelis visoje visatoje gali mokytis atrankos, ne finansinės būklės.
- Didžiausi trūkumų skirtumai tarp grupių: {'debt_equity': [0.3536, 0.4242], 'netdebt_ebitda': [0.3484, 0.4075], 'fcf_conv': [0.3479, 0.4056], 'current_ratio_chg': [0.192, 0.1408], 'dilution': [0.051, 0.1011], 'opmargin_chg': [0.2308, 0.183], 'gm_stab': [0.3238, 0.3601], 'sbc_rev': [0.1373, 0.1043]}.
- Todėl rezultatai pateikiami ir atskirai pagal grupę; išvados – tik apie žlugimo rikiavimą, ne apie grąžą.

## Etikečių ypatumas: bankrotai beveik vien tarp įmonių be kainų

- S1 (bankrotas per 36 mėn.) teigiamų: be kainų 601, su kainomis 8. Įmonių su kainomis bankrotai SEC duomenyse dažniausiai matomi kaip `delisted_other` (išbraukimas iš biržos anksčiau nei bankroto pranešimas), todėl S1 iš esmės aprašo įmones be kainų.
- Kadangi modelis gali atskirti grupes (atrankos AUC aukščiau), S1 ir S2 AUC visoje visatoje iš dalies atspindi skirtumą tarp grupių, ne tik finansinę būklę. Patikimesnis rodiklis – AUC kiekvienoje grupėje atskirai.
- S2 (žlugimas) įmonėms su kainomis: hgb AUC 0,612, be kainų – 0,732; įmonėms su kainomis modelis veikia gerokai silpniau; bendras AUC iš dalies atspindi grupių skirtumą.
- Su V4 užšaldytu rezultatu tiesiogiai lyginti negalima: kita visata (įtrauktos įmonės be kainų), kiti testo metai.

## Apribojimai

- `delisted_other` ≠ bankrotas (gali būti savanoriškas išregistravimas ar perėjimas į OTC); S1 ir S2 vertinami atskirai.
- Testo metai persidengia rinkos režimais; bankrotų mažai – PI plačios.
- Kalibracija nevertinama – balai nėra tikimybės.
- Modelis nėra produkcinis ir nenaudojamas jokiam rikiavimui.

