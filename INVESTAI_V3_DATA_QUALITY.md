# INVESTAI V3 – DUOMENŲ KOKYBĖ

Automatiškai sugeneruota x. Duomenų versija `t`, konfigūracija `h`, Git `None`. V2 failai nekeisti.

## 1. Aprėptis

| Rodiklis | Reikšmė |
|---|---|
| CIK istorinėje visatoje (2012+) | None |
| Su V3 XBRL eilutėmis | None |
| Su kainomis | None |
| Kohortų eilučių (2012–2021) | None |
| Unikalių CIK | None |
| Eilučių be kainų (tik jautrumui) | None |
| Senojoje visatoje | – |
| Tapatybės patikra (viešoji dalis / kapitalizacija) |  |

| Metai | Biržoje (PIT) | Be XBRL | Be kainos | Tapatybės neatitikimas (atmesta) | Be požymių | < 30 mln. / < 1 $ | Su kaina | Be kainos (jautrumui) | Pasenę duomenys (> 200 d.) |
|---|---|---|---|---|---|---|---|---|---|

## 2. Tikslai

| Tikslas | Pažymėta | Teigiamų | Būsenos |
|---|---|---|---|

| Metai |
|---|

**Trumpalaikis pikas ≠ realus rezultatas:** None atvejų per 36 mėn. kaina buvo pasiekusi 3×, bet pabaigoje buvo < 3× (realiai 3× pabaigoje – None). 10× per 60 mėn.: pikas be galutinio rezultato – None, galutinis – None. V3 tikslai naudoja tik galutinę grąžą.

## 3. XBRL žymos ir 2017 m. problema (D5)

| Sąvoka | Laikotarpių | V2 naudojo vėliau pateiktą reikšmę | Dalis | Iš jų skiriasi reikšmė | Paveiktų įmonių | Daugiausia (laikotarpio metai) |
|---|---|---|---|---|---|---|

Laikotarpių, kur yra ir „Revenues“, ir ASC 606 žyma: None; iš jų reikšmė skiriasi > 1 % (bendros vs veiklos pajamos): None. V3 tokiu atveju ima anksčiausiai pateiktą; tą pačią dieną – prioritetinę (ASC 606).


## 5. Finansinių duomenų auditas

Pajamų pataisymai: None

**Finansinių metų pabaigos mėnuo (įmonių):** 

**Pateikimo vėlavimas (dienos nuo laikotarpio pabaigos):**

| Laikotarpio metai | Mediana | 90 % | n |
|---|---|---|---|

**Duomenų amžius prognozės dieną:**

| Kohorta | Mediana, d. | Pasenę (> 200 d.) |
|---|---|---|

**Naudotos pajamų žymos:** 

## 6. Praleistos reikšmės

| Požymis | Grupė | Trūksta |
|---|---|---|

## 7. Apsaugos testai

| Testas | Rezultatas | Detalės |
|---|---|---|
| embargo ir purging (y3x36, testas 2017) | ✅ | `{"train_years": [2012, 2013, 2014], "max_label_end": "2017-12-01"}` |
| embargo ir purging (y3x36, testas 2018) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2018-12-01"}` |
| embargo ir purging (y3x36, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_label_end": "2019-12-01"}` |
| embargo ir purging (y3x36, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017], "max_label_end": "2020-12-01"}` |
| embargo ir purging (y3x36, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_label_end": "2021-12-01"}` |
| embargo ir purging (y10x60, testas 2017) | ✅ | `{"train_years": [2012], "max_label_end": "2017-12-01"}` |
| embargo ir purging (y10x60, testas 2018) | ✅ | `{"train_years": [2012, 2013], "max_label_end": "2018-12-01"}` |
| embargo ir purging (y10x60, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014], "max_label_end": "2019-12-01"}` |
| embargo ir purging (y10x60, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2020-12-01"}` |
