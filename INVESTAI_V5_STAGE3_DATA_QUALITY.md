# InvestAI V5 – 3 etapas: duomenų kokybė

## Šaltiniai (v1 – tik pirminiai ir rinkos duomenys)

| Šaltinis | Kas imama | Pakopa | Data (PIT) | Ribos |
|---|---|---|---|---|
| SEC submissions JSON (1 įmonė) | pateikimų sąrašas, 8-K punktai | 1 | kiekvieno pateikimo data | punktas rodo tik įvykio tipą; JSON atnaujinamas nuolat, todėl kopijos maiša keičiasi |
| SEC companyfacts XBRL (1 įmonė) | metiniai faktai su accession | 1 | `filed` | ne visos įmonės naudoja tas pačias žymas; dimensinių duomenų (segmentų) nėra |
| Naujausias 10-K iki datos (HTML) | 1, 1A, 7, 8 punktų ištraukos | 1 | pateikimo data | punktų atskyrimas ir ištraukų atranka – euristinė |
| Yahoo Finance | mėnesio uždarymo kaina | 6 (rinka) | mėnesio pabaiga | ne pirminis šaltinis; faktinė kaina atkuriama iš skaidymų |
| 2 etapo požymiai | tie patys skaičiavimai tyrimo datai | išvestinis | PIT (V3 taisyklės) | modelių balų nėra – 2 etapo modeliai neišsaugoti |

Nenaudojama:
- paieška internete;
- naujienos;
- pokalbių su investuotojais (earnings call) stenogramos;
- nepriklausomi pramonės šaltiniai;
- DEF 14A (vadovų atlygis);
- Form 4 (vidinių asmenų sandoriai).

Todėl B (TAM), C (konkurentų rodikliai), D (vadovų patirtis) ir I (būsimų įvykių datos) skyriai iš esmės lieka **iš dalies** arba **nepakanka įrodymų**. Tai sąmoninga: pagal taisykles geriau „nepakanka įrodymų“ nei neparemtas teiginys.

## Pavyzdys: AXON (CIK 1069183)

| Versija | Tyrimo data | Variklis | Faktai / vadovybės / interpretacijos / AI | Šaltiniai | Įrodymai | Trūkstami | Pasitikėjimas |
|---|---|---|---|---|---|---|---|
| v1 | 2026-12-05 | 1.0 | 69 / 17 / 13 / 0 | 23 | 69 | 1 | medium |
| v2 | 2026-12-05 | 1.1 | 68 / 20 / 12 / 0 | 21 | 71 | 2 | medium |
| v3 | 2026-12-05 | 1.2 | 68 / 18 / 12 / 0 | 21 | 68 | 2 | medium |
| v4 | 2026-12-05 | 1.3 | 68 / 16 / 12 / 0 | 21 | 67 | 2 | medium |
| v5 (AI) | 2026-12-05 | 1.3 | 69 / 24 / 19 / 0 | 21 | 67 | 2 | high (sena taisyklė) |
| **v6 (AI)** | **2026-12-05** | **1.4** | **70 / 25 / 27 / 0** | **21** | **67** | **2** | **medium** |
| v1 | 2023-06-30 | 1.0 | 53 / 17 / 8 / 0 | 16 | 59 | 5 | medium |
| v2 | 2023-06-30 | 1.1 | 52 / 20 / 6 / 0 | 14 | 61 | 6 | medium |
| **v3** | **2023-06-30** | **1.2** | **52 / 18 / 6 / 0** | **14** | **59** | **6** | **medium** |

Paskutinė versija (v4, 2026-12-05):

- **Šaltiniai:** 15 SEC pateikimų (10-K ir 8-K), 5 SEC XBRL pateikimai, 1 rinkos kaina.
- **Skyriai:**
  - pagrįsta: D, E, F, H, L;
  - iš dalies: A, B, C, I, K;
  - nepakanka įrodymų: G;
  - negeneruota: J (be AI).
- **Trūkstami duomenys** (nelaikomi nuliu):
  - akcijų supirkimas – paskutinis XBRL faktas 2018 m., per senas;
  - dividendai – žymos nėra.
- **Klientų koncentracija:** 10-K 8 punkte rastas neiginys „No customer represented more than 10 %“. Užrašytas kaip faktas be raudonos vėliavos.

Istorinė ataskaita (2023-06-30):
- naujausias šaltinis – 2023-06-30 (birželio kaina); atmestų vėlesnių šaltinių nėra, nes jie atfiltruojami jau gaunant;
- naudotas 10-K už 2022 m. (pateiktas 2023-02-28).

**Patikrinimas:** visos 7 užšaldytos versijos prėjo `validate_report`, o `registry.verify` neaptiko jokių pakeitimų.

**Kas nepatikrinta nepriklausomai:** XBRL reikšmių nesulyginau su kitu šaltiniu, nes sandbox SEC nepasiekia. Reikšmės yra tos, kurias bendrovė pateikė SEC (2025 m.: pajamos 2,78 mlrd. $, veiklos rezultatas −62,1 mln. $, grynasis pelnas 124,7 mln. $). Yahoo kaina (2026-11: 366,46 $) – trečiosios šalies duomenys.

## Žinomos kokybės problemos

1. **Ištraukų atranka euristinė.** Naudojamos taisyklės (regex), ne turinio supratimas. Kai kurios ištraukos tik iš dalies atitinka skyrių (pvz., C skyriuje – ALPR produktų pastraipa).
2. **Skolos apimtis.** Ilgalaikė + trumpalaikė skola tik pagal XBRL žymas; konvertuojamų obligacijų ir nuomos sąlygos neanalizuojamos. AXON grynoji skola / EBITDA = 28,9, nes EBITDA tik ~21 mln. $ (veiklos nuostolis + D&A). Ataskaitoje pažymėta, kad santykis menkai informatyvus.
3. **Metiniai, ne TTM duomenys.** E ir H skyriuose naudojami paskutinių finansinių metų (10-K) duomenys, todėl rodikliai iki 11 mėn. senesni už tyrimo datą. 2 etapo požymiuose (TTM) augimas kitoks: 33,6 % TTM, 33,5 % FY.
4. **Segmentų ir geografijos nėra.** companyfacts neturi dimensinių faktų; FS&Notes dabartiniam laikotarpiui nesiųsta (visas rinkinys – keli GB; taisyklė „nesiųsti viso rinkinio be reikalo“).
5. **Kopijos versija.** Submissions JSON keičiasi kasdien, todėl tos pačios dienos pakartotiniai paleidimai turi skirtingą kopijos maišą.
6. **AI dalis su tikru modeliu (v6):**
   - 26 teiginiai priimti, 7 atmesti;
   - atmesti teiginiai – teisingi, bet su apskaičiuotais, suapvalintais skaičiais arba datomis (per griežta, bet saugu);
   - AI interpretacijos remiasi tik pateiktomis ištraukomis, todėl jų gylį riboja ištraukų atranka;
   - AI pats nurodė trūkstamą informaciją (2026 m. rezultatai, 8-K turinys, vadovų atlygis, palyginamos įmonės).
