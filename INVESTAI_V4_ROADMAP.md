# InvestAI V4 – kelių žemėlapis

Išvada, nuo kurios pradedama: **V4 neįrodė, kad InvestAI atrenka geresnes įmones nei kapitalizacijos taisyklė, lyginant panašaus dydžio įmones.** Pagal V4 specifikaciją („If this cannot be demonstrated, do not build a more complicated production model“) naujas produkcinis modelis ir V4 sąsaja nekuriami. V3 lieka produkcijoje.

## 1. Kas toliau tikrinama automatiškai (be jokių modelio pakeitimų)

| Data | Kas | Kaip |
|---|---|---|
| 2027-01-06 | **Patvirtinamasis testas**: 2023-12-31 kohortos V4 prognozės prieš 36 mėn. rezultatus (K1–K4) | `v4.yml` mėnesinis paleidimas (tik `main` šakoje) arba rankinis „Run workflow“. Rezultatas įrašomas vieną kartą į `INVESTAI_V4_CONFIRMATORY_RESULT.json`. |
| 2027-01 | V3 2023-12-31 snapshot'o vertinimas | `future_validation_protocol.md` |
| 2029-12 | Pirmasis tikras prospektyvus V4 rezultatas (2026-11-30 live snapshot'as) | tas pats |

Kadangi tiriamieji kriterijai C2–C6 neįvykdyti, net teigiamas 2023 rezultatas pagal registraciją **nebus** „patvirtintas pranašumas“ – jis bus tik nepriklausomas patikrinimas, ar išlieka vienintelis teigiamas radinys (AUC dydžio grupių viduje).

## 2. Ką verta tirti (pagal tai, ką V4 iš tikrųjų rado)

1. **Kodėl gera reitingavimo kokybė grupių viduje nevirsta geresniais top pasirinkimais.** Didžioji dalis SN_AUC – didžiausiose įmonėse (K4 AUC 0,76), kur 3× beveik nebūna; mažiausiose (K0–K1), kur multibagger'ių daugiausia, AUC ≈ 0,53. Tyrimas: tikslas ir modelis tik mažiausioms dviem grupėms – bet tai naujas tyrimas su nauja registracija, ne V4 pakeitimas.
2. **Volatilumas ir „loterijos“ savybės.** Stipriausias požymis grupių viduje – 12 mėn. volatilumas (SN_AUC 0,648); taip pat nuostolingumas ir dideli nuosmukiai. Tai didina ir 3×, ir ≤ 0,2× tikimybę. Reikia tikslo, kuris baudžia už sunkius nuostolius (rizikos koreguotas tikslas), o ne vien 3× slenkstį.
3. **Growth Detector kaip verslo, ne akcijų, įrankis.** Jis gerai atpažįsta būsimą pajamų augimą (SN_AUC 0,79, WG top 30 – 69 % vs 21 % atsitiktinai), bet tai nevirsta grąža: rinka augimą jau įkainoja. Galimas naudojimas – kaip filtras ar paaiškinimas, ne reitingas.
4. **Financial Survival veikia.** S2 AUC 0,70, saugiausių 30 žlugimų dažnis 1,3 % vs 3,5 % vidutiniškai. Tinkamas rizikos įspėjimui V3 sąsajoje (pvz., „didesnė žlugimo rizika nei 80 % panašaus dydžio įmonių“) – tai aprašas, ne prognozė apie grąžą.

## 3. Duomenys

| # | Darbas | Kodėl | Kaina |
|---|---|---|---|
| 3.1 | Išbrauktų įmonių kainos (EODHD „All World“, 1 mėn.) | Be jų įsigytos ir bankrutavusios įmonės nepatenka į multibagger vertinimą (V4 matavo: išbraukta 3,7 % eilučių su kainomis, bet žymiai daugiau visoje visatoje). | ~20 $ |
| 3.2 | Mėnesiniai požymių skerspjūviai | Tik metų pabaigos kohortos → 5 testo metai, platūs PI, neįmanomas mėnesinis perbalansavimas. 12 skerspjūvių per metus padidintų imtį (bet ir autokoreliaciją). | 0 € (skaičiavimas) |
| 3.3 | Institucinė nuosavybė (SEC 13F duomenų rinkiniai) | Nemokami nuo 2013 m., bet reikia CUSIP → CIK susiejimo; aprėptis mažoms įmonėms ribota. | 0 €, daug darbo |
| 3.4 | Short interest | FINRA duomenys nemokami tik trumpam laikotarpiui; ilga istorija – mokama. | mokama |
| 3.5 | Analitikų prognozių revizijos | Tik mokami tiekėjai (I/B/E/S, Zacks); mažos įmonės dažnai be analitikų. | mokama, nerekomenduojama |

Insider sandoriai (SEC Form 3/4/5) jau integruoti ir **nepridėjo** vertės (SN_AUC skirtumas −0,002).

## 4. Produktas

- V3 sąsaja lieka. V4 sąsaja nekuriama.
- Galimas mažas, aiškiai pažymėtas papildymas V3 kortelėje: išgyvenimo rizikos procentilis tarp panašaus dydžio įmonių (aprašas, ne prognozė). Tik jei to norėsi – dabar neįjungta.
- V4 Telegram neįjungiamas.

## 5. Rizikos, kurių pašalinti neįmanoma

- Tik 5 testo metai ir viena patvirtinamoji kohorta – net tikras signalas gali būti nepastebėtas, o atsitiktinis – atrodyti tikras.
- 2017–2021 jau buvo matyti; V4 hipotezė kilo iš V3 rezultato.
- Rinkos režimai (2020–2021 spekuliacinis burbulas, 2022 kritimas) stipriai veikia multibagger'ių dažnį.
- Išlikimo šališkumas lieka, kol nėra išbrauktų įmonių kainų.
