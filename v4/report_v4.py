"""V4 ataskaitos iš v4_results.json. Suplanuoti (schedule) paleidimai rašo į reports/v4_runs/<data>/ – ankstesnės ataskaitos neperrašomos."""
import datetime as dt
import json
import os

from . import features_v4 as F
from . import settings as S

NAMES = {"sn_hgb_B": "Size-Neutral Ranker (HGB, B) – PIRMINIS", "sn_logit_B": "Logit, B", "sn_rf_B": "Random Forest, B", "sn_xgb_B": "XGBoost, B",
         "sn_lgbm_B": "LightGBM, B", "sn_cat_B": "CatBoost, B", "A_hgb": "HGB, A (be log_mcap)", "A_logit": "Logit, A", "R_hgb": "HGB, rezidualizuota",
         "R_logit": "Logit, rezidualizuota", "v3_hgb": "V3 HGB (su dydžiu)", "size": "Dydžio taisyklė", "momentum": "Momentum", "quality": "Kokybė",
         "random": "Atsitiktinė"}
TN = {"y3x36": "3× per 36 mėn.", "y5x36": "5× per 36 mėn.", "y10x60": "10× per 60 mėn."}


def f3(x):
    return "–" if x is None else f"{x:.3f}".replace(".", ",")


def pc(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f}".replace(".", ",") + " %"


def ci(v, fn=f3):
    if not v:
        return "–"
    return f"{fn(v['mean'])} [{fn(v['ci95'][0])}; {fn(v['ci95'][1])}]"


def yes(b):
    return "✅" if b else "❌"


def _dir():
    if os.getenv("GITHUB_EVENT_NAME") == "schedule":
        d = os.path.join("reports", "v4_runs", dt.date.today().isoformat())
        os.makedirs(d, exist_ok=True)
        return d
    return "."


def header(res):
    return [f"Paleidimas: {res.get('finished', '')} · duomenų versija `{res.get('data_version', '–')}` · kodas `{(res.get('env') or {}).get('git_sha', '')[:7]}` · "
            f"registracija `{res.get('preregistration_sha256', '')[:16]}` · būsena **{res.get('status')}**", ""]


def validation(res):
    L = ["# InvestAI V4 – validavimo rezultatai", ""] + header(res)
    if res.get("status") != "ok":
        L += [f"**Paleidimas nepavyko:** {res.get('error')}", ""]
    c = res.get("criteria") or {}
    L += ["## Sprendimas pagal iš anksto užregistruotus kriterijus (tiriamasis lygis, 2017–2021)", "", f"**{c.get('decision', '–')}**", "",
          "| Kriterijus | Įvykdyta | Reikšmė |", "|---|---|---|"]
    desc = {"C1": "SN_AUC skirtumas vs dydis, 95 % PI > 0", "C2": "WG_P30 skirtumas vs dydis, 95 % PI > 0", "C3": "≥ 4/5 metų geriau ir SN_AUC > 0,5 kasmet",
            "C4": "Nuosmukis ≤ dydis − 10 p. p. ir ≤ IWM − 15 p. p.", "C5": "Grynoji CAGR > dydis ir > IWM", "C6": "Su likvidumo filtru vis dar geriau"}
    for k in ("C1", "C2", "C3", "C4", "C5", "C6"):
        v = c.get(k) or {}
        val = {kk: vv for kk, vv in v.items() if kk != "ok"}
        if k in ("C1", "C2"):
            val = ci(v.get("value"), f3 if k == "C1" else pc)
        L.append(f"| {k}: {desc[k]} | {yes(v.get('ok'))} | {val} |")
    L += ["", "Šie metai jau buvo matyti V3 metu, todėl net teigiamas rezultatas čia yra tik tiriamasis. Patvirtinamasis testas – 2023-12-31 kohorta "
          f"(vertinama po {S.CONFIRM_EVAL_AFTER}).", ""]
    for target, r in (res.get("size_neutral") or {}).items():
        L += [f"## {TN[target]}", ""]
        if not r.get("metrics"):
            L += [f"Nevertinta: {r.get('skipped')}", ""]
            continue
        L += ["| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |", "|---|---|---|---|---|---|---|---|---|"]
        for l, m in r["metrics"].items():
            L.append(f"| {NAMES.get(l, l)} | {f3(m['auc'])} | **{f3(m['sn_auc'])}** | {pc(m['p_at_30'])} | {pc(m['wg_p_at_30'])} | {pc(m['wg_p_at_10'])} | "
                     f"{pc(m['top10_within_hit'])} | {pc(m['top10_within_recall'])} | {f3(r['score_size_spearman'].get(l))} |")
        L += ["", f"Teigiamų dažnis: {pc(r['metrics']['size']['base'])}; mokymas / testas: " +
              ", ".join(f"{y}: {v['train']} ({v['n_test']})" for y, v in r["train_test"].items()), ""]
        L += ["**Palyginimai (bootstrap 95 % PI, vienpusė p):**", "", "| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |", "|---|---|---|---|---|"]
        for k, v in r["comparisons"].items():
            if k.startswith("sn_hgb_B") or k.endswith("_vs_size"):
                L.append(f"| {k} | {ci(v['sn_auc_diff'])} (p={f3((v['sn_auc_diff'] or {}).get('p_one_sided'))}) | {ci(v['wg_p30_diff'], pc)} | "
                         f"{ci(v['p30_diff'], pc)} | {v['years_wg_p30_better']}/{v['years']} |")
        pm = r["metrics"].get("sn_hgb_B") or {}
        if pm.get("per_quintile"):
            L += ["", "**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):", "", "| Kvintilis | n | Teigiamų | AUC | P@10 |", "|---|---|---|---|---|"]
            for q, v in pm["per_quintile"].items():
                L.append(f"| {q} | {v['n']} | {pc(v['base'])} | {f3(v['auc'])} | {pc(v['p_at_10'])} |")
            L += ["", "**Pagal absoliutų dydį:**", "", "| Grupė | n | Teigiamų | AUC | P@10 |", "|---|---|---|---|---|"]
            for b, v in pm["per_bin"].items():
                L.append(f"| {b} | {v['n']} | {pc(v['base'])} | {f3(v['auc'])} | {pc(v['p_at_10'])} |")
            L += ["", "**Pagal metus:**", "", "| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |", "|---|---|---|---|---|---|"]
            sz = r["metrics"]["size"]["per_year"]
            for y, v in pm["per_year"].items():
                L.append(f"| {y} | {v['n']} | {f3(v['sn_auc'])} | {pc(v['wg_p_at_30'])} | {pc(v['p_at_30'])} | {pc(sz.get(y, sz.get(str(y), {})).get('wg_p_at_30'))} |")
        L.append("")
    sr = res.get("size_reconstruction") or {}
    if sr:
        L += ["## Ar modelis „slapta“ atkuria dydį?", "", "HGB regresorius bando atspėti log(kapitalizacija) iš modelio požymių (testo metai, R²):", ""]
        for k, v in sr.items():
            L.append(f"- {k}: vidutinis R² {f3(v['r2_mean'])} ({', '.join(f'{y}: {f3(x)}' for y, x in v['r2_by_year'].items())})")
        L += ["", "A metodas (be log_mcap) dydį atkuria beveik visiškai – todėl jis nėra dydžiui neutralus. B metodas (procentiliai grupės viduje) "
              "dydžio informaciją pašalina pagal konstrukciją.", ""]
    h = (c.get("secondary_holm") or {})
    if h:
        sig = [k for k, v in h.items() if v["significant"]]
        L += ["## Antriniai palyginimai (Holm-Bonferroni, SN_AUC prieš dydį)", "", f"Iš {len(h)} palyginimų reikšmingi po korekcijos: "
              + (", ".join(sig) if sig else "nė vienas"), ""]
    ra = res.get("risk_adjusted") or {}
    if ra.get("wg30"):
        L += ["## Rizikos koreguotas reitingas (atskiras nuo pirminio)", "", f"Vertinti metai: {ra.get('evaluation_years')}. λ kiekvieniems metams (parinkti tik iš mokymo duomenų): "
              + "; ".join(f"{y}: {v if not isinstance(v, dict) else (str(v.get('lambda_survival', '–')) + ' / ' + str(v.get('lambda_vol', '–')) if 'lambda_survival' in v else v.get('status'))}" for y, v in ra["chosen"].items()), "",
              "| Reitingas (WG top 30) | Naudingumas 1(3×) − 1(≤ 0,2×) | 3× dažnis | Sunkus nuostolis | Mediana r36 | Vidurkis r36 |", "|---|---|---|---|---|---|"]
        for k, v in ra["wg30"].items():
            L.append(f"| {k} | {f3(v['utility'])} | {pc(v['hit_3x'])} | {pc(v['severe_loss'])} | {f3(v['median_r36'])} | {f3(v['mean_r36'])} |")
        L.append("")
    st = res.get("stack") or {}
    if st.get("metrics"):
        m = st["metrics"]
        L += ["## Kombinuotas (submodelių) reitingas", "", f"SN_AUC {f3(m['sn_auc'])}, WG_P30 {pc(m['wg_p_at_30'])}, P@30 {pc(m['p_at_30'])}. Svoriai pagal metus: "
              + "; ".join(f"{y}: " + ", ".join(f"{k} {f3(x)}" for k, x in w.items()) for y, w in st["weights_by_year"].items()), ""]
    L += ["## Apsaugos", ""] + [f"- {yes(x['ok'])} {x['name']}" for x in res.get("guards", [])] + [""]
    conf = res.get("confirmatory") or {}
    L += ["## Patvirtinamasis testas (2023-12-31 kohorta)", "", f"Būsena: {conf.get('status', conf.get('confirmed'))}", ""]
    return L


def data_quality(res):
    q = res.get("data_quality") or {}
    L = ["# InvestAI V4 – duomenų kokybė", ""] + header(res)
    if not q:
        return L + ["Duomenų kokybės etapas nepasiektas.", ""]
    L += ["## Visata ir išlikimo šališkumas", "", f"Eilučių su kainomis: {q['rows_priced']}; be kainų (tik finansiniai duomenys): {q['rows_unpriced']}. "
          f"Pašalinta eilučių be baigtinės kapitalizacijos: {res.get('dropped_no_mcap_priced')}; su neįtikėtina kapitalizacija (> 6 trln. $, duomenų klaida): "
          f"{(res.get('dropped_absurd_mcap_priced') or {}).get('n')} – pavyzdžiai: {(res.get('dropped_absurd_mcap_priced') or {}).get('examples')}. V3 šias eilutes naudojo.",
          f"Eilučių su kainomis dalis, kurių įmonė išbraukta per 36 mėn.: **{pc(q['priced_rows_exit_in_36m_share'], 2)}**; visoje tinkamoje listinguotoje visatoje "
          f"(su kainomis ir be) – **{pc(q.get('all_rows_exit_in_36m_share'), 2)}**. Tickeris imamas iš dabartinio SEC sąrašo, todėl įsigytos ir bankrutavusios "
          "įmonės dažniausiai neturi kainų ir į multibagger vertinimą nepatenka (išimtis – perėjusios į OTC, kurių kainos lieka).", "",
          "| Metai | Biržoje | Su kainomis | Be kainų | Tapatybės neatitikimai |", "|---|---|---|---|---|"]
    for y, d in q["per_year"].items():
        L.append(f"| {y} | {d['listed_pit']} | {d['priced_rows']} | {d['unpriced_rows']} | {d['identity_mismatch']} |")
    L += ["", "## Dydžio grupės", "", "Kvintilių apatinės ribos (mln. $) kiekvienais metais:", "", "| Metai | K0 | K1 | K2 | K3 | K4 |", "|---|---|---|---|---|---|"]
    for y, b in q["size_quintile_bounds_musd"].items():
        L.append(f"| {y} | " + " | ".join(f3(x) if x is None else f"{x:,.0f}".replace(",", " ") for x in b) + " |")
    L += ["", "Eilutės pagal absoliutų dydį: " + ", ".join(f"{k}: {v}" for k, v in q["abs_bins_rows"].items()), "",
          "## Tikslai pagal dydžio kvintilį", "", "| Tikslas | Teigiamų | Su etikete | K0 | K1 | K2 | K3 | K4 |", "|---|---|---|---|---|---|---|---|"]
    for t, v in q["targets"].items():
        L.append(f"| {t} | {v['positives']} | {v['labeled']} | " + " | ".join(pc(v['rate_by_quintile'].get(k)) for k in range(5)) + " |")
    s = q["survival"]
    L += ["", "## Išgyvenimo tikslas (visa listinguota visata)", "", f"Eilučių: {s['rows']}, iš jų su kainomis {pc(s['priced_share'])}.",
          f"S1 (bankrotas) – be kainų {pc(s['S1_by_priced'].get(0), 2)}, su kainomis {pc(s['S1_by_priced'].get(1), 2)}; "
          f"S2 (bankrotas ar išbraukimas be įsigijimo) – be kainų {pc(s['S2_by_priced'].get(0), 2)}, su kainomis {pc(s['S2_by_priced'].get(1), 2)}.",
          "Išėjimų tipai per 36 mėn.: " + ", ".join(f"{k}: {v}" for k, v in s["exit_types"].items()), "",
          "## Naujų šaltinių aprėptis", "", f"- SEC insider (Form 3/4/5): ketvirčių gauta {q['insider'].get('quarters_ok')}, nepavyko {len(q['insider'].get('quarters_failed', {}))}; "
          f"įrašų {q['insider'].get('rows', 0)}; eilučių su insider pranešimais per 12 mėn.: {pc(q['insider_coverage_rows'])}",
          f"- Darbuotojų skaičius (dei:EntityNumberOfEmployees) – augimas apskaičiuojamas {pc(q['employees_coverage'])} eilučių",
          f"- Įsigijimų išlaidos (organinio augimo atskyrimui) – {pc(q['acq_coverage'])} eilučių",
          f"- Pasenę finansiniai duomenys (> 200 d.): {pc(q['stale_share'])}", "",
          "## Trūkstamos V4 požymių reikšmės (%)", "", "| Požymis | Trūksta |", "|---|---|"]
    for k, v in sorted(q["missing_pct_v4"].items(), key=lambda kv: -(kv[1] or 0)):
        L.append(f"| {k} | {f3(v)} |")
    return L + [""]


def features(res):
    L = ["# InvestAI V4 – požymių analizė", ""] + header(res)
    fa = res.get("features") or {}
    if fa.get("univariate"):
        L += ["## Kiekvienas požymis atskirai (3×, 2017–2021)", "", "SN_AUC < 0,5 reiškia, kad mažesnė reikšmė siejasi su dažnesniu 3×. "
              "Reikšmingumas – Holm-Bonferroni per visus požymius.", "",
              "| Požymis | Grupė | AUC | SN_AUC | ρ su dydžiu | Trūksta | p | Reikšmingas po korekcijos |", "|---|---|---|---|---|---|---|---|"]
        for k, v in sorted(fa["univariate"].items(), key=lambda kv: -abs((kv[1]["sn_auc"] or 0.5) - 0.5)):
            L.append(f"| {k} | {v['group']} | {f3(v['auc'])} | {f3(v['sn_auc'])} | {f3(v['size_spearman'])} | {pc(v['missing'])} | {f3(v['p_two_sided'])} | {yes(v['holm_significant'])} |")
        L += ["", "## Pirminis modelis be kiekvienos grupės (ablation)", "", "| Be grupės | AUC | SN_AUC | WG_P30 |", "|---|---|---|---|"]
        for k, v in fa["ablation_groups"].items():
            L.append(f"| {k} | {f3(v['auc'])} | {f3(v['sn_auc'])} | {pc(v['wg_p_at_30'])} |")
        L += ["", f"Stipriai koreliuotos poros (|ρ| ≥ 0,8, mokymo laikotarpis): {len(fa['collinear_pairs'])} – " +
              "; ".join(f"{a}–{b} {f3(r)}" for a, b, r in fa["collinear_pairs"][:20]), ""]
    gd = res.get("growth") or {}
    if gd:
        L += ["## Growth Detector", ""]
        bt = gd.get("business_target", {}).get("metrics", {})
        if bt:
            L += ["**Ar atpažįsta būsimą verslo augimą** (TTM pajamos po metų ≥ 1,25×):", "", "| Modelis | AUC | SN_AUC | WG_P30 |", "|---|---|---|---|"]
            for k, m in bt.items():
                L.append(f"| {k} | {f3(m['auc'])} | {f3(m['sn_auc'])} | {pc(m['wg_p_at_30'])} |")
            L.append("")
        st = gd.get("stock_target", {}).get("metrics", {})
        L += ["**Ar tai virsta akcijų 3×:**", "", "| Modelis | AUC | SN_AUC | WG_P30 |", "|---|---|---|---|"]
        for k, m in st.items():
            L.append(f"| {k} | {f3(m['auc'])} | {f3(m['sn_auc'])} | {pc(m['wg_p_at_30'])} |")
        if gd.get("growth_to_returns"):
            L += ["", "Pagal augimo prognozės kvintilį (dydžio grupės viduje): " + "; ".join(
                f"Q{q}: 3× {pc(v['y3x36'])}, mediana r36 {f3(v['median_r36'])}" for q, v in gd["growth_to_returns"].items())]
        L += ["", "Ablation: " + "; ".join(f"{k}: verslo SN_AUC {f3(v['biz_sn_auc'])}, 3× SN_AUC {f3(v['y3x36_sn_auc'])}" for k, v in gd.get("ablation", {}).items()), ""]
    sv = res.get("survival") or {}
    if sv.get("fs_hgb"):
        L += ["## Financial Survival", "", f"Visata: {sv['universe']}.", "", "| Modelis | S2 AUC | S2 SN_AUC | S1 AUC |", "|---|---|---|---|"]
        for k in ("fs_hgb", "fs_logit", "random"):
            L.append(f"| {k} | {f3(sv[k]['S2']['auc'])} | {f3(sv[k]['S2']['sn_auc'])} | {f3(sv[k]['S1']['auc'])} |")
        L += ["", f"Saugiausi 30 (6 per kvintilį): žlugimų dažnis {pc(sv['safest_wg30']['S2_rate'], 2)} vs visų {pc(sv['safest_wg30']['all_S2_rate'], 2)}; "
              f"rizikingiausi 30 – {pc(sv['riskiest_wg30']['S2_rate'], 2)}. S3 (r36 ≤ 0,2×, tik su kainomis) AUC {f3(sv['fs_hgb_S3_priced']['auc'])}.", ""]
    va = res.get("valuation") or {}
    if va.get("metrics"):
        p = va["plus_vs_base"]
        L += ["## Vertinimas", "", f"Logit [dydis, momentum] → + vertinimas: SN_AUC skirtumas {ci(p['sn_auc_diff'])}, WG_P30 skirtumas {ci(p['wg_p30_diff'], pc)}.",
              f"Vien vertinimo požymiai (HGB, B) prieš dydį: SN_AUC skirtumas {ci(va['vm_hgb_B_vs_size']['sn_auc_diff'])}.", "",
              "3× dažnis pagal augimo ir P/S tercilius (ar rinka jau įkainojo augimą):", "", "| Augimas \\ P/S | pigus | vidutinis | brangus |", "|---|---|---|---|"]
        gx = va["growth_x_valuation"]
        for a in ("lėtas", "vidutinis", "greitas"):
            L.append(f"| {a} | " + " | ".join(f"{pc(gx.get(f'{a}|{b}', {}).get('y3x36'))} (n={gx.get(f'{a}|{b}', {}).get('n', 0)})" for b in ("pigus", "vidutinis", "brangus")) + " |")
        L.append("")
    ow = res.get("ownership") or {}
    if ow:
        inc = ow.get("increment") or {}
        L += ["## Nuosavybė ir rinkos signalai", "", f"Insider pranešimų aprėptis: {pc(ow.get('rows_with_insider_filings_12m'))}; atviros rinkos pirkimai per 12 mėn.: "
              f"{pc(ow.get('rows_with_open_market_buy_12m'))}. Prieaugis pirminiam modeliui (su vs be nuosavybės požymių): SN_AUC {ci(inc.get('sn_auc_diff'))}.", "",
              "| Požymis | SN_AUC | Aprėptis |", "|---|---|---|"]
        for k, v in ow.get("univariate", {}).items():
            L.append(f"| {k} | {f3(v['sn_auc'])} | {pc(v['coverage'])} |")
        L += ["", "Institucinė nuosavybė (13F), short interest ir analitikų revizijos neintegruoti – žr. INVESTAI_V4_DATA_QUALITY.md / ROADMAP (aprėpties ir licencijų auditas).", ""]
    return L


def portfolio(res):
    P = res.get("portfolio") or {}
    L = ["# InvestAI V4 – portfelių rezultatai", ""] + header(res)
    if not P:
        return L + ["Portfelių etapas nepasiektas.", ""]
    L += ["Vienodi svoriai. WG = po lygiai iš kiekvieno dydžio kvintilio; Visi = top N iš visos visatos. Kaštai: round-trip 2 % (< 300 mln.), 1 % (< 2 mlrd.), 0,3 %. "
          "**Visata – tik įmonės su kainomis (beveik vien išlikusios), todėl visos grąžos yra optimistinės.**", "",
          "## Metinis perbalansavimas (gruodžio 31 d., laikoma 12 mėn.)", "", "| Strategija | Režimas | Grynoji CAGR | Iš viso | Didž. nuosmukis | Blogiausi m. | Mediana m. | Geriausi m. | Apyvarta |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, modes in P["annual"].items():
        for mk in ("wg_top30", "all_top30", "wg_top10", "wg_top50"):
            v = modes.get(mk) or {}
            L.append(f"| {name} | {mk} | {pc(v.get('cagr_net'))} | {pc(v.get('total_net'))} | {pc(v.get('mdd'))} | {pc(v.get('worst_year'))} | {pc(v.get('median_year'))} | "
                     f"{pc(v.get('best_year'))} | {pc(v.get('avg_turnover'))} |")
    for e, b in P.get("benchmarks", {}).items():
        a = b["annual"]
        L.append(f"| {e} | – | {pc(a.get('cagr_net'))} | {pc(a.get('total_net'))} | {pc(a.get('mdd'))} | {pc(a.get('worst_year'))} | – | {pc(a.get('best_year'))} | – |")
    L += ["", "## Su likvidumo filtru (≥ 1 mln. $ per dieną), WG top 30", "", "| Strategija | Grynoji CAGR | Nuosmukis | WG_P30 (3×) |", "|---|---|---|---|"]
    for name, v in P["annual_liquid"].items():
        w = v.get("wg_top30") or {}
        L.append(f"| {name} | {pc(w.get('cagr_net'))} | {pc(w.get('mdd'))} | {pc(v.get('wg_p30_hit'))} |")
    L += ["", "## Kohortos buy & hold 36 mėn. (WG top 30)", "", "| Strategija | Vid. grynoji | Kohortų mediana | Blogiausia | Geriausia | 3× dažnis | ≤ 0,2× dažnis | Blogiausias nuosmukis |",
          "|---|---|---|---|---|---|---|---|"]
    for name, modes in P["cohort_36m"].items():
        v = modes.get("wg_top30") or {}
        L.append(f"| {name} | {f3(v.get('mean_net'))}× | {f3(v.get('median_cohort_net'))}× | {f3(v.get('worst_cohort_net'))}× | {f3(v.get('best_cohort_net'))}× | "
                 f"{pc(v.get('mean_hit'))} | {pc(v.get('mean_severe_loss'))} | {pc(v.get('worst_mdd'))} |")
    for e, b in P.get("benchmarks", {}).items():
        L.append(f"| {e} | {f3(b['cohort_36m']['mean'])}× | – | – | – | – | – | – |")
    L += [""] + [f"- {n}" for n in P.get("notes", [])] + ["", "Mėnesinis perbalansavimas nevertintas: požymiai skaičiuojami tik metų pabaigai.", ""]
    return L


def write_all(res):
    d = _dir()
    for name, fn in (("INVESTAI_V4_VALIDATION_RESULTS.md", validation), ("INVESTAI_V4_DATA_QUALITY.md", data_quality),
                     ("INVESTAI_V4_FEATURE_ANALYSIS.md", features), ("INVESTAI_V4_PORTFOLIO_RESULTS.md", portfolio)):
        try:
            txt = "\n".join(fn(res))
        except Exception as e:
            txt = f"# {name}\n\nAtaskaitos generavimo klaida: {type(e).__name__}: {e}\n"
        with open(os.path.join(d, name), "w") as fh:
            fh.write(txt)
