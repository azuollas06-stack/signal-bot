# INVESTAI C4 – etikečių suderinimas (tik palyginimas)

- **Data:** 2026-12-10.
- **Šaka:** `investai-c4-impl`.
- **Savininko sprendimas Nr. 3:** naudoti užšaldytas V6.3 etiketes. Perskaičiavimas – tik palyginimo ataskaita, nieko tyliai nepakeičiant.
- **Ši ataskaita nekeičia jokio artefakto.**

## 1. Užšaldytos etiketės

| Elementas | Reikšmė | Patikra |
|---|---|---|
| Failas | `out_v6/stage3/targets_v6.csv.gz` | Nepakeistas |
| SHA-256 | `c78e7e56…dedd` | ✅ sutampa (`targets_sha_ok`, paleidimas 48640633158) |
| Eilučių tapatybė | Raktas (`cik`, `t`) – ta pati V6.2 kūrimo aibė (26 073), panelės SHA `133511da…` | ✅ (`panel_sha_ok`) |
| H1 eilutės | Neliestos (tik 2012–2021, `SealedReadGuard`) | ✅ |

## 2. Perskaičiavimas

**Metodas:**
- Kiekvienai kūrimo eilutei, kurios V6.3 būsena `complete` (g12 ir q12), etiketė perskaičiuota **užšaldyta** `v6.targets_v6.compute`.
- Naudotos visos dabartinės SEC serijos (etiketėms leidžiami duomenys po t).
- Kontekstas – iš panelės ir V6.3 (`fin_class`, `sic`, kapitalizacija); išėjimas `(False, None)` – `complete` eilutės išėjimo neturėjo.
- Lyginama: būsena, etiketė (0 / 1), prieinamumo data.

| Tikslas | Palyginta | Būsena ≠ complete | Etiketė skiriasi | Prieinamumo data skiriasi |
|---|---|---|---|---|
| g12 + q12 kartu | 40 760 | 0 | 0 | 0 |

**Išvada:** dabartiniai SEC duomenys (2026-12-10 failas) su užšaldyta logika atkuria visas V6.3 `complete` etiketes tiksliai. Etikečių šaltinio dreifo nėra.

## 3. Ko nelyginta (apribojimai)

1. **Ne `complete` eilutės** (`incomplete_window`, `exit_in_window`, `data_missing` ir kt.) – nelygintos, nes jų būsena priklauso nuo išėjimo ir kainų duomenų (D1 neišspręstas).
2. **`qv_deterioration36_v1` ir kiti tikslai** – nelyginti (registracijos juodraštyje – aprašomieji arba blokuoti).
3. **Etikečių PIT:** C4 PIT griežtumas taikomas **požymiams**. Etiketės pagal apibrėžimą naudoja duomenis po t. Embargo (horizontas + 1 m.) užtikrina, kad mokymo etiketės žinomos iki testo datos (`v6/validation_v64.py`).
4. **Nepriklausomo kelio nėra:** etiketės perskaičiuotos tuo pačiu užšaldytu kodu. Palyginimas tikrina šaltinio dreifą, ne logiką.

## 4. Sprendimas

Pakeitimų nereikia. C4 naudoja V6.3 etiketes be pakeitimų.
