# InvestAI V6.4 – modelių eksperimentų planas (tik planas, be mokymo)

**Būsena:** projektas, laukia savininko patvirtinimo. Pakeičia `INVESTAI_V6_MODEL_EXPERIMENT_PLAN.md` dalis, susijusias su embargo, tinkamais tikslais ir išlikimo kontrolėmis. Algoritmų sąrašas ir tinkleliai lieka iš V6.1 plano.

**Tikslas:** išsiaiškinti, ar InvestAI turi tikrą prognozavimo vertę – ne sukurti įspūdingus rezultatus. Neigiamas rezultatas yra tinkamas rezultatas.

## 1. Šeimos (atskiros; jokio bendro balo)

| Šeima | Komponentai | Tikslai šiame plane |
|---|---|---|
| **A. Hidden Gems** | Verslo augimas; augimo kokybė (maržos išlaikymas – `hg_biz_g36_v1` sąlyga) | **Pagrindinis:** `hg_biz_g12_v1`. **Eksperimentinis:** `hg_biz_g36_v1`. **Netinkamas:** `hg_biz_g60_v1` |
| **B. Quality & Value** | Verslo kokybė (modelis); vertinimas – **atskiras deterministinis** `val_rank`, ne tikslas ir ne modelio įvestis kokybės modeliui | **Pagrindinis:** `qv_q12_v1`. **Eksperimentiniai:** `qv_q36_v1`, `qv_q60_v1`, `qv_deterioration36_v1` |
| **C. Stock Prediction** | Santykinė grąža; rizika ir nuosmukis | **Visi blokuoti iki D1** (tik tiriamieji, kai bus duomenų) |

Verslo kokybė ir akcijų grąža lieka atskirai. Strategijos sluoksnis (vėliau) jas sujungia tik kaip filtrus, ne kaip vieną balą. NO ACTION – numatytasis.

## 2. Embargo ir padalijimai (privaloma – `v6/embargo_v64.json`, `v6/validation_v64.py`)

- **Embargo:** E = horizontas + 1 m. → 12 mėn. – 2 m., 36 mėn. – 4 m., 60 mėn. – 6 m. Niekada nemažinamas.
- **Walk-forward:** plečiamas langas; testo metai Y = 2014–2021 (12 mėn.); 36 mėn. – tik tiek, kiek leidžia E.
- **Purge:**
  - mokymo eilutė pašalinama, jei etiketės žinojimo data (vėliausio fakto pateikimas) > testo data arba langas baigiasi po jos;
  - `validate_split()` tai tikrina kiekviename padalijime (testai).
- **Eksperimentų įvestys:** tik `complete` etiketės.
- **Grupavimas:**
  - bootstrap – blokai pagal kohortos metus (pagrindinis) ir pagal įmonę (jautrumas);
  - `group_bootstrap()` ima tik ištisas grupes.
- **Hiperparametrai:** tik paskutinėje mokymo kohortoje su tuo pačiu embargo. Testo metai ir holdout derinimui nenaudojami.

**Faktinės imtys su E = horizontas + 1** (`walk_forward`, V6.3 tikslai):

| Tikslas | Testo metai su pakankamu mokymu | Pastaba |
|---|---|---|
| `hg_biz_g12_v1`, `qv_q12_v1` | 2015–2021 | Pirmas testas 2015 (mokymas 2012–2013) |
| `hg_biz_g36_v1`, `qv_q36_v1`, `qv_deterioration36_v1` | 2017–2021 | Mokymas ≤ Y − 4 |
| `hg_biz_g60_v1`, `qv_q60_v1` | 2019–2020 | Tik 2 testo metai – statistinė galia labai maža |

Tiksli lentelė – `out_v6/stage4/walk_forward_v64.json`.

## 3. Minimalūs imčių reikalavimai

- **Testo metams:** mokyme ≥ 20 teigiamų ir ≥ 2 kohortos; teste ≥ 30 teigiamų. Kitaip metai praleidžiami ir registruojami.
- **Tikslui:** ≥ 4 tinkami testo metai, kad rezultatas būtų vertinamas. Su mažiau – tik aprašomasis. Todėl `hg_biz_g60_v1` ir `qv_q60_v1` nevertinami.
- **Pogrupiui:** < 10 teigiamų – „per maža“, < 30 – „ribota“.

## 4. Etalonai (užfiksuoti prieš eksperimentus)

| Šeima | Etalonai |
|---|---|
| A | `last_growth` (V5 0,601), akceleracija, dydis (public float), parsimoninis logit (5–8 požymiai), atsitiktinis pasiskirstymas (≥ 1 000 sėklų) |
| B | Kokybės taisyklė (V5 0,836), FCF maržos taisyklė (0,819), Piotroski F-score, parsimoninis logit, atsitiktinis |

## 5. Statistika ir daugkartiniai testai

- **Skirtumai prieš stipriausią etaloną:** blokinis bootstrap pagal kohortos metus, 2 000 kartų, 95 % PI. Jautrumas – įmonių klasteriai.
- **Šeima daugkartiniams testams:** visi tikslai × algoritmai × požymių variantai × etalonai × konfigūracijos. Holm (α = 0,05) sprendimams; BH (q = 0,10) – informacijai.
- **Eksperimentų žurnalas** (`v6_experiment_log.jsonl`) – papildomas, nieko nešalinti; registruojami ir nesėkmingi bandymai.

## 6. Priėmimo kriterijai (visi privalomi; vien AUC nepakanka)

1. ΔAUC ir ΔPR-AUC prieš **stipriausią** etaloną: PI apatinė riba > 0 ir reikšminga po Holm.
2. Precision@K (top 10 %) ≥ stipriausias etalonas + 3 p. p.
3. Geriau už etaloną ≥ 70 % testo metų; 2020–2021 režimas vertinamas atskirai ir pranašumas išlieka ir be jo.
4. Pogrupiai: su / be kainų, dydžio kvintiliai, sektoriai – nė viename „pakankamame“ pogrupyje nereikšmingai blogiau.
5. Išlikimo kontrolės (7 sk.) nekeičia išvados.
6. Ablacija: pranašumas neišnyksta pašalinus vieną požymių grupę.
7. Kalibracija – tik jei rodoma tikimybė: BSS > 0 ir priimtina patikimumo kreivė ≥ 2 ne kūrimo kohortose. Kitaip – tik rangai.

## 7. Išlikimo kontrolės (privalomos)

- **Etiketės buvimo jautrumas:**
  - rezultatai pateikiami „tik pilnos“;
  - plius `acquired_unknown` = 0 / 1 ribos (`out_v6/stage4/targets_v6_states_v64.csv.gz`);
  - jei išvada keičiasi tarp ribų – **NEPATIKIMA**.
- **Grupės:** atskiri rezultatai įmonėms su kainomis ir be jų; jokių išvadų tik iš kainuotų.
- **Dydžio požymis:** `log_public_float` (vienodas matas) vietoj mišraus `log_mcap` A ir B šeimose.
- **Trūkumo indikatoriai:** tik tie, kuriuos leidžia V6.2 rinkinys (`missing_indicator_allowed`).
- **Etiketės buvimo daugiamatis zondas:** prieš pirmą modelį, atskirai patvirtinus (tai mokymas).

## 8. Aiškūs nesėkmės kriterijai

Tikslas ir šeima laikomi **„prognozavimo vertė NEĮRODYTA“**, jei įvyksta bent vienas:
- neįvykdytas bet kuris 6 skyriaus kriterijus;
- pranašumas prieš stipriausią etaloną < 0,02 AUC arba PI apima 0;
- pranašumas egzistuoja tik kainuotose įmonėse arba tik 2020–2021 m.;
- jautrumo ribos (`acquired_unknown` 0 / 1) keičia išvados ženklą;
- rezultatas priklauso nuo vienos požymių grupės, kuri koduoja atranką (V6.2 F1 žymos).

**Pateikimas:** neigiamas rezultatas skelbiamas taip pat aiškiai kaip teigiamas. Rezultatas „patvirtintas“ tik pasikartojus perspektyviose kohortose.

## 9. Etapai (kiekvienas – atskiras patvirtinimas)

1. **V6.5a:** daugiamatis etiketės buvimo zondas (mokymas – reikia patvirtinimo).
2. **V6.5b:** A ir B pagrindiniai tikslai (`hg_biz_g12_v1`, `qv_q12_v1`) su 6 algoritmais ir fiksuotais tinkleliais (V6.1 plano 2 sk.).
3. **V6.5c:** eksperimentiniai tikslai – tik aprašomieji, su ribomis.
4. **C šeima** – tik po D1 išsprendimo ir atskiro patvirtinimo.
