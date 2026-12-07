# InvestAI V6.3 – tikslų aprėpties ataskaita

**Šaltinis:** `out_v6/stage3/results.json`. Paleidimas `47826282132`, kodas `109aafb`.
**Lentelė:** V6.2 lentelė (SHA-256 `133511da…eefe9`) – 26 073 eilutės, 5 017 įmonių, kohortos 2012–2021. H1 ir 2022+ neskaičiuoti.

## 1. Būsenų santrauka

**Būsenos:**
- `complete` – etiketė apskaičiuota;
- `exit_in_window` – įmonė išėjo iš SEC lange, ataskaitų nebėra;
- `data_missing` – langas pasibaigęs, bet trūksta reikalingo fakto;
- `base_stale` – paskutinis žinomas TTM laikotarpis toks senas, kad pirmasis ateities taškas ≤ t;
- `base_too_small` – A šeimoje bazinės pajamos ≤ 5 mln. $;
- `excluded_financial` – bankas ar draudikas pagal istorinį SIC (įsk. 6324);
- `size_unknown`, `below_size_threshold` – B 36/60 mėn. ir blogėjimo tikslams (D4: PIT kapitalizacija ≥ 300 mln. $; be kainų – nežinoma).

| Tikslas | Teigiamų | Neigiamų | Teig. dalis | complete | incomplete_window | exit_in_window | data_missing | data_missing_base | base_stale | base_too_small | excluded_financial | size_unknown | below_size_threshold |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `hg_biz_g12_v1` | 3981 | 17361 | 18,6 | 21342 | 0 | 1211 | 367 | 0 | 258 | 1375 | 1520 | 0 | 0 |
| `hg_biz_g36_v1` | 2008 | 16513 | 10,8 | 18521 | 0 | 3923 | 734 | 0 | 0 | 1375 | 1520 | 0 | 0 |
| `hg_biz_g60_v1` | 968 | 13805 | 6,6 | 14773 | 2781 | 5449 | 377 | 0 | 0 | 1173 | 1520 | 0 | 0 |
| `qv_q12_v1` | 10654 | 8764 | 54,9 | 19418 | 0 | 1353 | 3371 | 0 | 411 | 0 | 1520 | 0 | 0 |
| `qv_q36_v1` | 1079 | 5764 | 15,8 | 6843 | 0 | 167 | 4302 | 0 | 125 | 0 | 1520 | 10158 | 2958 |
| `qv_q60_v1` | 654 | 5706 | 10,3 | 6360 | 1678 | 186 | 3102 | 0 | 111 | 0 | 1520 | 10158 | 2958 |
| `qv_deterioration36_v1` | 3462 | 6227 | 35,7 | 9689 | 0 | 103 | 1520 | 0 | 125 | 0 | 1520 | 10158 | 2958 |

**Statusas pagal tikslą:**

| Tikslas | Statusas | Pastaba |
|---|---|---|
| `hg_biz_g12_v1`, `hg_biz_g36_v1`, `qv_q12_v1`, `qv_deterioration36_v1` | **Apskaičiuota** | Kohortos 2012–2021 |
| `hg_biz_g60_v1`, `qv_q60_v1` | **Apskaičiuota iš dalies** | 2021 m. kohortos langas baigsis 2027-04-30 → `incomplete_window` |
| `qv_q36_v1`, `qv_q60_v1`, `qv_deterioration36_v1` | Apskaičiuota tik kainuotoms ≥ 300 mln. $ | D4: įmonėms be kainų kapitalizacija nežinoma → `size_unknown` (10 158 eil.) |
| `hg_biz_ps_g36_v1` | **Neapskaičiuota** | Nėra savininko V6.3 sąraše |
| 11 C šeimos tikslų | **Neapskaičiuota – BLOCKED_BY_D1_GATE** | Žr. 5 skyrių |

## 2. Pagal įmonę

| Tikslas | Įmonių iš viso | Su etikete | Su teigiama | Etikečių / įmonę (med.) | Maks. | 10 įmonių dalis teigiamų |
|---|---|---|---|---|---|---|
| `hg_biz_g12_v1` | 5017 | 4103 | 2160 | 4.0 | 10 | 2,0 |
| `hg_biz_g36_v1` | 5017 | 3537 | 1024 | 5.0 | 10 | 3,8 |
| `hg_biz_g60_v1` | 5017 | 2840 | 466 | 5.0 | 9 | 7,8 |
| `qv_q12_v1` | 5017 | 3996 | 2332 | 4.0 | 10 | 0,9 |
| `qv_q36_v1` | 5017 | 1584 | 305 | 4.0 | 10 | 9,3 |
| `qv_q60_v1` | 5017 | 1393 | 183 | 4.0 | 9 | 13,8 |
| `qv_deterioration36_v1` | 5017 | 1684 | 1116 | 6.0 | 10 | 2,9 |

**Koncentracija:** teigiamos etiketės nesusitelkusios – 10 įmonių turi ≤ 14 % teigiamų etikečių. Didžiausia koncentracija – `qv_q60_v1` (13,8 %).
**Pastaba:** vienos įmonės etiketės skirtingais metais persidengia laike (36/60 mėn. langai). Tai sprendžia embargo ir grupavimas pagal įmonę – žr. PIT ataskaitą.

## 3. Pagrindiniai pjūviai

- **Metai:**
  - `hg_biz_g12_v1` teigiama dalis 2012–2019 m. – 12,5–19,0 %, bet **2020 m. – 30,0 %, 2021 m. – 33,3 %** (COVID atsigavimas, žema bazė);
  - `qv_deterioration36_v1` auga nuo 23,0 % (2012) iki 45,9 % (2021);
  - `qv_q12_v1` mažėja nuo 61,1 % iki 42,8 %.

  Metų struktūra stipri – vertinant reikia lyginti metų viduje.
- **Dydis (public float kvintiliai, vienodas matas):**
  - mažiausios įmonės dažniau auga: `hg_biz_g12_v1` Q1 23,1 % → Q5 12,2 %;
  - didesnės dažniau kokybiškos: `qv_q12_v1` Q1 29,3 % → Q5 80,8 %.
- **Sektorius:**
  - Kasyba ir energetika – didžiausias blogėjimo dažnis (63,6 %) ir augimo svyravimai;
  - Mažmeninė prekyba – mažiausias augimo dažnis (`hg_biz_g12_v1` 8,0 %);
  - Finansų ir NT sektoriaus etiketės dalis maža, nes bankai ir draudikai neįtraukiami.
- **Kainų buvimas:** žr. atrankos ataskaitą.

## 4. Pilnos lentelės

`out_v6/stage3/tables/`:
- `by_year.md`, `by_priced.md`;
- `by_size_mixed.md`, `by_public_float_quintile.md`;
- `by_sector_hist.md`, `by_listed_now.md`;
- `by_company.md`, `summary.md`.

## 5. C šeima

Grąžos ir etiketės **neapskaičiuotos** – D1 duomenų vartai nepraeina:

| Horizontas | Išėjimų lange | Su kainomis iki išėjimo | Aprėptis | Bankrotų | Su kainomis | Aprėptis | Vartai |
|---|---|---|---|---|---|---|---|
| 12 mėn. | 1890 | 220 | 11,6 | 182 | 4 | 2,2 | NEPRAEINA |
| 36 mėn. | 5306 | 570 | 10,7 | 609 | 8 | 1,3 | NEPRAEINA |
| 60 mėn. | 8030 | 833 | 10,4 | 952 | 16 | 1,7 | NEPRAEINA |

- **Riba:** ≥ 90 % (bankrotų – ≥ 80 %), V5 4 etapo planas.
- **Kainų būsenos** (be grąžų):
  - 12 ir 36 mėn. – visos 15 390 kainuotų eilučių turi kainą lango pabaigoje;
  - 60 mėn. – 13 144 turi, 2 246 (2021 kohorta) – `incomplete_window`.

  Kainuotų įmonių išėjimų beveik nėra, nes Yahoo turi beveik vien išlikusias įmones.
