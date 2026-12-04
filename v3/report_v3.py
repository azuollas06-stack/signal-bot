"""V3 automatinės ataskaitos (skaičiai tik iš paleidimo): INVESTAI_V3_DATA_QUALITY.md, INVESTAI_V3_VALIDATION_RESULTS.md, grafikai docs/v3/."""
import datetime as dt
import json
import os

from . import features as FT
from . import settings as S

NM = {"logit": "Logistinė regresija", "rf": "Random Forest", "xgb": "XGBoost", "lgbm": "LightGBM", "cat": "CatBoost", "hgb": "HGB (produkcinis)",
      "size": "Baseline: mažiausios", "momentum": "Baseline: momentum 12 mėn.", "quality": "Baseline: kokybė", "random": "Atsitiktinė"}
TN = {"y3x36": "3× per 36 mėn.", "y5x36": "5× per 36 mėn.", "y10x60": "10× per 60 mėn."}


def pct(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f} %".replace(".", ",")


def num(x, d=3):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


def ci(c):
    return "–" if not c or c[0] is None else f"{num(c[0])}…{num(c[1])}"


def cip(c):
    return "–" if not c else f"{pct(c[0])}–{pct(c[1])}"


def table(h, rows):
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def plots(res, d="docs/v3"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(d, exist_ok=True)
    W = res.get("walk_forward") or {}
    for t, w in W.items():
        m = w.get("metrics")
        if not m:
            continue
        fig, ax = plt.subplots(figsize=(8, 4))
        names = list(m)
        ax.bar(range(len(names)), [m[n]["p_at_30"] or 0 for n in names], color=["#2f6bff" if n in ("logit", "rf", "xgb", "lgbm", "cat", "hgb") else "#999" for n in names])
        ax.axhline(m[names[0]]["base"] or 0, color="#d33", ls="--", lw=1, label="bazinis dažnis")
        ax.set_xticks(range(len(names)), [NM[n].replace("Baseline: ", "") for n in names], rotation=35, ha="right", fontsize=8)
        ax.set_ylabel("Precision@30")
        ax.set_title(f"{TN[t]}: walk-forward su embargo")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(d, f"p30_{t}.png"), dpi=120)
        plt.close(fig)
    fr = (res.get("data_quality") or {}).get("freshness_v2_vs_v3") or {}
    if fr:
        ks = sorted(fr)
        fig, ax = plt.subplots(figsize=(8, 3.5))
        ax.plot(range(len(ks)), [fr[k]["v2"]["fresh_share"] or 0 for k in ks], label="V2 (senas XBRL pasirinkimas)", color="#999")
        ax.plot(range(len(ks)), [fr[k]["v3"]["fresh_share"] or 0 for k in ks], label="V3 (PIT pataisa)", color="#2f6bff")
        ax.set_xticks(range(0, len(ks), 4), [ks[i][:4] for i in range(0, len(ks), 4)])
        ax.set_ylabel("Dalis su šviežiais (≤135 d.) duomenimis")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(d, "freshness_v2_v3.png"), dpi=120)
        plt.close(fig)


def dq_md(res):
    q = res.get("data_quality") or {}
    L = ["# INVESTAI V3 – DUOMENŲ KOKYBĖ", "", f"Automatiškai sugeneruota {res.get('finished')}. Duomenų versija `{res.get('data_version')}`, "
         f"konfigūracija `{res.get('config_hash')}`, Git `{(res.get('env') or {}).get('git_sha')}`. V2 failai nekeisti.", "",
         "## 1. Aprėptis", "", table(["Rodiklis", "Reikšmė"], [["CIK istorinėje visatoje (2012+)", q.get("universe_ciks")], ["Su V3 XBRL eilutėmis", q.get("xbrl_v3")],
         ["Su kainomis", q.get("prices")], ["Kohortų eilučių (2012–2021)", q.get("rows")], ["Unikalių CIK", q.get("unique_ciks")],
         ["Eilučių be kainų (tik jautrumui)", q.get("unpriced_rows")], ["Senojoje visatoje", pct(q.get("in_old_universe_share"))],
         ["Tapatybės patikra (viešoji dalis / kapitalizacija)", ", ".join(f"{k}: {v}" for k, v in (q.get("identity") or {}).items())]]), ""]
    rows = [[y, d["listed_pit"], d["no_facts"], d["no_price"], d["identity_mismatch"], d["no_features"], d["filtered_small_or_penny"], d["priced_rows"],
             d["unpriced_rows"], d["stale_rows"]] for y, d in sorted((q.get("per_year") or {}).items(), key=lambda x: str(x[0]))]
    L += [table(["Metai", "Biržoje (PIT)", "Be XBRL", "Be kainos", "Tapatybės neatitikimas (atmesta)", "Be požymių", "< 30 mln. / < 1 $", "Su kaina",
                 "Be kainos (jautrumui)", "Pasenę duomenys (> 200 d.)"], rows), "", "## 2. Tikslai", ""]
    T = q.get("targets") or {}
    L.append(table(["Tikslas", "Pažymėta", "Teigiamų", "Būsenos"], [[TN[t], v["labeled"], v["positives"], ", ".join(f"{a}: {b}" for a, b in v["status"].items())] for t, v in T.items()]))
    L += ["", table(["Metai"] + [TN[t] for t in T], [[y] + [pct(T[t]["positive_rate_by_year"].get(y) if y in T[t]["positive_rate_by_year"] else T[t]["positive_rate_by_year"].get(str(y))) for t in T]
                                                     for y in sorted({int(y) for t in T for y in T[t]["positive_rate_by_year"]})])]
    mv = q.get("max_vs_end") or {}
    L += ["", f"**Trumpalaikis pikas ≠ realus rezultatas:** {mv.get('m36_ge_3_but_r36_lt_3')} atvejų per 36 mėn. kaina buvo pasiekusi 3×, bet pabaigoje buvo < 3× "
          f"(realiai 3× pabaigoje – {mv.get('r36_ge_3')}). 10× per 60 mėn.: pikas be galutinio rezultato – {mv.get('m60_ge_10_but_r60_lt_10')}, galutinis – {mv.get('r60_ge_10')}. "
          "V3 tikslai naudoja tik galutinę grąžą.", "", "## 3. XBRL žymos ir 2017 m. problema (D5)", ""]
    X = q.get("xbrl_tags") or {}
    L.append(table(["Sąvoka", "Laikotarpių", "V2 naudojo vėliau pateiktą reikšmę", "Dalis", "Iš jų skiriasi reikšmė", "Paveiktų įmonių", "Daugiausia (laikotarpio metai)"],
                   [[k, v["periods"], v["v2_used_later_filing"], pct(v["share"]), v["value_also_differs"], v["companies_affected"],
                     ", ".join(f"{a}: {b}" for a, b in sorted(v["by_period_year"].items(), key=lambda x: -x[1])[:3])] for k, v in X.items() if k != "revenue_tags"]))
    rt = X.get("revenue_tags") or {}
    L += ["", f"Laikotarpių, kur yra ir „Revenues“, ir ASC 606 žyma: {rt.get('periods_with_both_Revenues_and_ASC606')}; iš jų reikšmė skiriasi > 1 % (bendros vs veiklos pajamos): "
          f"{rt.get('of_which_value_differs_gt_1pct')}. V3 tokiu atveju ima anksčiausiai pateiktą; tą pačią dieną – prioritetinę (ASC 606).", ""]
    fr = q.get("freshness_v2_vs_v3") or {}
    if fr:
        L += ["## 4. Duomenų šviežumas: V2 vs V3", "", "![Šviežumas](docs/v3/freshness_v2_v3.png)", "",
              table(["Data", "Įmonių", "V2: šviežių dalis", "V3: šviežių dalis", "V2: amžiaus mediana", "V3: amžiaus mediana"],
                    [[k, v["v3"]["n"], pct(v["v2"]["fresh_share"]), pct(v["v3"]["fresh_share"]), v["v2"]["median_age"], v["v3"]["median_age"]] for k, v in sorted(fr.items())])]
    fa = q.get("financial_audit") or {}
    L += ["", "## 5. Finansinių duomenų auditas", "", f"Pajamų pataisymai: {fa.get('restatements_revenue')}", "",
          "**Finansinių metų pabaigos mėnuo (įmonių):** " + ", ".join(f"{k}: {v}" for k, v in (fa.get("fiscal_year_end_month") or {}).items()),
          "", "**Pateikimo vėlavimas (dienos nuo laikotarpio pabaigos):**", "",
          table(["Laikotarpio metai", "Mediana", "90 %", "n"], [[y, v["median"], v["p90"], v["n"]] for y, v in (fa.get("filing_lag_days_by_period_year") or {}).items()]),
          "", "**Duomenų amžius prognozės dieną:**", "",
          table(["Kohorta", "Mediana, d.", "Pasenę (> 200 d.)"], [[y, v["median_days"], pct(v["stale_share_gt_200d"])] for y, v in (fa.get("data_age_by_year") or {}).items()]),
          "", "**Naudotos pajamų žymos:** " + ", ".join(f"{k}: {v}" for k, v in (fa.get("revenue_tag_used") or {}).items()), "",
          "## 6. Praleistos reikšmės", "", table(["Požymis", "Grupė", "Trūksta"], [[c, next(g for g, fs in FT.GROUPS.items() if c in fs), f"{v} %".replace(".", ",")]
                                                                               for c, v in (q.get("missing_pct") or {}).items()]),
          "", "## 7. Apsaugos testai", "", table(["Testas", "Rezultatas", "Detalės"], [[x["name"], "✅" if x["ok"] else "❌", f"`{json.dumps(x['detail'], ensure_ascii=False, default=str)[:150]}`"]
                                                                                for x in res.get("guards") or []])]
    return "\n".join(L) + "\n"


def val_md(res):
    W = res.get("walk_forward") or {}
    L = ["# INVESTAI V3 – VALIDAVIMO REZULTATAI", "", f"Automatiškai sugeneruota {res.get('finished')}. Duomenų versija `{res.get('data_version')}`, "
         f"konfigūracija `{res.get('config_hash')}`. 2022 m. kohorta (V2 holdout) V3 vertinime NENAUDOJAMA.", "",
         f"**Iš anksto užregistruota pranašumo taisyklė:** {S.ADVANTAGE_RULE}", ""]
    for t, w in W.items():
        L += [f"## {TN[t]}", ""]
        if not w.get("metrics"):
            L.append(f"Vertinimas neįmanomas: {w.get('skipped')}")
            continue
        L.append(table(["Testo kohorta", "Mokymo kohortos", "Mokymo eil.", "Testo eil."], [[y, v["train"], v["n_train"], v["n_test"]] for y, v in w["train_test"].items()]))
        if w.get("skipped"):
            L.append(f"\nPraleisti testo metai (per mažai teigiamų mokymui): {w['skipped']}")
        m = w["metrics"]
        L += ["", table(["Modelis", "AUC", "PR-AUC", "AUC dydžio viduje", "P@10", "P@30 (95 % PI)", "Top 10 %", "Recall top 10 %"],
                        [[NM[n], num(v["auc"]), num(v["pr_auc"]), num(v["size_neutral_auc"]), pct(v["p_at_10"]), f"{pct(v['p_at_30'])} ({cip(v['p_at_30_ci95'])})",
                          pct(v["top10pct_hit"]), pct(v["recall_top10pct"])] for n, v in m.items()]),
              "", f"Bazinis dažnis: {pct(m['hgb']['base'])} (n = {m['hgb']['n']}, teigiamų {m['hgb']['pos']}). Atsitiktinės atrankos P@30: "
              f"{pct(w['random_draws']['p_at_30_mean'])} (95 % {pct(w['random_draws']['p_at_30_p2_5'])}–{pct(w['random_draws']['p_at_30_p97_5'])}).",
              "", f"![P@30](docs/v3/p30_{t}.png)", "", "**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – tikrieji intervalai gali būti platesni)", "",
              table(["Palyginimas", "AUC skirtumas (95 %)", "P@30 skirtumas (95 %)", "Metų, kai P@30 geresnis", "Pranašumas įrodytas"],
                    [[k.replace("_vs_", " vs ").replace("hgb", "HGB"), f"{num(v['auc_diff'])} ({ci(v['auc_diff_ci95'])})", f"{pct(v['p30_diff'])} ({cip(v['p30_diff_ci95'])})",
                      f"{v['years_p30_better']}/{v['years']}", "✅" if v["proven"] else "❌"] for k, v in w["comparisons"].items()]), ""]
        pf = w["portfolio"]
        L += ["**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**", "",
              table(["Metodas", "Vid. grąža (×)", "Po kaštų", "Mediana", "Didž. nuosmukis", "Apyvarta", "Prieš sektoriaus ETF", "Visos akcijos (EW)", "SPY", "IWM"],
                    [[NM[n], num(v["mean"].get("mean_r"), 2), num(v["mean"].get("mean_r_net_costs"), 2), num(v["mean"].get("median_r"), 2), pct(v["mean"].get("mdd")),
                      pct(v["mean"].get("turnover_vs_prev")), num(v["mean"].get("excess_vs_sector_etf"), 2), num(v["mean"].get("ew_universe_mean_r"), 2),
                      num(v["mean"].get("SPY_r"), 2), num(v["mean"].get("IWM_r"), 2)] for n, v in pf.items()]),
              "", "Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): "
              + "; ".join(f"{NM[n]} {num(v['mean'].get('mean_r'), 2)}×" for n, v in w.get("portfolio_liquid", {}).items()), ""]
        cal = w.get("calibration") or {}
        L += [f"**Kalibracija ({NM[S.PRODUCTION_MODEL]}):** " + ", ".join(f"{y}: BSS {num(v.get('bss'))}" for y, v in cal.get("per_year", {}).items() if v.get("available"))
              + f". Rodyti tikimybes: {'TAIP' if cal.get('show_probabilities') else 'NE'}.", ""]
        L += ["**Pagal metus (AUC / P@30):**", "", table(["Metai"] + [NM[n] for n in ("hgb", "logit", "lgbm", "size", "momentum", "quality")],
                                                         [[y] + [f"{num(m[n]['per_year'].get(y, {}).get('auc'))} / {pct(m[n]['per_year'].get(y, {}).get('p_at_30'))}"
                                                                 for n in ("hgb", "logit", "lgbm", "size", "momentum", "quality")] for y in sorted(m["hgb"]["per_year"])]), ""]
    b = res.get("base_features_v3_data") or {}
    if b:
        L += ["## V2 požymiai su V3 duomenimis (2017 m. klaidos pataisos poveikis, 3×)", "",
              table(["Modelis", "AUC", "AUC dydžio viduje", "P@30"], [[NM[n], num(v["auc"]), num(v["size_neutral_auc"]), pct(v["p_at_30"])] for n, v in b.items()]),
              "", "Palyginimui V2 (V2 duomenys, tas pats embargo): HGB AUC 0,618, P@30 10,0 %; logit AUC 0,621, P@30 12,0 %.", ""]
    F = res.get("features") or {}
    if F:
        L += ["## Požymių analizė (tiriamoji – NE naudota modeliui parinkti)", "", "**Ablation (3×, HGB ir logit, embargo walk-forward 2017–2021):**", "",
              table(["Rinkinys", "HGB AUC", "HGB AUC dydžio viduje", "HGB P@30", "Logit AUC", "Logit AUC dydžio viduje", "Logit P@30"],
                    [[k, num(v["hgb"]["auc"]), num(v["hgb"]["size_neutral_auc"]), pct(v["hgb"]["p_at_30"]), num(v["logit"]["auc"]), num(v["logit"]["size_neutral_auc"]),
                      pct(v["logit"]["p_at_30"])] for k, v in F["ablation"].items()]),
              "", "**Kiekvienas požymis atskirai (2017–2021, 3×):** AUC ir AUC dydžio kvintilių viduje (ar informacija ne vien dėl dydžio).", "",
              table(["Požymis", "AUC", "Kryptis", "AUC dydžio viduje", "Koreliacija su dydžiu", "Trūksta"],
                    [[k, num(v["auc"]), v["direction"], num(v["size_neutral_auc"]), num(v["corr_log_mcap"], 2), pct(v["missing"])]
                     for k, v in sorted(F["univariate"].items(), key=lambda x: -abs((x[1]["size_neutral_auc"] or 0.5) - 0.5))]),
              "", "**Permutacinė svarba (HGB, testo metai, AUC kritimas):** " + ", ".join(f"{k} {num(v, 4)}" for k, v in F["permutation_hgb"][:12]),
              "", "**Multikolinearumas:** stipriai koreliuotos poros (|ρ| ≥ 0,8): " + ("; ".join(f"{a}–{b} {num(r, 2)}" for a, b, r in F["collinearity"]["high_corr_pairs"]) or "nėra")
              + ". VIF > 10: " + (", ".join(f"{k} {v}" for k, v in F["collinearity"]["vif"].items() if v and v > 10) or "nėra"), ""]
    cp = res.get("component_predictive") or {}
    if cp:
        L += ["## Komponentų balai kaip atskiri reitingai (3×, 2017–2021)", "", table(["Komponentas", "AUC", "AUC dydžio viduje", "P@30", "Top 10 %"],
              [[k.replace("score_", ""), num(v.get("auc")), num(v.get("size_neutral_auc")), pct(v.get("p_at_30")), pct(v.get("top10pct_hit"))] for k, v in cp.items()]),
              "", "Rizikos balas vertintas apverstas (mažesnė rizika = aukščiau). Komponentai rodomi kaip aprašomieji signalai; bendras balas – tik modelio procentilis.", ""]
    se = res.get("sensitivity") or {}
    if se.get("scenarios"):
        L += ["## Jautrumas: įmonės be kainų (3×, 2017–2021)", "", "**REALŪS STEBĖJIMAI (tik įmonės su kainomis):**", "",
              table(["Metodas", "AUC", "P@30", "Top 10 %", "Top 30 vid. grąža"], [[NM[n], num(v.get("auc")), pct(v.get("p_at_30")), pct(v.get("top10pct_hit")), num(v.get("top30_mean_r"), 2)]
                                                                               for n, v in se["real_only"].items()]),
              "", "**HIPOTETINIAI SCENARIJAI (priskirtos grąžos – prielaidos, ne faktai):**", ""]
        for sname, d in se["scenarios"].items():
            L += [f"*{sname}* – prielaidos: {json.dumps(se['assumptions'][sname], ensure_ascii=False)}", "",
                  table(["Metodas", "AUC", "P@30", "Top 10 %", "Top 30 vid. grąža", "Be kainų įmonių top 30"],
                        [[NM[n], num(v.get("auc")), pct(v.get("p_at_30")), pct(v.get("top10_hit")), num(v.get("top30_mean_r"), 2), pct(v.get("hyp_share_top30"))]
                         for n, v in d.items()]), ""]
        L.append("Įmonių skaičius pagal metus: " + "; ".join(f"{y}: su kaina {v['priced']}, be kainos {v['unpriced']}" for y, v in se.get("counts", {}).items()))
    sn = res.get("snapshots") or {}
    if sn:
        L += ["", "## Ateities kohortų snapshot'ai", "", table(["Data", "Tipas", "Įmonių", "Įrašytas šiame paleidime", "Modeliai"],
              [[k, v["kind"], v["rows"], "taip" if v["written"] else "jau buvo (nekeista)", ", ".join(v["models"])] for k, v in sn.items()])]
    return "\n".join(L) + "\n"


def write_all(res):
    # V4 pakeitimas: suplanuoti savaitiniai paleidimai neperrašo užfiksuotų V3 ataskaitų – rašo į reports/v3_runs/<data>/
    d = "."
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and os.path.exists("INVESTAI_V3_VALIDATION_RESULTS.md"):
        d = os.path.join("reports", "v3_runs", dt.date.today().isoformat())
        os.makedirs(d, exist_ok=True)
    else:
        try:
            plots(res)
        except Exception as e:
            print("grafikų klaida:", e)
    with open(os.path.join(d, "INVESTAI_V3_DATA_QUALITY.md"), "w") as fh:
        fh.write(dq_md(res))
    with open(os.path.join(d, "INVESTAI_V3_VALIDATION_RESULTS.md"), "w") as fh:
        fh.write(val_md(res))
