# InvestAI V5 – modelių validacija (2 etapas)

Iš anksto nustatyta taisyklė: modelis turi pranašumą, jei jis įveikia ABU: pirminį (iš anksto paskirtą) baseline IR stipriausią baseline (didžiausias testo AUC, be atsitiktinio). Kiekvienam palyginimui VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; (2) reikšminga po Holm korekcijos (α = 0,05) visoje tikslų × modelių × baseline šeimoje; (3) PR-AUC skirtumo vidurkis > 0. Kitaip – pranašumas NEĮRODYTAS.

Walk-forward: kiekvieniems testo metams Y mokoma tik su kohortomis ≤ Y − embargo (embargo = tikslo horizontas). Parametrai fiksuoti iš anksto; L1 C parenkamas tik mokymo duomenyse. Testo duomenys derinimui nenaudoti.

AUC/PR-AUC – rikiavimo kokybė, ne tikimybės. Kalibracija (logit) pateikiama tik informacijai – nepriklausomai nepatvirtinta.

## Holm korekcija (visa šeima)

| Hipotezė | p | slenkstis | reikšminga |
|---|---|---|---|

Pastaba: bootstrap p su 1000 kartojimų negali būti < 0,001; hipotezių šeimoje 0, todėl griežčiausias Holm slenkstis ≈ 0,05 / n.
