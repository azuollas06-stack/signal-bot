# InvestAI V6.3 – atrankos ir išlikimo šališkumo apribojimai

**Šaltinis:** `out_v6/stage3/results.json` → `selection`, `coverage`, `c_family`.

## 1. Etiketės prieinamumas priklauso nuo išlikimo

Etiketės dalis tarp tinkamų eilučių (be finansų, be dydžio ir bazės filtrų, langas pasibaigęs):

| Tikslas | Su kainomis | Be kainų | Etiketės buvimo AUC „listinguota šiandien“ |
|---|---|---|---|
| `hg_biz_g12_v1` | 97,9 % | 83,8 % | 0,571 |
| `hg_biz_g36_v1` | 96,3 % | 56,6 % | 0,700 |
| `hg_biz_g60_v1` | 97,6 % | **38,0 %** | **0,800** |
| `qv_q12_v1` | 83,2 % | 73,3 % | 0,548 |
| `qv_q36_v1` | 59,8 % | – (D4: nežinoma) | 0,612 |
| `qv_q60_v1` | 65,2 % | – | 0,613 |
| `qv_deterioration36_v1` | 84,7 % | – | 0,566 |

**Išvados:**
1. **Ilgo horizonto verslo etiketės** (36–60 mėn.) įmonėms be kainų dažniausiai nežinomos, nes jos išėjo iš SEC – daugiausia dėl įsigijimų. `hg_biz_g60_v1` etikečių buvimas atskiria šiandien listinguotas įmones su AUC 0,80. **Mokymas tik su `complete` etiketėmis = mokymas su išlikusiomis.**
2. **Jautrumo scenarijus** (bankrotas = 0) apima tik bankrotus. Įsigijimai lieka nežinomi, todėl pagal specifikaciją jų negalima laikyti nei sėkme, nei nesėkme.
3. **B 36/60 mėn. ir blogėjimo tikslai** pagal D4 skaičiuojami tik kainuotoms įmonėms ≥ 300 mln. $. Tarp kainuotų 98,8 % įmonių listinguotos ir šiandien (V6.2), todėl šie tikslai iš esmės apibrėžti **išlikusiųjų visatoje**.
4. **Teigiamų dalis:**
   - `qv_q12_v1` – su kainomis 60,9 %, be kainų 45,2 %;
   - `hg_biz_g12_v1` – 19,2 % ir 17,8 %, atitinkamai.

   Grupė (kainų buvimas) susijusi su etikete – ją būtina kontroliuoti arba vertinti atskirai.

## 2. C šeima – D1 vartai

| Horizontas | Išėjimų lange | Su kainomis iki išėjimo | Aprėptis | Bankrotų | Su kainomis | Aprėptis | Vartai |
|---|---|---|---|---|---|---|---|
| 12 mėn. | 1890 | 220 | 11,6 | 182 | 4 | 2,2 | NEPRAEINA |
| 36 mėn. | 5306 | 570 | 10,7 | 609 | 8 | 1,3 | NEPRAEINA |
| 60 mėn. | 8030 | 833 | 10,4 | 952 | 16 | 1,7 | NEPRAEINA |

- **Pagal išėjimo tipą (36 mėn.):** kainos iki išėjimo yra tik įmonėms su tipu:
  - `delisted_other` – 503 iš 915;
  - įsigytoms – 54 iš 3 472;
  - bankrutavusioms – 8 iš 609.
- **Išvada:** Yahoo neturi išbrauktų įmonių kainų. Grąžos tikslai (C) **neskaičiuoti**. Visi 11 C tikslų – `BLOCKED_BY_D1_GATE`.
- **Kas reikalinga:** kainų šaltinis su išbrauktomis įmonėmis (D1) ir atskiras savininko sprendimas.

## 3. Ką tai reiškia toliau (ne sprendimai)

- **Verslo tikslų (A, B) rezultatai** galioja tik visatai, kuri išliko iki lango pabaigos arba pateikė ataskaitas.
  - Vertinant būtina atskirai rodyti grupes su kainomis ir be jų.
  - Būtina pateikti bankroto scenarijaus jautrumą.
- **Ilgo horizonto tikslams** (60 mėn.) nekainuotų įmonių imtis maža (38 % etikečių) ir atrinkta pagal išlikimą.
- **2020–2021 m. kohortos** netipinės (COVID atsigavimas: `hg_biz_g12_v1` 30–33 %).
