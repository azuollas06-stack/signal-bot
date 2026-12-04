"""V4 tyrimo etapai: dydžiui neutralus palyginimas, augimo detektorius, finansinis išgyvenimas, vertinimas, nuosavybė,
kombinuotas ir rizikos koreguotas reitingai. Visi rezultatai – tiriamieji (2017–2021); patvirtinamasis testas – 2023 kohorta."""
import numpy as np
import pandas as pd

from v3 import features as FT3

from . import features_v4 as F
from . import models_v4 as M
from . import size_groups as G
from . import settings as S


def pct_in_q(o, col):
    return o.groupby(["year", "szq"])[col].rank(pct=True)


# ---------------------------------------------------------------- 2 etapas: dydžiui neutralus
def sn_specs():
    sp = [("sn_hgb_B", "hgb", "B", F.NON_SIZE)]
    sp += [(f"sn_{a}_B", a, "B", F.NON_SIZE) for a in S.MODELS if a != "hgb"]
    sp += [("A_hgb", "hgb", "raw", [f for f in F.ALL if f != "log_mcap"]), ("A_logit", "logit", "raw", [f for f in F.ALL if f != "log_mcap"]),
           ("R_hgb", "hgb", "R", F.NON_SIZE), ("R_logit", "logit", "R", F.NON_SIZE),
           ("v3_hgb", "hgb", "raw", FT3.ALL)]
    sp += [(b, b, None, None) for b in M.BASELINES]
    return sp


def size_neutral(df, guards, log):
    out = {}
    oos_all = {}
    for target in S.TARGETS:
        emb = S.EMBARGO[target]
        oos, models, skipped = M.walk_forward(df, target, sn_specs(), S.WF_TEST[target], emb, guards, keep_models=True)
        if not len(oos):
            out[target] = {"skipped": skipped}
            continue
        labels = [s[0] for s in sn_specs()]
        mt = {l: G.metrics(oos, f"p_{l}", target) for l in labels}
        comp = {}
        for l in labels:
            if l in ("size",):
                continue
            comp[f"{l}_vs_size"] = G.bootstrap_vs(oos, f"p_{l}", "p_size", target, n=S.BOOT if l == S.PRIMARY_LABEL else 1000)
        for b in ("momentum", "quality", "random"):
            comp[f"sn_hgb_B_vs_{b}"] = G.bootstrap_vs(oos, "p_sn_hgb_B", f"p_{b}", target)
        corr = {l: round(float(oos[[f"p_{l}", "log_mcap"]].corr(method="spearman").iloc[0, 1]), 4) for l in labels if l != "random"}
        out[target] = {"skipped": skipped, "metrics": mt, "comparisons": comp, "score_size_spearman": corr,
                       "train_test": {int(y): {"train": g.train_years.iloc[0], "n_train": int(g.n_train.iloc[0]), "n_test": int(len(g))}
                                      for y, g in oos.groupby("year")},
                       "model_hashes": _hashes(models)}
        oos_all[target] = oos
        log(target, {l: (mt[l]["sn_auc"], mt[l]["wg_p_at_30"]) for l in labels})
    return out, oos_all


def _hashes(models):
    from v3 import model_registry_v3 as MR
    return {f"{y}:{l}": MR.model_hash(m) for (y, l), (m, _) in models.items()}


# ---------------------------------------------------------------- 3 etapas: augimas
def growth_detector(df, guards, log):
    res = {}
    gfe = [f for f in F.GROWTH]
    specs = [("gd_hgb", "hgb", "B", gfe), ("gd_logit", "logit", "B", gfe), ("size", "size", None, None), ("random", "random", None, None)]
    oos_biz, _, sk = M.walk_forward(df, "biz25", specs, S.WF_TEST["y3x36"], 2)
    if len(oos_biz):
        res["business_target"] = {"metrics": {l: G.metrics(oos_biz, f"p_{l}", "biz25") for l in ("gd_hgb", "gd_logit", "size", "random")},
                                  "gd_vs_random": G.bootstrap_vs(oos_biz, "p_gd_hgb", "p_random", "biz25", n=1000), "skipped": sk}
    oos3, _, sk3 = M.walk_forward(df, "y3x36", specs, S.WF_TEST["y3x36"], 3)
    res["stock_target"] = {"metrics": {l: G.metrics(oos3, f"p_{l}", "y3x36") for l in ("gd_hgb", "gd_logit", "size", "random")},
                           "gd_vs_size": G.bootstrap_vs(oos3, "p_gd_hgb", "p_size", "y3x36", n=1000), "skipped": sk3}
    # ar augimo prognozė virsta grąža: geriausias verslo augimo kvintilis → 3× dažnis
    if len(oos_biz):
        j = oos_biz[["cik", "year", "p_gd_hgb"]].merge(df[["cik", "year", "y3x36", "r36", "szq"]], on=["cik", "year"])
        j = j[j.y3x36.notna()]
        j["gq"] = j.groupby(["year", "szq"]).p_gd_hgb.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
        res["growth_to_returns"] = {int(q): {"n": int(len(g)), "y3x36": G.r4(g.y3x36.mean()), "median_r36": G.r4(g.r36.median())}
                                    for q, g in j.groupby("gq")}
    # ablation
    sub = {"pajamos": ["rev_g", "rev_cagr2", "rev_cagr3", "accel", "g0", "g1", "rev_consistency", "rev_g_sector_pct"],
           "pelningumas": ["gp_g", "gm_chg", "opmargin_chg", "ebitda_margin_chg", "fcf_margin_chg"],
           "plėtra": ["asset_g", "rnd_g", "acq_int", "emp_g"]}
    abl = {}
    for name, fs in sub.items():
        rest = [f for f in gfe if f not in fs]
        o1, _, _ = M.walk_forward(df, "biz25", [("x", "hgb", "B", rest)], S.WF_TEST["y3x36"], 2)
        o2, _, _ = M.walk_forward(df, "y3x36", [("x", "hgb", "B", rest)], S.WF_TEST["y3x36"], 3)
        abl[f"be_{name}"] = {"biz_sn_auc": G.r4(G.sn_auc(o1, "p_x", "biz25")) if len(o1) else None,
                             "y3x36_sn_auc": G.r4(G.sn_auc(o2, "p_x", "y3x36")), "y3x36_wg_p30": G.metrics(o2, "p_x", "y3x36")["wg_p_at_30"]}
    res["ablation"] = abl
    log("augimo detektorius – baigta")
    return res, oos3


def survival(dfS, df_priced, guards, log):
    """dfS – visos listinguotos įmonės (su kainomis ir be). Tikslas S2; S1 ir S3 – atskirai."""
    specs = [("fs_hgb", "hgb", "raw", F.SURV_MODEL), ("fs_logit", "logit", "raw", F.SURV_MODEL), ("random", "random", None, None)]
    oos, models, sk = M.walk_forward(dfS, "S2", specs, S.WF_TEST["y3x36"], 3)
    res = {"skipped": sk, "universe": {"rows": int(dfS.S2.notna().sum()), "priced_share": G.r4(dfS[dfS.S2.notna()].priced.mean()),
                                       "S1_rate": G.r4(dfS.S1.mean()), "S2_rate": G.r4(dfS.S2.mean()),
                                       "S3_rate_priced": G.r4(df_priced.S3.mean())}}
    if not len(oos):
        return res, None
    for l in ("fs_hgb", "fs_logit", "random"):
        res[l] = {"S2": G.metrics(oos, f"p_{l}", "S2"), "S1": G.metrics(oos, f"p_{l}", "S1")}
    pr = oos[oos.priced == 1]
    res["fs_hgb_S3_priced"] = G.metrics(pr[pr.S3.notna()], "p_fs_hgb", "S3")
    res["fs_hgb_vs_random_S2"] = G.bootstrap_vs(oos, "p_fs_hgb", "p_random", "S2", n=1000)
    # „saugiausi 30“ kiekvienoje dydžio grupėje: kiek žlugo
    safe = oos.assign(safe=-oos.p_fs_hgb)
    w = G.wg_top(safe, "safe", S.WG_PER_Q)
    res["safest_wg30"] = {"S2_rate": G.r4(w.S2.mean()), "all_S2_rate": G.r4(oos.S2.mean())}
    risky = G.wg_top(oos, "p_fs_hgb", S.WG_PER_Q)
    res["riskiest_wg30"] = {"S2_rate": G.r4(risky.S2.mean())}
    log("finansinis išgyvenimas – baigta")
    return res, oos


def valuation(df, log):
    base = ["log_mcap", "ret12"]
    specs = [("vm_base", "logit", "raw", base), ("vm_plus", "logit", "raw", base + F.VALUATION),
             ("vm_hgb_B", "hgb", "B", F.VALUATION), ("size", "size", None, None)]
    oos, _, sk = M.walk_forward(df, "y3x36", specs, S.WF_TEST["y3x36"], 3)
    res = {"metrics": {l: G.metrics(oos, f"p_{l}", "y3x36") for l in ("vm_base", "vm_plus", "vm_hgb_B", "size")},
           "plus_vs_base": G.bootstrap_vs(oos, "p_vm_plus", "p_vm_base", "y3x36", n=1000),
           "vm_hgb_B_vs_size": G.bootstrap_vs(oos, "p_vm_hgb_B", "p_size", "y3x36", n=1000), "skipped": sk}
    # ar rinka jau įkainojo augimą: 3× dažnis pagal (augimo, vertinimo) tercilius
    d = df[df.y3x36.notna() & df.rev_g.notna() & df.ps.notna()].copy()
    d["gt"] = d.groupby("year").rev_g.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=["lėtas", "vidutinis", "greitas"]))
    d["vt"] = d.groupby("year").ps.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=["pigus", "vidutinis", "brangus"]))
    res["growth_x_valuation"] = {f"{a}|{b}": {"n": int(len(g)), "y3x36": G.r4(g.y3x36.mean()), "median_r36": G.r4(g.r36.median())}
                                 for (a, b), g in d.groupby(["gt", "vt"], observed=True)}
    log("vertinimas – baigta")
    return res, oos


def ownership(df, ins_audit, log):
    cov = df.ins_has_filings.mean() if "ins_has_filings" in df else None
    res = {"insider_audit": ins_audit, "rows_with_insider_filings_12m": G.r4(cov),
           "rows_with_open_market_buy_12m": G.r4((df.ins_buyers12 > 0).mean()) if "ins_buyers12" in df else None,
           "eq_issue_coverage": G.r4(df.eq_issue_mcap.notna().mean()), "employees_coverage": G.r4(df.emp_g.notna().mean())}
    feats_no = [f for f in F.NON_SIZE if f not in F.OWNERSHIP]
    specs = [("with", "hgb", "B", F.NON_SIZE), ("without", "hgb", "B", feats_no)]
    oos, _, _ = M.walk_forward(df, "y3x36", specs, S.WF_TEST["y3x36"], 3)
    res["increment"] = G.bootstrap_vs(oos, "p_with", "p_without", "y3x36", n=1000)
    res["univariate"] = {}
    for f in F.OWNERSHIP:
        o = df[df.y3x36.notna() & df.year.isin(S.WF_TEST["y3x36"])]
        res["univariate"][f] = {"sn_auc": G.r4(G.sn_auc(o.assign(x=o[f].fillna(-1)), "x", "y3x36")), "coverage": G.r4(o[f].notna().mean())}
    log("nuosavybė – baigta")
    return res


# ---------------------------------------------------------------- požymių analizė
def feature_analysis(df, log):
    o = df[df.y3x36.notna() & df.year.isin(S.WF_TEST["y3x36"])].copy()
    o["zero"] = 0.0
    uni, pv = {}, {}
    for f in F.ALL:
        x = o.assign(x=o[f].astype(float))
        x = x[x.x.notna()]
        if len(x) < 500:
            continue
        a = G.sn_auc(x, "x", "y3x36")
        bs = G.bootstrap_vs(x, "x", "zero", "y3x36", n=300)
        p1 = bs["sn_auc_diff"]["p_one_sided"] if bs["sn_auc_diff"] else None
        p2 = min(1.0, 2 * min(p1, 1 - p1)) if p1 is not None else None
        uni[f] = {"group": next(g for g, fs in F.GROUPS.items() if f in fs), "auc": G.r4(G.auc(x.y3x36, x.x)), "sn_auc": G.r4(a),
                  "size_spearman": G.r4(x[[f, "log_mcap"]].corr(method="spearman").iloc[0, 1]), "missing": G.r4(o[f].isna().mean()),
                  "p_two_sided": G.r4(p2)}
        pv[f] = p2
    h = G.holm(pv)
    for f in uni:
        uni[f]["holm_significant"] = h.get(f, {}).get("significant", False)
    # ablation: pirminis modelis be kiekvienos grupės
    abl = {}
    for g in [k for k in F.GROUPS if k != "size"]:
        feats = [f for f in F.NON_SIZE if f not in F.GROUPS[g]]
        oo, _, _ = M.walk_forward(df, "y3x36", [("x", "hgb", "B", feats)], S.WF_TEST["y3x36"], 3)
        m = G.metrics(oo, "p_x", "y3x36")
        abl[f"be_{g}"] = {"sn_auc": m["sn_auc"], "wg_p_at_30": m["wg_p_at_30"], "auc": m["auc"]}
    # multikolinearumas (mokymo laikotarpis)
    tr = df[df.year <= 2016]
    c = tr[F.ALL].astype(float).corr(method="spearman")
    pairs = [(a, b, round(float(c.loc[a, b]), 3)) for i, a in enumerate(F.ALL) for b in F.ALL[i + 1:] if abs(c.loc[a, b]) >= 0.8]
    log("požymių analizė – baigta")
    return {"univariate": uni, "ablation_groups": abl, "collinear_pairs": pairs}


def permutation(oos_models, df, log, years=None):
    """Pirminio modelio permutacinė svarba (SN_AUC kritimas) paskutiniais testo metais."""
    from v4.models_v4 import design
    years = years or S.WF_TEST["y3x36"]
    res = {}
    rng = np.random.default_rng(S.SEED)
    y = max(years)
    key = (y, "sn_hgb_B")
    if key not in oos_models:
        return res
    m, info = oos_models[key]
    tr = M.train_rows(df, "y3x36", y, 3)
    te = df[(df.year == y) & df.y3x36.notna()]
    _, Xb, _ = design(tr, te, "B", F.NON_SIZE)
    base = G.sn_auc(te.assign(p=m.predict_proba(Xb)[:, 1]), "p", "y3x36")
    for f in F.NON_SIZE:
        c = f + "__b"
        Xp = Xb.copy()
        Xp[c] = rng.permutation(Xp[c].values)
        if c + "_na" in Xp:
            Xp[c + "_na"] = Xp[c + "_na"].values[rng.permutation(len(Xp))]
        res[f] = G.r4(base - G.sn_auc(te.assign(p=m.predict_proba(Xp)[:, 1]), "p", "y3x36"))
    return dict(sorted(res.items(), key=lambda kv: -(kv[1] or 0)))


# ---------------------------------------------------------------- 5 etapas: kombinuotas ir rizikos koreguotas
def stack(df, dfS, log):
    """Kombinuotas: logit ant submodelių balų (GD, FS rizika, VM, momentum kvintilyje). Svoriai iš mokymo duomenų
    (submodelių prognozės mokymo eilutėms – „palik vienus metus“), testas – nematyti metai."""
    from sklearn.linear_model import LogisticRegression
    parts = []
    for y in S.WF_TEST["y3x36"]:
        tr = M.train_rows(df, "y3x36", y, 3)
        te = df[(df.year == y) & df.y3x36.notna()]
        if tr.y3x36.sum() < 20:
            continue
        trS = dfS[dfS.S2.notna() & (dfS.year <= y - 3) & (dfS.year != S.HOLDOUT_YEAR_V2)]

        def sub_scores(train, trainS, target_rows):
            gd, _, _ = M.fit_predict(train, target_rows, "hgb", "B", F.GROWTH, "y3x36")
            vm, _, _ = M.fit_predict(train, target_rows, "hgb", "B", F.VALUATION, "y3x36")
            fs, _, _ = M.fit_predict(trainS, target_rows, "hgb", "raw", F.SURV_MODEL, "S2")
            z = target_rows[["year", "szq"]].copy()
            z["gd"], z["vm"], z["fs"] = gd, vm, fs
            out = pd.DataFrame({"gd": z.groupby(["year", "szq"]).gd.rank(pct=True), "vm": z.groupby(["year", "szq"]).vm.rank(pct=True),
                                "fs": z.groupby(["year", "szq"]).fs.rank(pct=True),
                                "mom": target_rows.groupby(["year", "szq"]).ret12.rank(pct=True).fillna(0.5)}, index=target_rows.index)
            return out
        oof = []
        for v in sorted(tr.year.unique()):
            a, b = tr[tr.year != v], tr[tr.year == v]
            aS = trS[trS.year != v]
            if a.y3x36.sum() < 20 or aS.S2.sum() < 10:
                continue
            oof.append(sub_scores(a, aS, b).assign(y=b.y3x36.values))
        if not oof:
            continue
        O = pd.concat(oof)
        lr = LogisticRegression(C=1.0, max_iter=2000).fit(O[["gd", "vm", "fs", "mom"]].values, O.y.astype(int).values)
        T = sub_scores(tr, trS, te)
        p = te[["cik", "tic", "year", "t", "szq", "szbin", "mcap", "log_mcap", "y3x36", "r36", "dollar_vol_d", "ret12"]].copy()
        p["p_stack"] = lr.predict_proba(T[["gd", "vm", "fs", "mom"]].values)[:, 1]
        p["w_gd"], p["w_vm"], p["w_fs"], p["w_mom"] = lr.coef_[0]
        parts.append(p)
    if not parts:
        return None, None
    o = pd.concat(parts)
    res = {"metrics": G.metrics(o, "p_stack", "y3x36"),
           "weights_by_year": {int(y): {k: G.r4(g[f"w_{k}"].iloc[0]) for k in ("gd", "vm", "fs", "mom")} for y, g in o.groupby("year")}}
    log("kombinuotas – baigta")
    return res, o


def _util(g):
    return float(((g.r36 >= 3).astype(int) - (g.r36 <= S.SEVERE_LOSS).astype(int)).mean())


def choose_lambda(df, dfS, last):
    """Vidinis walk-forward mokymo duomenyse: v ∈ {last, last−1}, modeliai iš kohortų ≤ v − 3. ((λs, λv) arba None, info)."""
    folds = []
    for v in (last, last - 1):
        tr = M.train_rows(df, "y3x36", v, 3)
        trS = dfS[dfS.S2.notna() & (dfS.year <= v - 3) & (dfS.year != S.HOLDOUT_YEAR_V2)]
        va = df[(df.year == v) & df.y3x36.notna()]
        if tr.y3x36.sum() < 20 or trS.S2.sum() < 10 or not len(va):
            continue
        up, _, _ = M.fit_predict(tr, va, "hgb", "B", F.NON_SIZE, "y3x36")
        fs, _, _ = M.fit_predict(trS, va, "hgb", "raw", F.SURV_MODEL, "S2")
        z = va.assign(up=up, fs=fs)
        z["up_p"], z["fs_p"] = pct_in_q(z, "up"), pct_in_q(z, "fs")
        z["vol_p"] = pct_in_q(z, "vol12").fillna(0.5)
        folds.append(z)
    if not folds:
        return None, {"status": "nevertinama – nėra vidinio fold'o su pakankamai mokymo duomenų"}
    best, best_u = None, None
    for ls in S.LAMBDAS:
        for lv in S.LAMBDAS:
            u = float(np.mean([_util(G.wg_top(z.assign(s=z.up_p - ls * z.fs_p - lv * z.vol_p), "s", S.WG_PER_Q)) for z in folds]))
            if best_u is None or u > best_u + 1e-12:
                best, best_u = (ls, lv), u
    return best, {"lambda_survival": best[0], "lambda_vol": best[1], "inner_utility": G.r4(best_u), "inner_folds": len(folds),
                  "inner_years": [int(z.year.iloc[0]) for z in folds]}


def risk_adjusted(df, dfS, oos_primary, oos_fs, log):
    """λ parinkimas tik iš mokymo duomenų (vidinis walk-forward), tada taikymas testo metams."""
    chosen, out = {}, []
    fs_map = oos_fs.set_index(["cik", "year"]).p_fs_hgb if oos_fs is not None and len(oos_fs) else None
    for y in S.WF_TEST["y3x36"]:
        best, info = choose_lambda(df, dfS, y - 3)
        chosen[int(y)] = info
        if best is None:
            continue
        te = oos_primary[oos_primary.year == y].copy()
        if fs_map is None:
            continue
        te["fs"] = [fs_map.get((c, y), np.nan) for c in te.cik]
        te["up_p"], te["fs_p"] = pct_in_q(te, "p_sn_hgb_B"), pct_in_q(te, "fs").fillna(0.5)
        te["vol_p"] = pct_in_q(te, "vol12").fillna(0.5)
        te["p_riskadj"] = te.up_p - best[0] * te.fs_p - best[1] * te.vol_p
        out.append(te)
    if not out:
        return {"chosen": chosen}, None
    o = pd.concat(out)
    ev = {}
    for col in ("p_riskadj", "p_sn_hgb_B", "p_size", "p_momentum", "p_random"):
        w = G.wg_top(o, col, S.WG_PER_Q)
        ev[col] = {"utility": G.r4(_util(w)), "hit_3x": G.r4((w.r36 >= 3).mean()), "severe_loss": G.r4((w.r36 <= S.SEVERE_LOSS).mean()),
                   "median_r36": G.r4(w.r36.median()), "mean_r36": G.r4(w.r36.mean())}
    log("rizikos koreguotas – baigta")
    return {"chosen": chosen, "evaluation_years": sorted(int(y) for y in o.year.unique()), "wg30": ev,
            "metrics": G.metrics(o, "p_riskadj", "y3x36")}, o
