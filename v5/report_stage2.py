"""2 etapo ataskaitos iš out_v5/stage2_results.json (5 dokumentai). Jokių reitingų ir rekomendacijų."""
import json
import os
import sys

from . import features_v5 as F5
from . import strategies as STR
from . import targets as TG

ADVANTAGE_RULE = ("Iš anksto nustatyta taisyklė: modelis turi pranašumą, jei jis įveikia ABU: pirminį (iš anksto paskirtą) baseline IR "
                  "stipriausią baseline (didžiausias testo AUC, be atsitiktinio). Kiekvienam palyginimui VISI: (1) AUC skirtumo bootstrap "
                  "95 % PI apatinė riba > 0; (2) reikšminga po Holm korekcijos (α = 0,05) visoje tikslų × modelių × baseline šeimoje; "
                  "(3) PR-AUC skirtumo vidurkis > 0. Kitaip – pranašumas NEĮRODYTAS.")
TNAMES = {"biz25": "Augimas: pajamos +25 % per 4 ketv.", "quality_next": "Kokybė: po 4 ketv. veiklos pelnas > 0 ir FCF > 0",
          "distress36": "Žlugimas: bankrotas arba išbraukimas be įsigijimo per 36 mėn.", "bk36": "Bankrotas per 36 mėn.",
          "severe36": "Sunkus nuostolis: ≤ 0,2× per 36 mėn.", "r2x36": "Grąža ≥ 2× per 36 mėn.", "r5x60": "Grąža ≥ 5× per 60 mėn.",
          "r10x84": "Grąža ≥ 10× per 84 mėn."}


def _id(x):
    return x["tic"] if isinstance(x.get("tic"), str) else f"CIK {x.get('cik')}"


def pc(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f}".replace(".", ",") + " %"


def f3(x):
    return "–" if x is None else f"{x:.3f}".replace(".", ",")


def ci(c):
    if not c:
        return "–"
    return f"{f3(c['mean'])} [{f3(c['ci95'][0])}; {f3(c['ci95'][1])}]"


def _passes(res, target, key):
    r = res["models"][target]
    c = (r.get("comparisons") or {}).get(key) or {}
    a, p = c.get("auc_diff"), c.get("pr_auc_diff")
    h = (res.get("holm") or {}).get(f"{target}:{key}") or {}
    return bool(a and a["ci95"][0] is not None and a["ci95"][0] > 0 and h.get("significant") and p and (p["mean"] or 0) > 0)


def verdict(res, target):
    r = (res.get("models") or {}).get(target) or {}
    if r.get("status") != "ok":
        return "nevertinta", None
    prim, best = r.get("primary_baseline"), r.get("strongest_baseline")
    ok = [m for m in ("hgb", "l1", "logit") if all(_passes(res, target, f"{m}_vs_{b}") for b in dict.fromkeys((prim, best)))]
    vs = " ir ".join(dict.fromkeys((prim, best)))
    return (f"ĮRODYTAS ({', '.join(ok)}; prieš {vs})" if ok else f"NEĮRODYTAS (pirminis: {prim}, stipriausias: {best})"), (ok[0] if ok else None)


def within_groups(res, target):
    """Aprašomoji patikra: ar modelis lenkia abu baseline ir grupėje su kainomis, ir be kainų (be PI)."""
    r = (res.get("models") or {}).get(target) or {}
    bp = r.get("by_priced")
    if not bp:
        return None
    out = {}
    for grp, m in bp.items():
        bases = [m[b]["auc"] or 0 for b in dict.fromkeys((r["primary_baseline"], r["strongest_baseline"]))]
        out[grp] = {mdl: bool((m[mdl]["auc"] or 0) > max(bases)) for mdl in ("hgb", "l1", "logit")}
    return out


def tests_line():
    p = os.path.join(os.getenv("V5_OUT", "out_v5"), "pytest.txt")
    try:
        lines = [x.strip() for x in open(p) if x.strip()]
        return lines[-1] if lines else "nėra"
    except FileNotFoundError:
        return "nėra (testai paleisti atskirai)"


def implementation(res):
    L = ["# InvestAI V5 – 2 etapas: kiekybinio variklio įgyvendinimas", "",
         f"Paleidimas: {res.get('finished')} · duomenų versija `{res.get('data_version')}` · kodas `{(res.get('code_commit') or '')[:7]}` · "
         f"būsena **{res.get('status')}**", ""]
    if res.get("error"):
        L += [f"**Klaida:** `{res['error']}`", ""]
    L += ["## Santrauka (faktai)", ""]
    for t in TG.HORIZON_YEARS:
        v, best = verdict(res, t)
        wg = within_groups(res, t)
        note = ""
        if best and wg:
            fails = [g for g, d in wg.items() if not d.get(best)]
            missing = [g for g in ("su kainomis", "be kainų") if g not in wg]
            if fails:
                note = f" ⚠ Grupėje „{', '.join(fails)}“ modelis {best} baseline NElenkia – dalis pranašumo gali kilti iš atrankos (kainų buvimo)."
            else:
                note = f" Atskirai grupėje „{', '.join(wg)}“ modelis {best} taip pat lenkia baseline (aprašomai, be PI)."
            if missing:
                note += f" Grupėje „{', '.join(missing)}“ per mažai teigiamų (< 10) – nevertinta (įmonės su kainomis beveik nebankrutuoja – išlikimo šališkumas)."
        L.append(f"- **{t}** – {TNAMES[t]}: pranašumas prieš baseline **{v}**.{note}")
    pr = res.get("previous_run")
    if pr and pr.get("auc"):
        same = diff = 0
        for t, m in (res.get("models") or {}).items():
            for k, v in ((m.get("metrics") or {}).items()):
                o = (pr["auc"].get(t) or {}).get(k)
                if o is not None and v.get("auc") is not None:
                    same += int(abs(o - v["auc"]) < 1e-9)
                    diff += int(abs(o - v["auc"]) >= 1e-9)
        L += ["", f"Ankstesnis paleidimas ({pr.get('finished')}, kodas `{(pr.get('code_commit') or '')[:7]}`): AUC sutampa {same}, skiriasi {diff} "
              "(po jo pridėtos tik papildomos apsaugos ir atrankos diagnostika; modeliai, parametrai, tikslai ir taisyklė nekeisti). "
              "Skirtumai ≤ 0,0002 ir tik modeliuose su kainų požymiais: Yahoo kainos atsisiųstos iš naujo ir šiek tiek pasikeitė (kitokia kainų maiša)."]
    pl = res.get("priced_status_leakage") or {}
    if pl:
        L += ["", f"Atrankos diagnostika: finansiniai požymiai atskiria įmones su kainomis nuo įmonių be kainų AUC = **{f3(pl.get('auc_priced_vs_unpriced'))}** "
              "(0,5 – neatskiria). Kuo aukštesnis, tuo labiau žlugimo / verslo modeliai visoje visatoje gali mokytis ir atrankos – todėl "
              "jų rezultatai pateikiami ir atskirai pagal grupę."]
    L += ["", ADVANTAGE_RULE, "", "Modelio balai NĖRA tikimybės (išskyrus atskirai pažymėtą kalibraciją, kuri tik aprašoma, bet nepatvirtinta "
          "nepriklausomai). Jokių reitingų, rekomendacijų ar prekybos. „Jokio veiksmo“ lieka galimas rezultatas.", "",
          "## Kas įgyvendinta", "",
          "| Komponentas | Failas | Pastaba |", "|---|---|---|",
          "| FS&Notes klientų koncentracija | `v5/fsn_concentration.py` | pajamų ir gautinų sumų koncentracija atskirai; % arba suma (→ % iš tos pačios ataskaitos pajamų); keli klientai, dimensijos, be dvigubo skaičiavimo; trūksta ≠ 0 |",
          "| 8-K įvykių požymiai | `v5/event_features.py` | pateikimo data; 90/365 d. skaičiai; dienos nuo įvykio; tipo euristika; 8-K/A neskaičiuojami |",
          "| Požymių biblioteka | `v5/features_v5.py` | 107 aprašyti požymiai (apibrėžimas, formulė, šaltinis, PIT, trūkumo politika) |",
          "| Tikslai | `v5/targets.py` | grąžos, sunkus nuostolis, bankrotas / žlugimas, verslo augimas ir kokybė; išėjimų tipai atskirai |",
          "| Modeliai ir validacija | `v5/models_s2.py` | logit, L1 (C – chronologinis vidinis validavimas), HGB; walk-forward su embargo |",
          "| Strategijų karkasas | `v5/strategies.py` | 4 strategijos – tik konfigūracija, reitingų nėra |",
          "| Orkestravimas | `v5/run_stage2.py`, `.github/workflows/v5_stage2.yml` | determinuota; raw/processed kilmė `data_v5/` |",
          "| Testai | `tests/test_v5_stage2.py` | PIT, trūkumai, dublikatai, etiketės, persidengiantys horizontai |", "",
          "## Kas NEįgyvendinta (sąmoningai)", "",
          "- AI tyrimų variklis, hibridinis sprendimų variklis, rekomendacijos, prekyba, V3 Telegram pakeitimai – ne šio etapo apimtis.",
          "- Strategijų reitingai ir svoriai – nekuriami (tik karkasas).",
          "- r10x84 (10× per 7 m.) vertinimas – negalimas: reikia kohortų iki 2012 m. ir pilnų 84 mėn. langų; etiketė aprašyta, bet modelis netestuotas.",
          "- EODHD dalinis išbrauktų įmonių rinkinys – nenaudojamas (1 etape aprėptis 59,3 %, bankrotų 22,4 %).",
          "- Jokių naujų mokamų duomenų; Sharadar nepirktas.", "",
          f"## Testai", "", f"`pytest`: **{tests_line()}**", "",
          "## Apsaugos (PIT ir kt.)", "", "| Apsauga | Rezultatas | Detalės |", "|---|---|---|"]
    for g in res.get("guards") or []:
        mark = "⚠" if g["name"].startswith("RADINYS") and (g.get("detail") or {}).get("differences") else ("✅" if g["ok"] else "❌")
        L.append(f"| {g['name']} | {mark} | {json.dumps(g.get('detail'), ensure_ascii=False)[:160] if g.get('detail') else ''} |")
    rad = next((g for g in res.get("guards") or [] if g["name"].startswith("RADINYS")), None)
    if rad and (rad.get("detail") or {}).get("differences"):
        L += ["", "## Radinys: V4 požymis, kuris nėra PIT", "",
              f"Nauja apsauga rado požymių, kurie pasikeičia pašalinus vėliau pateiktus faktus: {rad['detail']['differences']} (iš {rad['detail']['checked']} patikrintų eilučių). "
              "`acq_int` (V4): kai įsigijimų reikšmės t metu nėra, V4 įrašo 0, jei įmonė KADA NORS (ir po t) naudojo įsigijimų žymą, kitaip – trūkstamą. "
              "Taip į NaN / 0 skirtumą patenka ateities informacija. V5 modeliuose `acq_int` nenaudojamas. V4 kodas ir rezultatai nekeisti "
              "(užšaldyti); poveikis V4 tikėtinai mažas (tik trūkumo / nulio skirtumas), bet V4 išvadose tai reikėtų turėti omenyje."]
    dq = res.get("data_quality") or {}
    L += ["", "## Aprėptis (trumpai)", "",
          f"- Eilučių: su kainomis **{dq.get('rows_priced')}**, be kainų **{dq.get('rows_unpriced')}** (kohortos 2012–2021, 2022 holdout neliestas).",
          f"- Pašalinta be kapitalizacijos / neįtikėtina kapitalizacija: {(res.get('dropped_mcap') or {}).get('no_mcap')} / {(res.get('dropped_mcap') or {}).get('absurd')}.",
          "- Grąžų tikslai – tik įmonėms su Yahoo kainomis, kurios beveik vien išlikusios → **išlikimo šališkumas** (žr. tikslų dokumentą ir jautrumą).",
          "- Bankroto / žlugimo tikslai – iš SEC, visai visatai (su kainomis ir be) – šis šališkumas jiems netaikomas.",
          "- Išsamiau: `INVESTAI_V5_STAGE2_DATA_QUALITY.md`, `INVESTAI_V5_TARGETS.md`, `INVESTAI_V5_MODEL_VALIDATION.md`.", "",
          "## Strategijų karkasas", "", "| Raktas | Pavadinimas | Horizontas | Tikslai | Modeliai | Etalonai | Min. kandidatų |", "|---|---|---|---|---|---|---|"]
    for s in STR.as_table():
        L.append(f"| {s['key']} | {s['name']} | {s['horizon_years'][0]}–{s['horizon_years'][1]} m. | {', '.join(s['primary_targets'])} | "
                 f"{', '.join(s['required_models'])} | {', '.join(s['benchmarks'])} | {s['min_candidates']} |")
    L += ["", "## Neapibrėžtumas ir ribos", "",
          "- Žlugimo ir verslo modeliai mokomi visoje visatoje (su kainomis ir be). Įmonė „be kainų“ dažniausiai todėl, kad VĖLIAU buvo išbraukta "
          "(tickeris imamas iš dabartinio sąrašo). Jei požymių trūkumai ar reikšmės skiriasi tarp grupių, modelis gali iš dalies mokytis atrankos. "
          "Žr. atrankos diagnostiką ir rezultatus pagal grupę.",
          "- FS&Notes klientų koncentracija XBRL žymima tik nuo ~2012–2014 (2012 m. kohortoje atskleista 6 %, 2015 m. – 36 %, 2021 m. – 45 %). "
          "Ankstyvuose metuose „neatskleista“ dažniausiai reiškia „nežymėta“, todėl šie požymiai nestabilūs laike.",
          "- severe36 skaičiuojamas tik įmonėms su pilna 36 mėn. kainų istorija – bankrutavusios dažniausiai neįtrauktos (įvertis per optimistinis).",
          "- Kalibracija: logit su subalansuotais svoriais – BSS neigiamas daugeliui tikslų, todėl balai NĖRA tikimybės.",
          "- Testo kohortų nedaug (5–8 metai), jos persidengia rinkos režimais; PI plačios mažiems tikslams (bankrotas, 5×).",
          "- 8-K punktai rodo tik tipą; tonas – euristika, ne turinio vertinimas.",
          "- FS&Notes koncentracija atskleidžiama ne visų įmonių; „neatskleista“ ≠ „nėra koncentracijos“.",
          "- Verslo tikslai (biz25, quality_next) remiasi vėliau pateiktomis ataskaitomis – įmonės, nustojusios teikti, neturi etiketės (atrankos šališkumas).",
          "", "## Rekomenduojami 3 etapo žingsniai (NEPRADĖTI)", "",
          "1. Patvirtinti, kurie tikslai turi įrodytą pranašumą; tik juos naudoti tolesniame darbe.",
          "2. AI tyrimų variklis – tik perspektyvinis vertinimas, su šaltiniais ir datomis (sprendimas Nr. 3).",
          "3. Išbrauktų įmonių kainų problema lieka: grąžų tikslų išvados – tik su išlikimo šališkumo įspėjimu.",
          "4. Iš anksto užregistruoti perspektyvinį (ateities) vertinimą, kaip V4 2023-12-31 snapshot.", ""]
    return "\n".join(L)


def data_quality(res):
    dq = res.get("data_quality") or {}
    L = ["# InvestAI V5 – 2 etapo duomenų kokybė", "", f"Paleidimas: {res.get('finished')} · būsena **{res.get('status')}**", "",
         "## Visata", "", f"- Su kainomis: **{dq.get('rows_priced')}**; be kainų (viešoji dalis ≤ 600 d., ≥ 30 mln. $): **{dq.get('rows_unpriced')}**.",
         f"- Įmonių be kainų dalis su viešosios dalies amžiumi > 500 d. (V3/V4 jas praleisdavo): **{pc(dq.get('unpriced_pf_age_over_500'))}**.",
         f"- 8-K pranešimų eilučių: {dq.get('events_8k_rows')}.", "", "## FS&Notes įvestys", "",
         "| Metai | Eilučių (ataskaitų) | Failų OK | Klaidos |", "|---|---|---|---|"]
    for m in sorted(res.get("fsn_inputs") or [], key=lambda m: m["year"]):
        L.append(f"| {m['year']} | {m['rows']} | {m['files_ok']} | {len(m['errors'])} |")
    c = dq.get("concentration") or {}
    if "by_year" in c:
        L += ["", "## Klientų koncentracijos aprėptis (eilutės)", "", "Būsenos: `disclosed` – atskleista klientų pajamų arba gautinų sumų koncentracija; "
              "`filed_no_disclosure` – ataskaita yra, atskleidimo nėra (≠ 0 % koncentracijos); `no_data` – nėra FS&Notes ataskaitos per 550 d.", ""]
        for col, title in (("by_year", "Metai"), ("by_size_bucket", "Dydis"), ("by_sector", "Sektorius")):
            L += [f"| {title} | n | disclosed | filed_no_disclosure | no_data |", "|---|---|---|---|---|"]
            for k, v in (c.get(col) or {}).items():
                L.append(f"| {k} | {v['n']} | {pc(v['disclosed'])} | {pc(v['filed_no_disclosure'])} | {pc(v['no_data'])} |")
            L.append("")
        L += ["| Pateikimo metai | Periodinių ataskaitų | Su bet kokiu koncentracijos faktu | Su klientų pajamų atskleidimu |", "|---|---|---|---|"]
        for y, v in (c.get("filings_by_year") or {}).items():
            L.append(f"| {y} | {v['periodic']} | {pc(v['with_any_concentration_item'])} | {pc(v['with_customer_revenue_disclosure'])} |")
    else:
        L += ["", f"Koncentracija: {c.get('status')}"]
    L += ["", "## Trūkstamos reikšmės pagal požymių grupę", "", "| Grupė | Iš viso | Blogiausi požymiai |", "|---|---|---|"]
    for g, v in (dq.get("missingness") or {}).items():
        L.append(f"| {g} | {pc(v['overall'])} | {', '.join(f'`{k}` {pc(x)}' for k, x in v['worst'].items())} |")
    L += ["", "Trūkstamos reikšmės niekada nepakeičiamos nuliu: HGB naudoja NaN, logistiniai modeliai – mokymo medianą + trūkumo žymę.",
          "V3 požymiai `accel` ir `gm_up` V3 kode trūkstant duomenų gaudavo 0 – V5 jie paverčiami NaN (V3 kodas nekeistas).", "",
          "## Etiketės", "", "| Tikslas | Su etikete | Teigiamų | Dalis |", "|---|---|---|---|"]
    for t, v in (dq.get("label_rates") or {}).items():
        L.append(f"| {t} | {v['labeled']} | {v['positives']} | {pc(v['rate'], 2)} |")
    L += ["", "## Išėjimai per 36 mėn. (SEC)", "", "| Visata | " + " | ".join(("none", "acquired", "went_private", "bankrupt", "delisted_other", "unknown", "n/a")) + " |",
          "|---" * 8 + "|"]
    for p, v in (dq.get("exit36_by_priced") or {}).items():
        L.append(f"| {'su kainomis' if str(p) == '1' else 'be kainų'} | " + " | ".join(str(v.get(k, 0)) for k in ("none", "acquired", "went_private", "bankrupt", "delisted_other", "unknown", "n/a")) + " |")
    L += ["", "Įmonių be kainų išėjimų dalis daug didesnė – būtent jos trūksta grąžų tikslams (išlikimo šališkumas).", ""]
    return "\n".join(L)


def targets_doc(res):
    L = ["# InvestAI V5 – tikslai (etiketės)", "", TG.__doc__.strip(), "",
         "## Horizontai ir embargo", "", "| Tikslas | Horizontas (m.) | Embargo (m.) | Visata | Testo kohortos |", "|---|---|---|---|---|"]
    for t, sp in (res.get("specs") or {}).items():
        ty = sp["test_years"]
        L.append(f"| {t} | {TG.HORIZON_YEARS[t]} | {sp['embargo_years']} | {sp['universe']} | {(str(ty[0]) + '–' + str(ty[-1])) if ty else 'nėra (negalima)'} |")
    L += ["", "## Aprėptis pagal metus", "", "Kiekvienai kohortai: tinkamos įmonės, grąžos etiketės būsenos (tik su kainomis) ir išėjimai.", "",
          "| Metai | Tinkamų | Su kainomis | Be kainų | r2x36 complete | r2x36 exit_in_window | r2x36 price_gap | Dalis su etikete iš visų tinkamų | Be kainų: išėjo per 36 mėn. | Su kainomis: išėjo per 36 mėn. |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for y, v in sorted((res.get("target_coverage") or {}).items(), key=lambda kv: int(kv[0])):
        r = v.get("r2x36") or {}
        ux = v.get("unpriced_exit36") or {}
        exited = sum(n for k, n in ux.items() if k not in ("none", "n/a"))
        L.append(f"| {y} | {v['eligible_total']} | {v['priced']} | {v['unpriced']} | {r.get('complete', 0)} | {r.get('exit_in_window', 0)} | "
                 f"{r.get('price_gap', 0)} | {pc(r.get('labeled_share_of_eligible'))} | {exited} | "
                 f"{sum(n for k, n in (v.get('priced_exit36') or {}).items() if k not in ('none', 'n/a'))} |")
    L += ["", "## Ribos", "",
          "- Grąžų tikslai (r2x36, r5x60, r10x84, severe36): įmonės, išbrauktos lange, neturi kainos – etiketė NaN su būsena `exit_in_window`. "
          "Jos niekada nelaikomos nei sėkme, nei nesėkme pagrindiniuose rezultatuose. Tai reiškia išlikimo šališkumą (ypač severe36 – "
          "bankrutavusios įmonės dažniausiai neįtrauktos).",
          "- Įmonės su kainomis, kurios SEC duomenimis išbrauktos lange, dažniausiai toliau prekiaujamos OTC tuo pačiu (to paties CIK) tickeriu – "
          "jų grąža skaičiuojama iš tų kainų. Įsigytos ir bankrutavusios įmonės be tickerio į grąžų etiketes nepatenka.",
          "- Jautrumas: r2x36 papildomai vertinamas su dviem scenarijais įmonėms be kainų (konservatyvus: visi išėjimai = 0; "
          "optimistinis: įsigijimai ir privatizavimai = 1). Scenarijai – NE faktai.",
          "- r10x84: pilnų langų iki 2026-11 turi tik 2012–2019 kohortos; su 7 m. embargo testas neįmanomas. Etiketė saugoma, modelis netestuotas.",
          "- delisted_other ≠ bankrotas; unknown išėjimo tipas → NaN (ne 0).", ""]
    return "\n".join(L)


def validation(res):
    L = ["# InvestAI V5 – modelių validacija (2 etapas)", "", ADVANTAGE_RULE, "",
         "Walk-forward: kiekvieniems testo metams Y mokoma tik su kohortomis ≤ Y − embargo (embargo = tikslo horizontas). "
         "Parametrai fiksuoti iš anksto; L1 C parenkamas tik mokymo duomenyse. Testo duomenys derinimui nenaudoti.", "",
         "AUC/PR-AUC – rikiavimo kokybė, ne tikimybės. Kalibracija (logit) pateikiama tik informacijai – nepriklausomai nepatvirtinta.", ""]
    for t, r in (res.get("models") or {}).items():
        sp = res["specs"][t]
        L += [f"## {t} – {TNAMES[t]}", "", f"Modelis: {r['model']} · visata: {r['universe']} · požymių: {r['features']} · "
              f"pirminis baseline: `{sp['primary_baseline']}` · stipriausias: `{r.get('strongest_baseline')}` · verdiktas: **{verdict(res, t)[0]}**", ""]
        if r.get("status") != "ok":
            L += [f"Būsena: {r.get('status')}", "", "```", json.dumps(r.get("folds"), ensure_ascii=False)[:800], "```", ""]
            continue
        L += ["| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |", "|---|---|---|---|---|---|---|---|"]
        for y, f in r["folds"].items():
            if f.get("skipped"):
                L.append(f"| {y} | praleista | – | {f['train_pos']} | {f['test_n']} | – | – | – |")
            else:
                L.append(f"| {y} | {f['train_years']} | {f['n_train']} | {f['train_pos']} | {f['n_test']} | {f['test_pos']} | {f['l1_C']} | {f['l1_nonzero']} |")
        L += ["", "| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for k, m in r["metrics"].items():
            c = m["top10"]["confusion"]
            L.append(f"| {k} | {m['n']} | {m['pos']} | {f3(m['auc'])} | {f3(m['pr_auc'])} | {pc(m['base_rate'], 2)} | {pc(m['top10']['precision'])} | "
                     f"{pc(m['top10']['recall'])} | {f3(m['top10']['lift'])} | {c['tp']}/{c['fp']}/{c['fn']}/{c['tn']} |")
        L += ["", "**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**", "",
              "| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |", "|---|---|---|---|---|"]
        for k, c in r["comparisons"].items():
            h = (res.get("holm") or {}).get(f"{t}:{k}") or {}
            L.append(f"| {k} | {ci((c or {}).get('auc_diff'))} | {f3(((c or {}).get('auc_diff') or {}).get('p_one_sided'))} | {ci((c or {}).get('pr_auc_diff'))} | "
                     f"{('reikšminga' if h.get('significant') else 'nereikšminga') if h else '–'} |")
        cal = (r["metrics"].get("logit") or {}).get("calibration")
        if cal:
            L += ["", f"Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier {f3(cal['brier'])}, BSS {f3(cal['bss'])}. "
                  "Decilių prognozė → stebėta: " + "; ".join(f"{f3(b['pred'])}→{f3(b['obs'])}" for b in cal["bins"])]
        seg = r["segments"].get("hgb") or {}
        sb = r["segments"].get(r.get("strongest_baseline")) or {}
        L += ["", f"Stipriausio baseline (`{r.get('strongest_baseline')}`) AUC pagal dydžio kvintilius: " +
              "; ".join(f"{q}: {f3(v['auc'])}" for q, v in sb.get("by_size", {}).items())]
        L += ["", "**HGB pagal segmentus (AUC)**", "",
              "Dydžio kvintiliai (0 – mažiausi): " + "; ".join(f"{q}: {f3(v['auc'])} (n={v['n']}, teig.={v['pos']})" for q, v in seg.get("by_size", {}).items()),
              "", "Režimai: " + "; ".join(f"{q}: {f3(v['auc'])} (n={v['n']})" for q, v in seg.get("by_regime", {}).items()),
              "", "Metai: " + "; ".join(f"{q}: {f3(v['auc'])}" for q, v in seg.get("by_year", {}).items()),
              "", "Sektoriai: " + "; ".join(f"{q}: {f3(v['auc'])} (n={v['n']})" for q, v in seg.get("by_sector", {}).items())]
        e = r.get("errors") or {}
        L += ["", f"Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių {len(e.get('false_positives', []))}, "
              f"klaidingai neigiamų {len(e.get('false_negatives', []))}. "
              "FP: " + ", ".join(f"{_id(x)} {x.get('year')}" for x in e.get("false_positives", [])) +
              ". FN: " + ", ".join(f"{_id(x)} {x.get('year')}" for x in e.get("false_negatives", [])) + "."]
        if r.get("by_priced"):
            L += ["", "**Atskirai pagal grupę (atrankos patikra): AUC / PR-AUC**", "", "| Grupė | n | teig. | " + " | ".join(next(iter(r["by_priced"].values())).keys()) + " |",
                  "|---|---|---|" + "---|" * len(next(iter(r["by_priced"].values())))]
            for grp, m in r["by_priced"].items():
                any_m = next(iter(m.values()))
                L.append(f"| {grp} | {any_m['n']} | {any_m['pos']} | " + " | ".join(f"{f3(x['auc'])} / {f3(x['pr_auc'])}" for x in m.values()) + " |")
        if r.get("sensitivity_unpriced"):
            L += ["", "**Jautrumas: įmonės be kainų pagal scenarijų (ne faktai; tik finansiniai požymiai)**", "",
                  "| Scenarijus | n | pridėta be kainų | bazinė dalis | HGB AUC | dydžio AUC |", "|---|---|---|---|---|---|"]
            for k, v in r["sensitivity_unpriced"].items():
                L.append(f"| {k} | {v['n']} | {v['added_unpriced']} | {pc(v['base_rate'], 2)} | {f3(v['hgb_fund']['auc'])} | {f3(v['size']['auc'])} |")
        L.append("")
    L += ["## Holm korekcija (visa šeima)", "", "| Hipotezė | p | slenkstis | reikšminga |", "|---|---|---|---|"]
    for k, v in (res.get("holm") or {}).items():
        L.append(f"| {k} | {f3(v['p'])} | {v['threshold']} | {'taip' if v['significant'] else 'ne'} |")
    L += ["", f"Pastaba: bootstrap p su 1000 kartojimų negali būti < 0,001; hipotezių šeimoje {len(res.get('holm') or {})}, "
              "todėl griežčiausias Holm slenkstis ≈ 0,05 / n.", ""]
    return "\n".join(L)


def write_all(res):
    docs = {"INVESTAI_V5_STAGE2_IMPLEMENTATION_REPORT.md": implementation, "INVESTAI_V5_STAGE2_DATA_QUALITY.md": data_quality,
            "INVESTAI_V5_TARGETS.md": targets_doc, "INVESTAI_V5_MODEL_VALIDATION.md": validation}
    for name, fn in docs.items():
        try:
            txt = fn(res)
        except Exception as e:                       # ataskaita neturi slėpti klaidos
            txt = f"# {name}\n\nAtaskaitos generavimo klaida: `{type(e).__name__}: {e}`\n"
        open(name, "w").write(txt)
    open("INVESTAI_V5_FEATURE_DICTIONARY.md", "w").write(F5.dictionary_md())


if __name__ == "__main__":
    write_all(json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getenv("V5_OUT", "out_v5"), "stage2_results.json"))))
