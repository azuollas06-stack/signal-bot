"""Multibagger radaras: savaitinis paleidimas.

  python mb_run.py            – duomenys, istorinis testas, dabartiniai kandidatai, užšifruotas failas svetainei
  python mb_run.py --no-backtest

Rezultatas: public/radar.enc.json (užšifruota SITE_PASSWORD) + Telegram suvestinė.
"""
import argparse
import datetime as dt
import gzip
import json
import os
import time

import pandas as pd

import config as C
import mb_data as MD
import mb_score as MS
import mb_model as MM

WORK = os.getenv("MB_WORK", "mb_work")
SNAPSHOTS = [dt.date(y, 12, 31) for y in range(2012, 2022)]


def _fwd(px, t, months):
    """Grąža po N mėn. ir didžiausia grąža per tą laikotarpį (pakoreguotomis kainomis)."""
    idx = px.index
    i = idx.searchsorted(pd.Timestamp(t), side="right") - 1
    if i < 0 or i + months >= len(px):
        return None, None
    p0 = float(px["close"].iloc[i])
    win = px["close"].iloc[i + 1:i + months + 1]
    return float(win.iloc[-1]) / p0, float(win.max()) / p0


def evaluate(facts, prices, uni, spy):
    """Istorinis testas: kiekvienų metų pabaigoje balai → kas nutiko per 3 ir 5 m."""
    rows = []
    for t in SNAPSHOTS:
        n = 0
        for cik, tic, name, ex in uni:
            s, px = facts.get(str(cik)), prices.get(tic)
            if s is None or px is None:
                continue
            try:
                f = MS.features(s, px, t, spy)
            except Exception:
                continue
            if not f or f["price"] < 1 or f["mcap"] < 30e6:
                continue
            v, _, ve = MS.score_value(f)
            g, _, ge = MS.score_growth(f)
            r3, m3 = _fwd(px, t, 36)
            r5, m5 = _fwd(px, t, 60)
            if r3 is None:
                continue
            rows.append(dict(t=t.isoformat(), tic=tic, v=v if ve else None, g=g if ge else None, mcap=f["mcap"],
                             r3=r3, m3=m3, r5=r5, m5=m5, **MM.row_features(f)))
            n += 1
        print(f"  testas {t}: {n} įmonių")
    return pd.DataFrame(rows)


def _rates(df):
    out = {"n": int(len(df))}
    if not len(df):
        return out
    out["x3_3y"] = float((df.r3 >= 3).mean())
    out["x2_3y"] = float((df.r3 >= 2).mean())
    out["lost_half_3y"] = float((df.r3 <= 0.5).mean())
    d5 = df.dropna(subset=["m5"])
    if len(d5):
        out["n5"] = int(len(d5))
        out["max5x_5y"] = float((d5.m5 >= 5).mean())
        out["max10x_5y"] = float((d5.m5 >= 10).mean())
    out["median_r3"] = float(df.r3.median())
    return out


def summarize(df):
    """Bazė vs šakų top grupės → lift ir tikimybės pagal balą."""
    res = {"base": _rates(df), "periods": sorted(df.t.unique().tolist()) if len(df) else []}
    for key, col in (("value", "v"), ("growth", "g")):
        d = df.dropna(subset=[col])
        if not len(d):
            continue
        part = {"eligible": _rates(d)}
        tops = []
        for t, g in d.groupby("t"):
            tops.append(g.sort_values(col, ascending=False).head(30))
        top = pd.concat(tops) if tops else d.iloc[0:0]
        part["top30"] = _rates(top)
        part["buckets"] = {}
        for lo, hi, lab in ((70, 101, "70+"), (50, 70, "50-69"), (30, 50, "30-49"), (0, 30, "0-29")):
            part["buckets"][lab] = _rates(d[(d[col] >= lo) & (d[col] < hi)])
        b = res["base"]
        for k in ("x3_3y", "max10x_5y", "max5x_5y"):
            if b.get(k) and part["top30"].get(k) is not None:
                part.setdefault("lift", {})[k] = part["top30"][k] / b[k]
        res[key] = part
    return res


def current(facts, prices, uni, spy, today, model=None):
    cand = {"value": [], "growth": [], "model": []}
    allrows = []
    for cik, tic, name, ex in uni:
        s, px = facts.get(str(cik)), prices.get(tic)
        if s is None or px is None:
            continue
        try:
            f = MS.features(s, px, today, spy)
        except Exception:
            continue
        if not f:
            continue
        if f["price"] >= 1 and f["mcap"] >= 30e6:
            allrows.append((tic, name, ex, f, px))
        for key, fn in (("value", MS.score_value), ("growth", MS.score_growth)):
            sc, why, ok = fn(f)
            if ok and sc >= 40:
                hist = px["close"].iloc[-60:]
                cand[key].append(dict(
                    ticker=tic, name=name, exchange=ex, score=sc, why=why, mcap=f["mcap"], price=f["price"],
                    rev=f["rev"], rev_g=f["rev_g"], q_growth=f["q_growth"], accel=f["accel"], gm=f["gm"], gm_q=f["gm_q"],
                    roa=f["roa"], fcf_yield=f["fcf_yield"], bm=f["bm"], ebitda_g=f["ebitda_g"], asset_g=f["asset_g"],
                    dilution=f["dilution"], dist_low=f["dist_low"], ret12=f["ret12"], rs12=f.get("rs12"),
                    rnd_int=f["rnd_int"], data_end=f["rev_end"],
                    hist=[float(f"{x:.5g}") for x in hist], hist_start=str(hist.index[0].date())))
    if model and allrows:
        m, med, iso = model
        X, _ = MM.matrix(pd.DataFrame([MM.row_features(f) for _, _, _, f, _ in allrows]), med)
        prob = iso.predict(m.predict_proba(X)[:, 1])
        # v2: tikimybės nekalibruotos (žr. INVESTAI_V2_VALIDATION_RESULTS.md) – rodomas tik reitingo balas (procentilis 0–100)
        raw = m.predict_proba(X)[:, 1]
        pct_rank = pd.Series(raw).rank(pct=True).values
        order = sorted(range(len(allrows)), key=lambda i: -raw[i])[:40]
        for i in order:
            tic, name, ex, f, px = allrows[i]
            why = MS.score_growth(f)[1] + MS.score_value(f)[1]
            why = list(dict.fromkeys(why))[:6] or ["Rodiklių derinys, kuris istoriškai dažniau pirmavo 3× kilimams"]
            hist = px["close"].iloc[-60:]
            cand["model"].append(dict(
                ticker=tic, name=name, exchange=ex, score=int(round(pct_rank[i] * 100)), score_kind="rank_percentile", why=why,
                mcap=f["mcap"], price=f["price"], rev=f["rev"], rev_g=f["rev_g"], q_growth=f["q_growth"], accel=f["accel"],
                gm=f["gm"], gm_q=f["gm_q"], roa=f["roa"], fcf_yield=f["fcf_yield"], bm=f["bm"], ebitda_g=f["ebitda_g"],
                asset_g=f["asset_g"], dilution=f["dilution"], dist_low=f["dist_low"], ret12=f["ret12"], rs12=f.get("rs12"),
                rnd_int=f["rnd_int"], data_end=f["rev_end"],
                hist=[float(f"{x:.5g}") for x in hist], hist_start=str(hist.index[0].date())))
    for k in ("value", "growth"):
        cand[k] = sorted(cand[k], key=lambda a: -a["score"])[:40]
    return cand


def clean(o):
    """NaN/inf → None, kad JSON būtų tvarkingas."""
    if isinstance(o, float):
        return None if o != o or o in (float("inf"), float("-inf")) else round(o, 6)
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-backtest", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    t0 = time.time()
    uni = MD.universe()
    if a.limit:
        uni = uni[:a.limit]
    print(f"Visata: {len(uni)} įmonių (Nasdaq + NYSE)")
    zp = os.path.join(WORK, "companyfacts.zip")
    if not os.path.exists(zp) or time.time() - os.path.getmtime(zp) > 5 * 86400:
        print("Atsisiunčiamas SEC companyfacts.zip…")
        MD.download_zip(zp)
    print(f"  {os.path.getsize(zp) / 1e9:.2f} GB, {time.time() - t0:.0f} s")
    facts = MD.build_facts(zp, [c for c, *_ in uni], os.path.join(WORK, "facts.json.gz"))
    print(f"XBRL eilutės: {len(facts)} įmonių, {time.time() - t0:.0f} s")
    tickers = [t for c, t, *_ in uni if str(c) in facts]
    prices = MD.monthly_prices(["SPY"] + tickers)
    spy = prices.pop("SPY", None)
    print(f"Kainos: {len(prices)} akcijų, {time.time() - t0:.0f} s")
    today = dt.date.today()
    stats, model = None, None
    if not a.no_backtest:
        df = evaluate(facts, prices, uni, spy)
        stats = summarize(df)
        df["y3"] = (df.r3 >= 3).astype(int)
        try:
            wf = MM.walk_forward(df, "y3")
            # v2: modelis pasirenkamas iš anksto (ne pagal testo rezultatą); šie walk-forward skaičiai be embargo – tik istorijai
            best = "gbm" if "gbm" in wf else (next(iter(wf)) if wf else None)
            stats["model"] = {"walk_forward": wf, "chosen": best, "base_y3": float(df.y3.mean()),
                              "note": "Be 3 m. embargo – išpūsti. Patikimi skaičiai: validation (v2)."}
            if best:
                model = MM.fit_final(df, best, "y3")
                stats["model"]["importance"] = MM.importance(model[0], model[1], df, "y3")
            print("Modelis:", json.dumps(stats["model"], default=str)[:1200])
        except Exception as e:
            print("Modelio klaida:", e)
        for k in ("value", "growth"):
            p = stats.get(k, {})
            print(f"Šaka {k}: top30 3x/3m {p.get('top30', {}).get('x3_3y')}, bazė {stats['base'].get('x3_3y')}, "
                  f"pusė prarasta {p.get('top30', {}).get('lost_half_3y')} vs {stats['base'].get('lost_half_3y')}")
    cand = current(facts, prices, uni, spy, today, model)
    print(f"Kandidatai: vertės {len(cand['value'])}, augimo {len(cand['growth'])}, modelio {len(cand['model'])}")
    validation = None
    try:
        with open("public/model_validation.json") as fh:
            validation = json.load(fh)
    except Exception:
        pass
    out = clean({"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
                 "universe": len(uni), "with_data": len(prices), "candidates": cand, "stats": stats, "validation": validation})
    with open(os.path.join(WORK, "radar.json"), "w") as fh:
        json.dump(out, fh)
    if not a.limit:
        add_debates(out)
    publish(out, telegram=not a.limit)
    print(f"Baigta per {time.time() - t0:.0f} s")
    return out


def _lift_txt(st, key):
    p = (st or {}).get(key) or {}
    b, t = (st or {}).get("base") or {}, p.get("top30") or {}
    if not b.get("x3_3y") or t.get("x3_3y") is None:
        return ""
    return (f"Istoriškai (2012–2021, tik išlikusios įmonės) top 30 šios šakos: 3x per 3 m. – {t['x3_3y'] * 100:.1f} % "
            f"(bazė {b['x3_3y'] * 100:.1f} %, ×{t['x3_3y'] / b['x3_3y']:.1f})")


def add_debates(out, n=5):
    """Bull/bear debatas ir 3 tezės kriterijai 5 stipriausiems kiekvienos šakos kandidatams (per InvestAI AI serverį)."""
    import export as X
    keys = ("ticker", "name", "score", "why", "mcap", "rev", "rev_g", "q_growth", "gm", "gm_q", "roa", "fcf_yield", "bm",
            "ebitda_g", "asset_g", "dilution", "dist_low", "ret12", "rs12", "rnd_int", "data_end")
    for branch, lst in (out.get("candidates") or {}).items():
        for a in lst[:(n if branch == "model" else 3)]:
            d = X.ai_call("debate", {"saka": branch, **{k: a.get(k) for k in keys}})
            if d:
                a["debate"] = d


def _v3_fresh(days=8):
    """True, jei V3 sistema per paskutines `days` dienas paskelbė savo reitingą (tada senas pranešimas nesiunčiamas)."""
    try:
        if not os.path.exists("public/radar_v3.enc.json"):
            return False
        with open("public/model_validation_v3.json") as fh:
            g = json.load(fh).get("generated_at")
        t = dt.datetime.fromisoformat(str(g).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        return (dt.datetime.now(dt.timezone.utc) - t).days < days
    except Exception:
        return False


def publish(out, telegram=True):
    """Užšifruotas failas svetainei + Telegram suvestinė."""
    import export as X
    pw = "".join((C.SITE_PASSWORD or "").split())
    if pw:
        os.makedirs("public", exist_ok=True)
        with open("public/radar.enc.json", "w") as fh:
            json.dump(X.encrypt(out, pw), fh)
        print("public/radar.enc.json atnaujintas")
    if not telegram or not C.TELEGRAM_TOKEN:
        return
    if _v3_fresh():
        print("V3 reitingas šviežias (< 8 d.) – senas Telegram pranešimas praleidžiamas")
        return
    import html
    import telegram as T
    c, st = out["candidates"], out.get("stats")
    lines = [f"🔭 <b>Multibagger radaras</b> · peržiūrėta {out['with_data']:,} JAV įmonių".replace(",", " ")]
    v = out.get("validation") or {}
    if c.get("model"):
        lines.append("\n<b>🤖 Modelio reitingas (balas – vieta reitinge, ne tikimybė)</b>")
        g, sz = v.get("gbm") or {}, v.get("size_only") or {}
        if g.get("auc") and sz.get("auc"):
            dec = (v.get("holdout_2022") or {}).get("decision") or {}
            verdict = ("2022 m. kontroliniame teste pranašumas prieš dydžio taisyklę patvirtintas."
                       if dec.get("model_adds_value_beyond_size") else "Pranašumas prieš paprastą dydžio taisyklę neįrodytas.")
            lines.append(f"<i>Patikra su 3 m. embargo (2017–2021): AUC {g['auc']:.2f}, o vien „mažiausios įmonės“ – {sz['auc']:.2f}. ".replace("0.", "0,")
                         + verdict + "</i>")
        else:
            lines.append("<i>Modelio patikimumas dar tikrinamas – tai ne prognozė.</i>")
        for a in c["model"][:5]:
            lines.append(f"• <b>{a['ticker']}</b> balas {a['score']}/100 · {a['mcap'] / 1e9:.2f} mlrd. $ – {html.escape(a['why'][0] if a['why'] else '')}")
    for key, title in (("growth", "🚀 Hiperaugimas (Nvidia 2016 profilis)"), ("value", "💎 Vertės kompaunderiai (Yartseva profilis)")):
        lines.append(f"\n<b>{title}</b>")
        for a in c.get(key, [])[:3]:
            lines.append(f"• <b>{a['ticker']}</b> {a['score']}/100 · {a['mcap'] / 1e9:.2f} mlrd. $ – {html.escape(a['why'][0] if a['why'] else '')}")
        lt = _lift_txt(st, key)
        if lt:
            lines.append(f"<i>{lt}</i>")
    lines.append("\nVisi kandidatai ir analizė – svetainės Radaro skiltyje. Tai reitingas, ne tikimybė ir ne garantija.")
    T.send("\n".join(lines))


if __name__ == "__main__":
    main()
