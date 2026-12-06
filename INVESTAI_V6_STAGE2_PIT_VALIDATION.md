# InvestAI V6.2 – PIT ir formulių suderinamumo patikra

Paleidimas: GitHub Actions `47643988739`, kodas `aaabbad`, duomenų versija `v6s2-v4-4dd707e2041306f1-41ae2acf`. Rezultatai: `out_v6/stage2/results.json` → `pit`, `dm_consistency`.

Visi testai vykdyti tik su kūrimo kohortomis (2012–2021). H1 tikslai neskaičiuoti.

## 1. Santrauka

| Patikra | Imtis | Rezultatas |
|---|---|---|
| Nauji finansiniai požymiai (22) – faktai nupjauti ties t | 400 eilučių | **0 skirtumų** |
| Nauji rinkos požymiai (12) – kainos ir faktai nupjauti ties t | 300 kainuotų eilučių | **`ps_own_hist20`: 40 skirtumų**, kiti 11 – 0 |
| Skerspjūvio procentiliai – pridėjus „ateities“ eilutes | Visa kainuota lentelė | **Nesikeičia** |
| NT 10-K / 10-Q – pranešimai nupjauti ties t | 400 | 0 skirtumų |
| Form 4 (8 požymiai) – pranešimai ir sandoriai nupjauti ties t | 300 | 0 skirtumų |
| FRED – vintažas ir stebėjimo data ≤ t | 10 datų × 3 serijos | 0 pažeidimų |
| Istorinis SIC | 26 073 eilutės | 25 647 – 10-K antraštė ≤ t; 426 – dabartinis SIC (nėra antraštės ≤ t) |
| Esami V5 požymiai (pakartotinė patikra) | 150 | Ketvirtiniai 0, `extra5` 0 skirtumų |
| V6 formulės ↔ DM variklis (12 rodiklių) | 2 000 eilučių | **2 000 / 2 000 sutampa** kiekvienam rodikliui |

Apsauga „V6 nauji požymiai nesikeičia pašalinus vėliau pateiktus duomenis“ – **nepavyko** dėl `ps_own_hist20`. Apsauga nebuvo lemianti: pagal iš anksto užregistruotą taisyklę E1 požymis pašalintas iš užšaldyto rinkinio.

## 2. `ps_own_hist20` – kodėl nepavyko

- **Kas skaičiuojama:** požymis kartoja V4 funkciją `ps_history_pct` (n = 20 ketv.). Kiekvieno praeities ketvirčio kaina gaunama taip: Yahoo `close` (pakoreguota visiems vėlesniems skaidymams) × visų vėlesnių skaidymų koeficientas.
- **Kodėl testas rodo skirtumą:** nupjovus kainų eilutę ties t, dingsta po t įvykę skaidymai. Tada atkurta „faktinė“ istorinė kaina tampa kita.
- **Mūsų vertinimas – tikėtina, kad tai testo konstrukcijos efektas, o ne nuotėkis.** Su visa eilute atkuriama faktinė tos dienos kaina. Su nupjauta eilute kaina lieka pakoreguota ateities skaidymams, todėl būtent ji neteisinga. Ateities informacija naudojama tik Yahoo jau pritaikytam koregavimui atšaukti.
- **Ta pati savybė** galioja V3 kapitalizacijai (`mcap`) ir V4 `ps_hist_pct`. V3/V4 tai tikrino atskiru testu (`splits_and_dividends`), ir šiame paleidime jis praėjo. Kiti nauji rinkos požymiai testą praėjo, nes:
  - naudoja `adjclose` santykius – jie nepriklauso nuo vienodo masto koregavimo;
  - arba kapitalizaciją gauna kaip įvestį, nepakeistą abiejuose skaičiavimuose.
- **Sprendimas:** taisyklė E1 („bet koks skirtumas → pašalinama“) užregistruota iš anksto, todėl `ps_own_hist20` lieka **pašalintas** iš `feature_set_v6`. Taisyklės ir rinkinio pagal rezultatą nekeičiame.
- **Siūlymas naujai versijai** (tik su patvirtinimu): testas, kuris nupjauna kainas, bet skaidymų koeficientą ima iš pilnos eilutės, arba lygina su nekoreguotomis kainomis. Tai pakeistų tik testą, ne požymį.

## 3. Rinkos požymių PIT ribos

- **Kas patikrinta:** naudojami tik mėnesiai ≤ t. Ateities kainų pakeitimas (×5 po t) požymių nekeičia – tai patikrinta ir vieneto teste.
- **Likutinė rizika – Yahoo atgaliniai koregavimai** (dividendai, skaidymai). Jie vienodai keičia visas reikšmes iki t, todėl grąžų santykiai nesikeičia. Absoliučios kainos ir apyvarta (`amihud12`: `close × volume`) yra suderinto masto, todėl dolerinė apyvarta skaidymams nejautri.
- **Licencijavimas:** Yahoo duomenys – tik vidiniam naudojimui (D2).

## 4. DM ↔ požymių formulės

- **Vienas formulių šaltinis:** `v6/formulas.py`. Jo ribiniai atvejai tokie patys kaip DM varikliui: trūksta → None, vardiklis 0 arba < 0 → None, IC ≤ 0 → None.
- **Kaip palyginta:** 2 000 atsitiktinių ne bankų eilučių. Iš tų pačių metinių (TTM) įvesčių sudaryta minimali DM ataskaita ir paleistas `v5.research.derived.compute`.

| Rodiklis | Sutampa | Neatitikimų |
|---|---|---|
| fcf, fcf_minus_sbc, shareholder_returns | 2 000 | 0 |
| gross_margin, operating_margin, net_margin, fcf_margin | 2 000 | 0 |
| cash_conversion, fcf_conversion, capex_to_cfo, sbc_to_revenue | 2 000 | 0 |
| roic_proxy | 2 000 | 0 |

- **Ką reiškia „sutampa“:** sutampa ir reikšmė (≤ 1e-9), ir prieinamumas (abu None arba abu skaičius). V6 požymiai `roic_proxy`, `op_margin`, `fcf_minus_sbc_margin`, `rule_of_40`, `sh_return_yield` naudoja šias formules – E2 taisyklė nepritaikyta nė vienam.
- **Pakeitimas prieš paleidimą:** kad atitiktų DM, einamojo laikotarpio įvestys imamos tik su **tiksliai ta pačia** pabaigos data (ne ± 5 d.).
- **Bankai** palyginime neįtraukti. DM jiems sąmoningai nepateikia bendrų rodiklių (D5), o A ir B šeimose jie neįtraukiami.

**Esami V3/V5 požymiai, palyginti su DM (informacija, ne taisyklė):**

| V5 požymis | DM rodiklis | Abu turi reikšmę | Tik V5 | Tik DM | Sutampa (1e-6) | Mediana |skirtumas| |
|---|---|---|---|---|---|---|
| `fcf_margin` | fcf_margin | 1 702 | 260 | 0 | 100 % | 0 |
| `gm` | gross_margin | 1 141 | 0 | 0 | 100 % | 0 |
| `cash_conv` | cash_conversion | 1 259 | 0 | 0 | 100 % | 0 |
| `sbc_rev` | sbc_to_revenue | 1 757 | 0 | 0 | 100 % | 0 |
| `roic` | roic_proxy | 448 | 1 111 | 1 | 0 % | 0,028 |

**Išvados:**
- Kai abu turi reikšmę, V3 FCF marža, bendroji marža, pinigų konversija ir SBC dalis sutampa su DM 100 %.
- **`fcf_margin`:** 260 eilučių V3 turi reikšmę, o DM – ne. V3 leidžia ± 5 d. pabaigos neatitikimą, o DM reikalauja tikslaus sutapimo. Tai skirtingos tolerancijos, ne klaida. Modelių požymio nekeičiame (V5 rezultatai užšaldyti).
- **`roic` ir `roic_proxy`:** tai **skirtingi apibrėžimai** – V3 po mokesčių su kitu IC, V6/DM prieš mokesčius. Spearman ρ = 0,987, bet reikšmės skiriasi. Pagal klasterių taisyklę atstovu lieka `roic`, todėl `roic_proxy` netinka logit (R2).

## 5. Ko PIT testai neapima

- **Yahoo kainų visata pati yra atrinkta pagal ateitį:** kainos yra beveik tik išlikusioms įmonėms (4.4: AUC 0,982). Tai ne PIT, o atrankos klausimas – žr. atrankos ataskaitą.
- **SEC duomenys atsisiųsti 2026 m.** „Anksčiausiai pateiktos versijos“ taisyklė (V3) apsaugo nuo vėlesnių pataisymų, bet ne nuo XBRL žymų, kurias SEC vėliau galėjo perklasifikuoti savo apdorojime.
- **Form 4 rinkinio ketvirčių failai paskelbti 2022-09-02** (HTTP Last-Modified). Juose gali būti SEC vėliau pataisytų įrašų. Filtras „pateikta ≤ t“ taikomas pranešimo datai.
