# InvestAI V6.3 – PIT ir embargo patikra

**Šaltinis:** `out_v6/stage3/results.json` → `checks`, `embargo`.

## 1. PIT taisyklės etiketėms

| Taisyklė | Įgyvendinimas | Patikra |
|---|---|---|
| Bazė žinoma datai t | Naujausias TTM pajamų laikotarpis, pasibaigęs ≤ t ir pateiktas ≤ t (≤ 500 d. senumo) | 0 pažeidimų |
| Etiketė tik iš duomenų po t | Ateities taškai e_k = bazė + k m. (± 25 d.), **pabaiga > t**; kitaip `base_stale` | 0 pažeidimų |
| Pateikimo riba | Tik faktai, pateikti ≤ t + horizontas + 120 d. (anksčiausia versija) | Pašalinus vėlesnius – 0 skirtumų (500 × 7) |
| Nepasibaigęs langas | Jei t + horizontas + 120 d. > šiandien → `incomplete_window`, ateities duomenys neskaitomi | Testas |
| Trūksta → NaN | Niekada 0 (V5 capex = 0 pašalintas) | Testas |
| Tikslai ≠ požymiai | Nė vienas tikslo ID nėra V6.2 rinkiniuose | Apsauga ✅ |
| H1 ir 2022+ | Lentelėje tik 2012–2021 | Apsauga ✅ |

## 2. Embargo (walk-forward)

Kiekvienai etiketei įrašyta **žinojimo data** – vėliausio panaudoto fakto pateikimo data. Tada patikrinta: testo metams Y (2014–2021) ir embargo E, ar mokymo kohortų (≤ Y − E) etiketės buvo žinomos iki testo datos Y-12-31, ir ar jų langas nesibaigė po jos.

| Tikslas | Horizontas | Protokolo min. embargo (m.) | Reikalingas pagal duomenis (m.) | Etiketė žinoma po t (d.): mediana / p95 / maks. |
|---|---|---|---|---|
| `hg_biz_g12_v1` | 12 | 1 | 2 | 310.0 / 343.0 / 484.0 |
| `hg_biz_g36_v1` | 36 | 3 | 4 | 1039.0 / 1073.0 / 1214.0 |
| `hg_biz_g60_v1` | 60 | 5 | 6 | 1770.0 / 1804.0 / 1946.0 |
| `qv_q12_v1` | 12 | 1 | 2 | 310.0 / 343.0 / 484.0 |
| `qv_q36_v1` | 36 | 3 | 4 | 1040.0 / 1120.0 / 1214.0 |
| `qv_q60_v1` | 60 | 5 | 6 | 1770.0 / 1861.0499999999993 / 1946.0 |
| `qv_deterioration36_v1` | 36 | 3 | 4 | 1038.0 / 1072.0 / 1214.0 |


**Svarbi išvada: verslo tikslams embargo = horizontas yra NEPAKANKAMAS.**
- **Kodėl:** etiketės paaiškėja tik po ataskaitų pateikimo – mediana 310 d. 12 mėn. tikslui, maksimumas 484 d.
- **Pavyzdys:** su E = 1 metai 90 `hg_biz_g12_v1` etikečių iš ankstesnės kohortos testo dieną dar nežinomos.
- **Kiek reikia:** embargo = **horizontas + 1 metai** – 2, 4 ir 6 metai.
- **Ar tai keičia taisyklę:** ne. Validacijos protokolas leidžia „E ≥ horizontas“, todėl tai ne taisyklės keitimas. Rekomenduoju užfiksuoti E = horizontas + 1 kaip privalomą V6.4+ (reikia patvirtinimo). V5 `biz25` jau naudojo 2 metus.

| Tikslas | E (metai) | Etiketė žinoma po testo datos | Langas persidengia su testo data |
|---|---|---|---|
| `hg_biz_g12_v1` | 1 | 90 | 0 |
| `hg_biz_g12_v1` | 2 | 0 | 0 |
| `hg_biz_g36_v1` | 3 | 129 | 0 |
| `hg_biz_g36_v1` | 4 | 0 | 0 |
| `hg_biz_g60_v1` | 5 | 64 | 0 |
| `hg_biz_g60_v1` | 6 | 0 | 0 |
| `qv_q12_v1` | 1 | 85 | 0 |
| `qv_q12_v1` | 2 | 0 | 0 |
| `qv_q36_v1` | 3 | 226 | 0 |
| `qv_q36_v1` | 4 | 0 | 0 |
| `qv_q60_v1` | 5 | 178 | 0 |
| `qv_q60_v1` | 6 | 0 | 0 |
| `qv_deterioration36_v1` | 3 | 44 | 0 |
| `qv_deterioration36_v1` | 4 | 0 | 0 |

**Persidengiantys langai:**
- vienos įmonės gretimų kohortų 36/60 mėn. langai persidengia;
- embargo ≥ horizontas + 1 užtikrina, kad mokymo langai baigiasi iki testo datos (0 persidengimų);
- bootstrap ir kryžminė patikra turi grupuoti pagal metus ir įmonę (protokolas – blokai pagal kohortos metus).

## 3. Ko šis auditas neapima

- **Ankstyvos versijos:** SEC duomenys atsisiųsti 2026-12-07. Naudojama anksčiausia pateikta fakto versija, bet SEC galėjo vėliau perklasifikuoti žymas savo apdorojime.
- **Išėjimų datos ir tipai:** paimti iš V2 visatos (SEC submissions). Jų tikslumas tikrintas V5 4.4 etape, čia – ne.
