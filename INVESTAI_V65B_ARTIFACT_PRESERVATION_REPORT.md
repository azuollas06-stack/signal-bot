# INVESTAI – V6.5b originalių prognozių išsaugojimas

- **Data:** 2026-12-10, 21:45 UTC.
- **Šaka:** `investai-v65b-pit-impact`.
- **Statusas: STOP prieš įkėlimą.** Nė vienas iš 12 artefaktų **neįkeltas**. Originalai nepakeisti.
- **Priežastis:** privačios saugyklos nėra.
  - Repo `azuollas06-stack/signal-bot` yra **vieša** (`visibility: public`).
  - GitHub Actions artefaktus viešoje repo gali atsisiųsti bet kuris prisijungęs GitHub naudotojas.
  - Nauja kopija čia nebūtų privati, o tai pažeistų sąlygą „Prieiga: privati, tik autorizuotiems naudotojams“.
  - Kitos privačios saugyklos (privačios repo, debesijos talpyklos) šiame darbe nėra. Ją sukurti – naujas išteklius jūsų paskyroje, reikia atskiro leidimo.

## 1. Originalų patikra (1 žingsnis – įvykdyta, tik skaitymas)

**Kilmė patvirtinta:**
- visi 12 iš paleidimo **48500743738** (`v6_stage5b.yml`, `workflow_dispatch`, 1 bandymas, 2026-12-10 08:01–08:27 UTC);
- paleidimo commit'as `184a507` – V6.5b registracija ir eksperimentų kodas;
- rezultatų commit'as `de69690` („v6: 6.5b rezultatai 48500743738“);
- artefaktai sukurti paleidimo metu; vėlesnių kopijų nėra.

**Kiekis:** 2 tikslai × 6 algoritmai = **12 / 12**. Nė vienas nebaigęs galioti. Iš viso 51 314 372 B.

SHA-256 – GitHub įkėlimo metu apskaičiuota artefakto (zip) maiša (`digest`). Lokaliai atsisiųsti ir perskaičiuoti negalima (CLAUDE.md: artefaktai lokaliai nesiunčiami).

| Artefaktas | ID | Originalus SHA-256 | Naujas SHA-256 | Dydis (B) | Sukurta (UTC) | Galioja iki (UTC) | Prieiga | Statusas |
|---|---|---|---|---|---|---|---|---|
| `v65b-pred-hg_biz_g12_v1-cat` | 16379414232 | `a46a6dd561ab71de1f4d5ddf060c7c12dd5c1616a294b3265770bd4c1ef137fe` | — | 4 369 186 | 2026-12-10 08:08:36 | 2026-12-13 08:08:35 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-hg_biz_g12_v1-hgb` | 16379764515 | `7cebccde6b04f6faefb0bdaaba3a6e9bdb1165fbab1cb6d8bb85ccf2b0304f54` | — | 4 585 775 | 2026-12-10 08:07:00 | 2026-12-13 08:06:59 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-hg_biz_g12_v1-lgbm` | 16379803117 | `b262f7d33430953c6c72b467f985580584b49e7fc33630b4b9ab78a15131dbb1` | — | 4 587 143 | 2026-12-10 08:06:56 | 2026-12-13 08:06:54 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-hg_biz_g12_v1-logit` | 16380592570 | `63c9be3d6fda20b1e924b3201143318880f62fa0e04f139cab2837da0fd4532b` | — | 4 121 608 | 2026-12-10 08:04:40 | 2026-12-13 08:04:38 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-hg_biz_g12_v1-rf` | 16381880580 | `a16c9878cc422420771f7eee88f1f8334e3f7f7e4974c7be00c6e236c5a86b0d` | — | 4 372 505 | 2026-12-10 08:19:24 | 2026-12-13 08:19:22 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-hg_biz_g12_v1-xgb` | 16380034962 | `48a2551650c230b13ca12990235ec6a5f3d759fd724b56383ee471b6982e547d` | — | 2 897 427 | 2026-12-10 08:06:40 | 2026-12-13 08:06:39 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-cat` | 16381485034 | `342432854ea1f881d839f3fc10fdfbdabc0dcd3e36b70053c6a94a82b04f71e2` | — | 4 619 694 | 2026-12-10 08:10:09 | 2026-12-13 08:10:08 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-hgb` | 16380910117 | `644ee07ede59350735f5718cf65c7c44270547a532624a4f433cab436f36225b` | — | 4 845 431 | 2026-12-10 08:07:22 | 2026-12-13 08:07:21 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-lgbm` | 16379988275 | `ec2e787fb990210379e116e25835785a7cfec3abe82d89ec6e47eb1eb956b5f3` | — | 4 839 901 | 2026-12-10 08:06:22 | 2026-12-13 08:06:21 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-logit` | 16380723596 | `ab8dbe385551e0eb9ec89b25283df619cd0509d56d1cd88790b18adac25e6700` | — | 4 395 663 | 2026-12-10 08:04:07 | 2026-12-13 08:04:07 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-rf` | 16381540314 | `b947b26e789dfcc2ed82a2a7fd1bde82baf195a2e4c2ce67a5717ba83f25e705` | — | 4 625 838 | 2026-12-10 08:15:02 | 2026-12-13 08:15:00 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |
| `v65b-pred-qv_q12_v1-xgb` | 16380693206 | `ecd769b4cd8a2ccc2bf4b8518905791f00e1022ee1b6ec0c4d3ab8e885264c70` | — | 3 054 201 | 2026-12-10 08:06:44 | 2026-12-13 08:06:43 | Vieša repo (prisijungę GitHub naudotojai) | NEĮKELTA |

## 2–3. Įkėlimas ir patikra po įkėlimo

**Nevykdyta** – žr. statusą. Atsisiuntimo ir SHA patikros rezultatų nėra.

## 4. Pastebėjimas – esama ekspozicija

Kadangi repo vieša, **originalūs 12 artefaktų iki 2026-12-13 jau gali būti atsisiųsti** bet kurio prisijungusio GitHub naudotojo.
- Juose – įmonių lygio V6.5b kūrimo prognozės (be paslapčių).
- Tas pats galioja kitiems šios repo artefaktams (pvz., `v62-panel` iki 2027-01-05; C4 šaltinio failai – 1 d.).
- Nieko nekeista. Pateikiama jūsų žiniai.

## 5. Galimybės (reikia jūsų sprendimo; nė viena nevykdyta)

| # | Galimybė | Privatumas | Kaina | Kas daro |
|---|---|---|---|---|
| 1 | **Jūs atsisiunčiate 12 zip** (Actions → paleidimas 48500743738 → Artifacts) ir laikote privačiame diske ar debesyje. Aš paruošiu SHA patikros komandą | Privatu | Nemokama | Jūs, iki 2026-12-13 ~10:00 Vilniaus laiku |
| 2 | **Nauja privati GitHub repo** jūsų paskyroje. Joje workflow atsisiunčia 12 artefaktų iš viešos repo (reikia tokeno su prieiga) ir įkelia iš naujo su 90 d. galiojimu, tada patikrina SHA | Privatu (tik repo nariai) | Nemokama: ~51 MB telpa į nemokamą Actions saugyklos kvotą (500 MB privačioms repo) | Repo sukūrimas ir tokenas – jūs; workflow – aš |
| 3 | Nauja kopija šioje viešoje repo (90 d.) | **Ne privatu** | Nemokama | Nerekomenduojama – pažeidžia jūsų sąlygą |

## 6. Klaidos ir nukrypimai

- GitHub artefaktų galiojimo nustatymų endpoint'as per proxy grąžino 403. Nekartota, neapeita. Galiojimo ribos nepatikrintos tiesiogiai.
- Daugiau nukrypimų nėra. Nieko neįkelta, nepakeista, neištrinta.

## 7. Apsauga

Mokymo, prognozių, PIT audito, duomenų rinkinio, H1, E3 / E4 – nėra. `main`, užšaldyti artefaktai ir registracija nekeisti.
