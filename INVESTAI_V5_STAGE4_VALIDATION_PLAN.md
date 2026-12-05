# InvestAI V5 – 4 etapas: iš anksto registruojamas vertinimo planas

Būsena: **projektas, laukia savininko patvirtinimo.** Po patvirtinimo šis dokumentas užfiksuojamas commit'u (SHA įrašomas į
`INVESTAI_V5_EXPERIMENT_LOG.json`) ir **po to nekeičiamas**: bet koks pakeitimas – nauja versija su data ir priežastimi; rezultatai
vertinami pagal tą versiją, kuri galiojo prieš juos paskaičiuojant. Jokių reitingų ar modelių nekuriama, kol planas nepatvirtintas.

## 1. Ką saugome iš ankstesnių etapų

1. Dydžiui neutralaus grąžos prognozavimo pranašumo **iki šiol nėra** (V3: modelis 0,614 prieš „mažiausios“ 0,623; V4: C3, C4, C6
   neįvykdyti; V5: r2x36 0,533 prieš vertinimą 0,564, r5x60 0,594 prieš volatilumą 0,629).
2. Augimo ir finansinės sveikatos prognozavimas (AUC 0,70–0,90) ≠ grąžos prognozavimas. Aukštas AUC verslo tiksle nieko neįrodo apie grąžą.
3. Išlikimo šališkumas turi būti sprendžiamas arba aiškiai žymimas (grąžų etiketės tik ~44–75 % tinkamų įmonių).
4. Jokia ateities informacija istoriniuose požymiuose (PIT testai privalomi kiekviename paleidime).
5. Kalibracija vertinama atskirai nuo rikiavimo.
6. Matuojami ir klaidingai teigiami (FP), ir klaidingai neigiami (FN).
7. „Jokio veiksmo“ – visada galiojantis rezultatas.

## 2. Hipotezės (po vieną pagrindinę kiekvienai strategijai)

| Strategija | Pagrindinė hipotezė H | Pagrindinis matas | Horizontas |
|---|---|---|---|
| hg_short | Kandidatų vidutinė perteklinė bendra grąža prieš tos pačios dydžio grupės etaloną > 0 | perteklinė grąža (galutinė kaina, ne pikas) | 36 mėn. |
| hg_long | Tas pats | perteklinė grąža | 60 mėn. |
| qv_short | Perteklinė grąža prieš SPY ir kokybės taisyklę > 0 **ir** maksimalus nuosmukis ne didesnis už etaloną | perteklinė grąža, MDD | 12 ir 36 mėn. |
| qv_long | Perteklinė grąža prieš SPY ir kokybės taisyklę > 0 | perteklinė grąža | 60 mėn. |

Antriniai (aprašomieji, be sprendimo galios): 2× / 5× dažnis, sunkaus nuostolio (≤ 0,2×) dažnis, kandidatų skaičius, susilaikymų dalis,
apyvarta, rezultatai pagal dydžio grupę ir sektorių.

Verslo sluoksnio patikra (atskirai): ar kandidatai pagal `biz25` / `quality_next` iš tikrųjų pasiekė augimą / pelningumą (tikslumas,
atšaukimas) – tai rodo, ar atranka atrenka gerus verslus, bet **ne** ar jie buvo geros investicijos.

## 3. Variantų biudžetas (tyrėjo laisvės laipsnių riba)

Kiekvienai strategijai – **ne daugiau kaip 3 iš anksto aprašyti variantai**, visi vertinami ir visi skelbiami:

| Variantas | Aprašas | Svoriai |
|---|---|---|
| V-A taisyklė | Tinkamumas + rizikos filtrai + lygių svorių požymių grupių procentilių vidurkis (dydžio / sektoriaus viduje) | Lygūs, fiksuoti iš anksto |
| V-B modelis | Tinkamumas + rizikos filtrai + įrodyto verslo modelio balas (`biz25` HG strategijoms, `quality_next` QV) | Modelis mokomas tik mokymo kohortomis |
| V-0 tik filtrai | Tinkamumas + rizikos filtrai, be rikiavimo (atsitiktinė tinkamų imtis) | – |

V-0 parodo, ar pridėtinę vertę kuria rikiavimas, ar vien rizikos filtrai. Naujas variantas po rezultatų – tik nauja plano versija ir tik
naujoms (dar nematytoms) kohortoms.

Slenksčiai (kapitalizacija, likvidumas, rizikos dešimtadaliai, kandidatų skaičius top-N) įrašomi į šį planą prieš paleidimą; jų
negalima rinktis pagal testo rezultatus.

## 4. Duomenų padalijimas

| Rinkinys | Kohortos | Paskirtis | Statusas |
|---|---|---|---|
| Kūrimo | 2012–2021 (metų pabaigos) | Tik tiriamasis vertinimas – šie metai jau matyti V2–V5 metu | Rezultatai nelaikomi patvirtinimu |
| Pusiau holdout | 2022-12-31 (V2 holdout) | Antrinis patvirtinamasis testas 36 mėn. strategijoms (langas baigėsi 2025-12) | **Jau panaudotas vieną kartą V2** (V2 modelis pranašumo neparodė, rezultatai matyti); V3–V5 kūrime nenaudotas. Todėl – tik antrinis įrodymas, ne pagrindinis |
| Retrospektyvūs PIT | 2023-12-31, 2024-12-31, 2025-12-31 | Patvirtinimas, kai langai baigsis (2027-01, 2028-01, 2029-01) | Snapshot'ai jau yra (V3) – 4 etape kuriami nauji, atskiri |
| Perspektyvūs (live) | Nuo 4.6 žingsnio, kas ketvirtį | Vienintelis visiškai švarus įrodymas | Write-once, SHA manifestas |

60 mėn. strategijoms (hg_long, qv_long) holdout'o nėra (2022 + 5 m. = 2027) – jų patvirtinimas galimas tik perspektyviai.

## 5. Etalonai

Kiekvienas variantas lyginamas su: (1) atsitiktine tos pačios dydžio grupės ir tinkamumo imtimi (1 000 kartojimų – pasiskirstymas);
(2) dydžio taisykle; (3) vertinimo taisykle (stipriausias V5 baseline grąžos tiksluose); (4) volatilumo taisykle; (5) momentum;
(6) kokybės taisykle; (7) IWM (HG) / SPY (QV); (8) lygiaverte visų tinkamų įmonių grupe. **Pirminis etalonas** – (1); **stipriausias** –
tas, kurio rezultatas kūrimo rinkinyje geriausias (nustatomas prieš holdout'ą).

## 6. Sprendimo taisyklė

Variantas laikomas turinčiu pranašumą tik jei įvykdyti **visi**:

1. Vidutinės perteklinės grąžos skirtumas prieš pirminį **ir** stipriausią etaloną: blokinio bootstrap (blokas – kohortos metai)
   95 % PI apatinė riba > 0.
2. Reikšminga po Holm korekcijos visoje šeimoje (4 strategijos × ≤ 3 variantai × etalonai).
3. Kūrimo rinkinyje geriau bent 2/3 testo metų; 2022 pusiau holdout'e – teigiamas skirtumas (antrinis kriterijus).
4. Sunkaus nuostolio dažnis ne didesnis už pirminio etalono + 2 p. p.
5. Išlieka po sandorių kaštų (2 % / 1 % / 0,3 % round-trip pagal dydį, kaip V4) ir su likvidumo filtru.
6. Išlieka visuose išlikimo scenarijuose (7 skyrius). Jei išvada keičiasi tarp scenarijų – „NEPATIKIMA“.
7. Pranašumas nėra vien dydžio efektas: dydžiui neutralus rezultatas (procentiliai dydžio grupės viduje) taip pat teigiamas.

Kitaip – **„pranašumas NEĮRODYTAS“**, ir šis rezultatas skelbiamas taip pat aiškiai. „Patvirtintu“ pranašumas vadinamas tik pasikartojus
bent 2 iš 3 retrospektyvių PIT kohortų **ir** pirmoje perspektyvioje kohortoje.

## 7. Išbrauktų įmonių traktavimas

| Išėjimo tipas (SEC) | Bazinis | Konservatyvus | Optimistinis |
|---|---|---|---|
| Įsigyta | Sandorio kaina, jei žinoma; kitaip paskutinė kaina | Paskutinė kaina − 10 % | Paskutinė kaina |
| Privatizuota | Kaip įsigyta | Kaip įsigyta − 10 % | Kaip įsigyta |
| Bankrotas | −100 % | −100 % | Paskutinė kaina − 90 % |
| Kitaip išbraukta (OTC, savanoriškai) | Paskutinė OTC kaina, jei yra; kitaip −50 % | −100 % | Paskutinė kaina |
| Nežinoma | Scenarijai; dalis skelbiama | −100 % | Paskutinė kaina |

- Jei nežinomų baigčių dalis > 10 % – išvada žymima „nepatikima dėl duomenų“.
- **Duomenų vartai:** jei išbrauktų įmonių kainų aprėptis < 90 % (arba bankrutavusių < 80 %), visi grąžos rezultatai žymimi
  „tik išlikusios – tiriamasis“ ir sprendimo galios neturi, net jei 6 skyriaus taisyklė įvykdyta.
- Kol D1 (išbrauktų kainos) neišspręstas, istorinis grąžos vertinimas yra **tik tiriamasis** – patvirtinimas galimas tik perspektyviai.

## 8. PIT apsaugos (automatiniai testai kiekviename paleidime)

Esamos (paliekamos): požymiai nesikeičia pašalinus vėliau pateiktus faktus; 8-K ir koncentracija – tik iki datos; visata – tik
listinguotos datai t; tikslai ne tarp požymių; holdout'as nenaudojamas kūrime; snapshot'ai write-once; deterministinis rašymas.

Naujos (4.3–4.4): 13F duomenys tik su pateikimo data ≤ t (ne ketvirčio pabaiga); ketvirtiniai požymiai – tik pateikti iki t; kainos ≤ t;
sektoriaus klasifikacija – tuo metu galiojusi; slenksčiai ir svoriai – iš plano, ne iš duomenų; kandidatų sąrašas t datai nesikeičia
pakartojus paleidimą (determinizmas).

## 9. FP / FN ir susilaikymo matavimas

- **FP:** kandidatai, kurių perteklinė grąža < 0 arba kurie patyrė sunkų nuostolį – dalis ir pavyzdžių auditas (kodėl praleido filtrus).
- **FN:** įmonės, atmestos ar susilaikytos, kurios vėliau pasiekė 2× / 5× – dalis pagal atmetimo priežastį (kuris filtras „kainavo“ daugiausia).
- **Susilaikymas:** kandidatų skaičius ir susilaikymų dalis kiekvieną datą; tikslumo prieš aprėpties kreivė (kiek mažiau kandidatų,
  tiek geriau?). Datos su 0 kandidatų įtraukiamos į vertinimą kaip „pinigai etalone“ – ne praleidžiamos.

## 10. Kalibracija

Balai NĖRA tikimybės. Tikimybės nerodomos, kol Brier skill score > 0 ir patikimumo kreivė priimtina **bent dviejose** ateities kohortose
(kaip V3 protokolas). Kalibracija vertinama atskirai nuo rikiavimo ir nekeičia 6 skyriaus sprendimo.

## 11. AI sluoksnio vertinimas

- Tik perspektyviai (modelių žinių užteršimas). AI niekada nedalyvauja istoriniame grąžos teste.
- Matuojama: kandidatų tyrimų rankinė patikra (atsitiktinė imtis, ne mažiau 20 % priimtų teiginių su skaičiais), validatoriaus FP / FN,
  kaina, atsisakymai.
- AI pasitikėjimas („high / medium / low“) nėra grąžos tikimybė ir neįtraukiamas į rikiavimą, kol jo ryšys su rezultatais neįrodytas
  perspektyviai.

## 12. Ataskaitų šablonas

Kiekvienam paleidimui: plano versija ir SHA; duomenų versija; visos strategijos × variantai × etalonai (ir nesėkmingi); išlikimo
scenarijai; FP / FN; susilaikymas; PIT testų rezultatai; aiškus verdiktas („įrodytas“ / „NEĮRODYTAS“ / „nepatikima dėl duomenų“).

## 13. Laiko planas

| Data | Įvykis |
|---|---|
| Po patvirtinimo | Planas užfiksuojamas (SHA) |
| 4.5 žingsnis | Tiriamasis kūrimo rinkinio vertinimas + 2022 pusiau holdout'as (36 mėn. strategijos, antrinis) |
| 4.6 žingsnis | Pirmas perspektyvus write-once snapshot'as kiekvienai strategijai (vidinis) |
| 2027-01 | 2023-12-31 kohortos 36 mėn. rezultatai |
| 2028-01 / 2029-01 | 2024 / 2025 kohortos |
| Pirmas live + 36 mėn. | Pirmasis visiškai švarus HG / QV 1–3 m. įrodymas |

## 14. Neišspręsta (reikia savininko sprendimų prieš užfiksuojant planą)

1. Slenksčiai: kapitalizacijos ribos, likvidumas, top-N, rizikos dešimtadaliai.
2. Ar 2022 pusiau holdout'ą (jau vieną kartą panaudotą V2) naudoti dabar, ar laukti išbrauktų įmonių kainų (jei D1 = pirkti, verta taupyti).
3. „Dėmesio“ proxy (13F turėtojų skaičius) – ar jis yra hg strategijų tinkamumo dalis, ar tik aprašomasis rodiklis.
4. Bankų / draudikų traktavimas.
5. Perbalansavimo dažnis (ketvirtis / metai) – lemia testų skaičių ir Holm šeimos dydį.
