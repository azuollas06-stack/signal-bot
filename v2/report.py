"""Automatiškai generuojamos ataskaitos iš v2_out/results.json (skaičiai – tik iš paleidimo, ranka neįrašomi)."""
import json
import os

from . import settings as S

KN = {"gbm": "GBM (dabartinis)", "logit": "Logistinė regresija", "size": "Tik kapitalizacija (mažiausios)", "random": "Atsitiktinė atranka"}


def pct(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f} %".replace(".", ",")


def num(x, d=3):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


def ci(c):
    return "–" if not c else f"{pct(c[0])}–{pct(c[1])}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def plots(res, outdir="docs/v2"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(outdir, exist_ok=True)
    files = []
    cal = ((res.get("walk_forward") or {}).get("calibration") or {}).get("per_year") or {}
    yrs = [y for y, v in cal.items() if v.get("available")]
    if yrs:
        fig, ax = plt.subplots(figsize=(6, 6))
        ax.plot([0, 0.3], [0, 0.3], color="#999", lw=1, ls="--", label="Ideali kalibracija")
        for y in yrs:
            rel = cal[y]["reliability"]
            ax.plot([b["pred"] for b in rel], [b["obs"] for b in rel], marker="o", lw=1.5, label=f"{y} (BSS {num(cal[y]['bss'], 2)})")
        ax.set_xlabel("Prognozuota tikimybė (Platt, tik iš ankstesnių metų)")
        ax.set_ylabel("Faktinis 3× dažnis")
        ax.set_title("Patikimumo diagrama: GBM, walk-forward su embargo")
        ax.legend(fontsize=8)
        fig.tight_layout()
        p = os.path.join(outdir, "reliability_walk_forward.png")
        fig.savefig(p, dpi=130)
        plt.close(fig)
        files.append(p)
    m = (res.get("walk_forward") or {}).get("metrics") or {}
    if m:
        fig, ax = plt.subplots(figsize=(7, 4))
        years = sorted({int(y) for k in m for y in m[k]["per_year"]})
        w = 0.2
        for i, k in enumerate(("gbm", "logit", "size", "random")):
            vals = [m[k]["per_year"].get(str(y), m[k]["per_year"].get(y, {})).get("p_at_30") or 0 for y in years]
            ax.bar([x + i * w for x in range(len(years))], vals, w, label=KN[k])
        ax.set_xticks([x + 1.5 * w for x in range(len(years))], [str(y) for y in years])
        ax.set_ylabel("Top 30 dalis, pakilusi 3× per 3 m.")
        ax.set_title("Precision@30 pagal kohortą (embargo walk-forward)")
        ax.legend(fontsize=8)
        fig.tight_layout()
        p = os.path.join(outdir, "p_at_30_by_year.png")
        fig.savefig(p, dpi=130)
        plt.close(fig)
        files.append(p)
    return files


def data_quality_md(res):
    q = res.get("data_quality") or {}
    u = q.get("universe") or {}
    L = ["# INVESTAI V2 – DUOMENŲ KOKYBĖ", "",
         f"Automatiškai sugeneruota iš paleidimo ({res.get('finished')}). Duomenų versija `{res.get('data_version')}`, konfigūracija `{res.get('config_hash')}`.", "",
         "## 1. Šaltiniai ir versijos", ""]
    man = res.get("manifest") or {}
    L.append(table(["Šaltinis", "Dydis", "SHA-256", "Last-Modified / laikas"],
                   [[k, f"{v.get('bytes', '–'):,}".replace(",", " ") if isinstance(v.get("bytes"), int) else v.get("tickers_received", "–"),
                     f"`{str(v.get('sha256'))[:16]}`", v.get("last_modified") or v.get("downloaded_at")] for k, v in man.items()]))
    L += ["", "## 2. Istorinė visata (SEC Submissions)", ""]
    L.append(table(["Rodiklis", "Reikšmė"], [
        ["CIK, kada nors listinguotos nacionalinėje biržoje ir aktualios 2012–2022", u.get("ever_exchange_listed_ciks")],
        ["Su XBRL finansinėmis ataskaitomis", u.get("with_xbrl_facts")], ["Su SIC sektoriumi", u.get("with_sic")],
        ["Su dabartiniu tickeriu", u.get("with_ticker")], ["Su Yahoo kainų istorija", u.get("with_prices")],
        ["CIK su keliomis biržoje listinguotomis klasėmis", u.get("multi_class_ciks")], ["Listingo intervalų", u.get("intervals")]]))
    L += ["", "**Dabartinė būsena:** " + ", ".join(f"{k}: {v}" for k, v in (u.get("status_now") or {}).items()),
          "", "**Uždarytų listingo intervalų išėjimo tipai:** " + ", ".join(f"{k}: {v}" for k, v in (u.get("exit_types_closed_intervals") or {}).items()),
          "", "**Listingo pradžios patikimumas:** " + ", ".join(f"{k}: {v}" for k, v in (u.get("start_confidence") or {}).items()),
          "", "**Listingo pabaigos patikimumas:** " + ", ".join(f"{k}: {v}" for k, v in (u.get("end_confidence") or {}).items()), ""]
    ls = q.get("listing_start_vs_first_price")
    if ls:
        L.append(f"**Listingo pradžios patikra** (8-A12B data po 2012 m. vs pirmasis Yahoo kainos mėnuo, n = {ls['n']}): "
                 f"per 92 d. – {pct(ls['within_92d'])}, per 365 d. – {pct(ls['within_365d'])}, mediana {ls['median_abs_days']:.0f} d.")
    L.append(f"\nKainų istorija prasideda > 2 m. po listingo pradžios (galimas tickerio pasikeitimas / trūkstama istorija): {q.get('price_history_starts_2y_after_listing')} CIK.")
    L += ["", "## 3. Kohortų eilutės pagal metus", ""]
    pp = q.get("per_year_pipeline") or {}
    py = q.get("per_year_rows") or {}
    rows = []
    for y in sorted(pp, key=int):
        d, rr = pp[y], py.get(y) or py.get(str(y)) or {}
        rows.append([y, d["listed_pit"], d["no_facts"], d["no_price"], d["price_starts_after_t"], d["no_features"], d["filtered_small_or_penny"],
                     d["priced_rows"], d["unpriced_rows"], d["label"]["complete"], d["label"]["exit_in_window"], d["label"]["incomplete_window"],
                     rr.get("pos", "–"), pct(rr.get("base")), pct(rr.get("in_old_universe"))])
    L.append(table(["Metai", "Biržoje (PIT)", "Be XBRL", "Be kainos", "Kaina vėliau", "Be požymių", "Atmesta < 30 mln./< 1 $", "Eilutės su kaina",
                    "Be kainų (jautrumui)", "Tikslas pilnas", "Išėjo per langą", "Langas nepasibaigęs", "3× (n)", "3× dažnis", "Senojoje visatoje"], rows))
    r = q.get("rows") or {}
    L += ["", f"Iš viso eilučių su kainomis: **{r.get('priced_rows')}**, su pilnu tikslu: **{r.get('labeled_rows')}**, unikalių CIK: **{r.get('unique_ciks')}**, "
          f"teigiamų: **{r.get('positives_3x')}**, neigiamų: **{r.get('negatives')}**, pasikartojančių (CIK, t): **{r.get('duplicates_cik_t')}**. "
          f"Eilutės be kainų (tik jautrumo analizei): **{r.get('unpriced_rows')}**.", "", "## 4. Praleistos reikšmės", ""]
    L.append(table(["Požymis", "Trūksta"], [[k, f"{v} %".replace(".", ",")] for k, v in (q.get("missing_pct") or {}).items()]))
    L += ["", "## 5. Pasiskirstymas", "", "**Pagal kapitalizaciją (eilutės su pilnu tikslu):**", ""]
    L.append(table(["Dydis", "n", "3× dažnis"], [[k, v["n"], pct(v["rate_3x"])] for k, v in (q.get("mcap_buckets") or {}).items()]))
    L += ["", "**Pagal sektorių (SIC padalinys):**", ""]
    L.append(table(["Sektorius", "n", "3× dažnis"], [[k, v["n"], pct(v["rate_3x"])] for k, v in sorted((q.get("sectors") or {}).items(), key=lambda x: -x[1]["n"])]))
    om = q.get("old_mcap_understatement_adj_over_close") or {}
    if om:
        L += ["", "## 6. Kainų korekcija", "",
              "Senoji versija kapitalizacijai naudojo dividendais pakoreguotą kainą. Santykis adjclose / close data t (1,0 = be iškraipymo):", ""]
        L.append(table(["Metai", "Mediana", "10-asis procentilis", "n"], [[y, num(v["median"]), num(v["p10"]), v["n"]] for y, v in om.items()]))
    qf = q.get("quarterly_feasibility") or {}
    if qf:
        L += ["", "## 7. Ar verta pereiti prie ketvirtinių pjūvių", "",
              "Kiekvienam ketvirčio galui: kokia dalis biržoje esančių įmonių turi šviežius (≤ 135 d.) TTM ir ketvirčio duomenis.", ""]
        L.append(table(["Data", "Įmonių", "Šviežias TTM", "Šviežias ketvirtis", "Duomenų amžiaus mediana, d."],
                       [[k, v["listed_with_facts"], pct(v["fresh_ttm_rev_share"]), pct(v["fresh_quarter_share"]), v["median_data_age_days"]] for k, v in qf.items()]))
    L += ["", "## 8. Apsaugos testai", ""]
    L.append(table(["Testas", "Rezultatas", "Detalės"], [[x["name"], "✅" if x["ok"] else "❌", f"`{json.dumps(x['detail'], ensure_ascii=False, default=str)[:160]}`"] for x in res.get("guards") or []]))
    return "\n".join(L) + "\n"


def _mrow(name, m):
    return [name, num(m.get("auc")), num(m.get("pr_auc")), num(m.get("size_neutral_auc")), pct(m.get("p_at_10")), f"{pct(m.get('p_at_30'))} ({ci(m.get('p_at_30_ci95'))})",
            pct(m.get("top10pct_precision")), pct(m.get("top10pct_recall")), pct((m.get("top30_outcomes") or {}).get("max5x_3y")),
            pct((m.get("top30_outcomes") or {}).get("max10x_3y")), num((m.get("top30_outcomes") or {}).get("median_r3"), 2)]


HEAD = ["Modelis", "AUC", "PR-AUC", "AUC dydžio viduje", "P@10", "P@30 (95 % PI)", "Top 10 %", "Recall top 10 %", "Top30 ≥5× (maks., 3 m.)", "Top30 ≥10× (maks., 3 m.)", "Top30 mediana r3"]


def validation_md(res):
    W = res.get("walk_forward") or {}
    m = W.get("metrics") or {}
    L = ["# INVESTAI V2 – VALIDAVIMO REZULTATAI", "",
         f"Automatiškai sugeneruota ({res.get('finished')}). Duomenų versija `{res.get('data_version')}`, konfigūracija `{res.get('config_hash')}`, "
         f"Git `{(res.get('env') or {}).get('git_sha')}`.", "",
         "## 1. Walk-forward su 3 m. embargo (testas 2017–2021)", "",
         "Kiekvieniems testo metams Y mokoma tik iš kohortų t ≤ Y−3 (jų 36 mėn. rezultatas pasibaigęs iki Y-12-31).", ""]
    tt = W.get("train_test") or {}
    L.append(table(["Testo kohorta", "Mokymo kohortos", "Mokymo eilučių", "Testo eilučių"], [[y, v["train_years"], v["n_train"], v["n_test"]] for y, v in tt.items()]))
    L += ["", table(HEAD, [_mrow(KN[k], m[k]) for k in ("gbm", "logit", "size", "random") if k in m]), ""]
    rb = W.get("random_baseline") or {}
    L.append(f"Atsitiktinės atrankos P@30 pasiskirstymas ({rb.get('draws')} kartų): vidurkis {pct(rb.get('p_at_30_mean'))}, 95 % intervalas {pct(rb.get('p_at_30_p2_5'))}–{pct(rb.get('p_at_30_p97_5'))}.")
    for a in ("gbm", "logit"):
        b = W.get(f"bootstrap_{a}_vs_size") or {}
        L.append(f"\n**{KN[a]} − tik kapitalizacija:** AUC skirtumas {num(b.get('auc_diff_mean'))} (95 % {num((b.get('auc_diff_ci95') or [None])[0])}…{num((b.get('auc_diff_ci95') or [None, None])[1])}), "
                 f"P@30 skirtumas {pct(b.get('p30_diff_mean'))} (95 % {pct((b.get('p30_diff_ci95') or [None])[0])}…{pct((b.get('p30_diff_ci95') or [None, None])[1])}). "
                 "Pastaba: bootstrap metų viduje neįvertina bendrų metų šokų – intervalai per siauri.")
    L += ["", "### Pagal metus", ""]
    rows = []
    for y in sorted({int(y) for k in m for y in m[k]["per_year"]}):
        g = lambda k, x: (m[k]["per_year"].get(y) or m[k]["per_year"].get(str(y)) or {}).get(x)
        rows.append([y, pct(g("gbm", "base")), num(g("gbm", "auc")), num(g("logit", "auc")), num(g("size", "auc")),
                     pct(g("gbm", "p_at_30")), pct(g("logit", "p_at_30")), pct(g("size", "p_at_30")), pct(g("random", "p_at_30"))])
    L.append(table(["Metai", "Bazė", "AUC GBM", "AUC Logit", "AUC dydis", "P@30 GBM", "P@30 Logit", "P@30 dydis", "P@30 atsitikt."], rows))
    bm = W.get("benchmarks") or {}
    L += ["", "### Portfelio palyginimas (vienodi svoriai, laikoma 3 m., be kaštų)", ""]
    rows = [[y, num(v.get("top30_gbm_mean_r3"), 2), num(v.get("top30_logit_mean_r3"), 2), num(v.get("top30_size_mean_r3"), 2), num(v.get("top30_random_mean_r3"), 2),
             num(v.get("ew_universe_mean_r3"), 2), num(v.get("IWM_r3"), 2), num(v.get("SPY_r3"), 2)] for y, v in bm.items()]
    L.append(table(["Kohorta", "Top30 GBM", "Top30 Logit", "Top30 dydis", "Top30 atsitikt.", "Visos akcijos (EW)", "IWM", "SPY"], rows))
    L += ["", "Skaičiai – vidutinis grąžos daugiklis po 3 m. (1,00 = 0 %). Top 30 – kiekvienų metų 30 didžiausių balų.", "",
          "## 2. Nutekėjimo diagnostika", ""]
    co = W.get("company_overlap") or {}
    L.append(table(["Testas", "Testo įmonių mokyme", "3× buvo 3× mokyme", "Ne 3× buvo 3× mokyme", "Vėliausia mokymo lango pabaiga"],
                   [[y, pct(v["test_in_train_share"]), pct(v["pos_were_pos_in_train"]), pct(v["neg_were_pos_in_train"]), v["max_train_label_end"]] for y, v in co.items()]))
    gp = W.get("group_purged_gbm") or {}
    os_ = W.get("old_splits_on_v2_data_gbm") or {}
    ou = W.get("embargo_on_old_universe_subset_gbm") or {}
    L += ["", table(["Variantas (GBM)", "AUC", "P@30", "n"], [
        ["v2: embargo, istorinė visata (pagrindinis)", num((m.get("gbm") or {}).get("auc")), pct((m.get("gbm") or {}).get("p_at_30")), (m.get("gbm") or {}).get("n")],
        ["v2 + be testo įmonių mokyme (group-purged)", num(gp.get("auc")), pct(gp.get("p_at_30")), gp.get("n")],
        ["Senieji padalijimai (be embargo) su v2 duomenimis", num(os_.get("auc")), pct(os_.get("p_at_30")), os_.get("n")],
        ["v2 embargo, tik senosios visatos įmonės", num(ou.get("auc")), pct(ou.get("p_at_30")), ou.get("n")],
        ["Senoji versija (auditas)", "0,643–0,654", "17,3–21,3 %", 9581]]), ""]
    for lab, key in (("GBM", "calibration"), ("Logistinė regresija", "calibration_logit")):
        c = W.get(key) or {}
        L += [f"## 3. Kalibracija – {lab}", "", c.get("rule", ""), ""]
        L.append(table(["Testas", "Kalibracijos kohortos", "Ankstesnė bazė", "Testo bazė", "Vid. prognozė", "Brier", "Brier (bazė)", "BSS", "Nuolydis"],
                       [[y, ",".join(map(str, v.get("calibration_years", []))) or "–", pct(v.get("prior_base_rate")), pct(v.get("test_base_rate")),
                         pct(v.get("mean_pred")), num(v.get("brier"), 4), num(v.get("brier_base"), 4), num(v.get("bss")), num(v.get("slope"), 2)]
                        if v.get("available") else [y, "nėra ankstesnių OOS duomenų", "–", "–", "–", "–", "–", "–", "–"] for y, v in (c.get("per_year") or {}).items()]))
        L += ["", f"**Ar rodyti tikimybes: {'TAIP' if c.get('show_probabilities') else 'NE – rodomas reitingo balas'}**", ""]
    L += ["![Patikimumo diagrama](docs/v2/reliability_walk_forward.png)", "", "![P@30 pagal metus](docs/v2/p_at_30_by_year.png)", "",
          "## 4. Jautrumo analizė: biržoje buvusios įmonės be kainų istorijos", "",
          "Šių įmonių grąžos NEŽINOMOS. Kapitalizacijai naudojama viešoji akcijų dalis (dei:EntityPublicFloat – apatinė riba), kainos požymiai – trūkstami. "
          "Scenarijai nėra faktai – tai ribos.", ""]
    se = W.get("sensitivity") or {}
    L.append(table(["Metai", "Su kaina", "Be kainos", "Be kainos dalis", "Iš jų išėjo per 3 m.", "Išėjimo tipai"],
                   [[y, v["priced"], v["unpriced"], pct(v["unpriced_share"]), v["exit_in_window"], ", ".join(f"{a}: {b}" for a, b in v["by_exit"].items())]
                    for y, v in (se.get("rows_unpriced_eligible") or {}).items()]))
    sc = se.get("scenarios") or {}
    if sc:
        L += ["", table(["Scenarijus", "AUC", "P@30", "Be kainos įmonių top 30"], [
            ["Pagrindinis (tik su kainomis)", num(sc["main_priced_only"]["auc"]), pct(sc["main_priced_only"]["p_at_30"]), "–"],
            ["S1: visų be kainos y = 0", num(sc["S1_all_unpriced_y0"]["auc"]), pct(sc["S1_all_unpriced_y0"]["p_at_30"]), pct(sc["S1_all_unpriced_y0"]["unpriced_share_in_top30"])],
            ["S2: bazinis dažnis (išėjusių y = 0)", f"{num(sc['S2_base_rate']['auc'])} ({num(sc['S2_base_rate']['auc_range'][0])}…{num(sc['S2_base_rate']['auc_range'][1])})",
             pct(sc["S2_base_rate"]["p_at_30"]), pct(sc["S2_base_rate"]["unpriced_share_in_top30"])],
            ["S3: optimistinis modeliui", num(sc["S3_optimistic"]["auc"]), pct(sc["S3_optimistic"]["p_at_30"]), pct(sc["S3_optimistic"]["unpriced_share_in_top30"])]])]
    H = res.get("holdout")
    L += ["", "## 5. 2022 m. nepriklausomas holdout", ""]
    if not H:
        L.append("Šiame paleidime holdout nevykdytas (V2_HOLDOUT=0).")
    else:
        L.append(f"Protokolas `v2/holdout_protocol.json` (SHA `{H.get('protocol_sha')}`), užregistruotas Git'e prieš paleidimą.")
        d = H.get("decision") or {}
        yn = lambda v: "✅ taip" if v else "❌ ne"
        L += ["", "**Iš anksto užregistruotos sprendimo taisyklės (pagrindinis variantas):**", "", table(["Kriterijus", "Rezultatas"], [
            ["GBM AUC > dydžio AUC (bootstrap 95 % PI > 0)", yn(d.get("auc_beats_size_with_ci"))],
            ["GBM AUC dydžio kvintilių viduje ≥ 0,55", yn(d.get("size_neutral_auc_ge_055"))],
            ["GBM P@30 > atsitiktinės atrankos 97,5 procentilio", yn(d.get("p30_beats_random_97_5"))],
            ["**Modelis prideda vertės virš dydžio efekto**", f"**{yn(d.get('model_adds_value_beyond_size'))}**"],
            ["Rodyti tikimybes (BSS > 0 holdout ir walk-forward)", yn(d.get("show_probabilities"))]])]
        for name, title in (("primary", "Pagrindinis: mokymas kohortomis ≤ 2019"), ("strict", "Griežtas: mokymas kohortomis ≤ 2016")):
            h = H.get(name) or {}
            if not h or h.get("available") is False:
                continue
            hm = h["metrics"]
            L += ["", f"### {title} (mokymas {h['train_years']}, testas 2022-12-31 → 2025-12-31)", "", table(HEAD, [_mrow(KN[k], hm[k]) for k in ("gbm", "logit", "size", "random")])]
            rb = h.get("random_baseline") or {}
            L.append(f"\nAtsitiktinės atrankos P@30: {pct(rb.get('p_at_30_mean'))} (95 % {pct(rb.get('p_at_30_p2_5'))}–{pct(rb.get('p_at_30_p97_5'))}). "
                     "5 m. rodikliai negalimi (2027 m.), todėl 5× ir 10× – kaip maksimumas per 3 m.")
            b = (h.get("benchmarks") or {}).get(S.HOLDOUT_YEAR) or (h.get("benchmarks") or {}).get(str(S.HOLDOUT_YEAR)) or {}
            L.append(f"\nPortfelis (3 m. grąžos daugiklis): Top30 GBM {num(b.get('top30_gbm_mean_r3'), 2)}, Logit {num(b.get('top30_logit_mean_r3'), 2)}, "
                     f"dydis {num(b.get('top30_size_mean_r3'), 2)}, atsitikt. {num(b.get('top30_random_mean_r3'), 2)}, visos akcijos EW {num(b.get('ew_universe_mean_r3'), 2)}, "
                     f"IWM {num(b.get('IWM_r3'), 2)}, SPY {num(b.get('SPY_r3'), 2)}.")
            for grp, gl in (("by_mcap", "Pagal kapitalizaciją"), ("by_sector", "Pagal sektorių")):
                g = (h.get(grp) or {}).get("gbm") or {}
                gs = (h.get(grp) or {}).get("size") or {}
                if g:
                    L += ["", f"**{gl} (GBM):**", "", table(["Grupė", "n", "3× (n)", "Bazė", "AUC GBM", "AUC dydis", "Top30 GBM 3×"],
                                                          [[k, v["n"], v["pos"], pct(v["base"]), num(v["auc"]), num((gs.get(k) or {}).get("auc")), pct(v["top30_hit_rate"])] for k, v in g.items()])]
            if h.get("calibration"):
                c = h["calibration"]["per_year"].get(S.HOLDOUT_YEAR) or h["calibration"]["per_year"].get(str(S.HOLDOUT_YEAR)) or {}
                if c.get("available"):
                    L.append(f"\nKalibracija (Platt iš 2015–2019 OOS): Brier {num(c['brier'], 4)} vs bazė {num(c['brier_base'], 4)}, BSS {num(c['bss'])}, vid. prognozė {pct(c['mean_pred'])}, faktinis {pct(c['test_base_rate'])}.")
            if h.get("bootstrap_gbm_vs_size"):
                b = h["bootstrap_gbm_vs_size"]
                L.append(f"\nGBM − dydis: AUC {num(b['auc_diff_mean'])} (95 % {num(b['auc_diff_ci95'][0])}…{num(b['auc_diff_ci95'][1])}), P@30 {pct(b['p30_diff_mean'])} (95 % {pct(b['p30_diff_ci95'][0])}…{pct(b['p30_diff_ci95'][1])}).")
            se = (h.get("sensitivity") or {}).get("scenarios") or {}
            if se:
                L.append(f"\nJautrumas (be kainų įmonės): S1 AUC {num(se['S1_all_unpriced_y0']['auc'])} / P@30 {pct(se['S1_all_unpriced_y0']['p_at_30'])}; "
                         f"S2 AUC {num(se['S2_base_rate']['auc'])} / P@30 {pct(se['S2_base_rate']['p_at_30'])}; S3 AUC {num(se['S3_optimistic']['auc'])} / P@30 {pct(se['S3_optimistic']['p_at_30'])}.")
    return "\n".join(L) + "\n"


def write_all(res):
    try:
        plots(res)
    except Exception as e:
        print("grafikų klaida:", e)
    with open("INVESTAI_V2_DATA_QUALITY.md", "w") as fh:
        fh.write(data_quality_md(res))
    with open("INVESTAI_V2_VALIDATION_RESULTS.md", "w") as fh:
        fh.write(validation_md(res))
