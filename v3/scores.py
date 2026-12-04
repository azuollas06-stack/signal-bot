"""V3 balai: ne tikimybės, o normalizuoti reitingai (0–100, procentilis tos datos visatoje).

Komponentas = procentilis (0–100) iš komponento rodiklių procentilių vidurkio (krypčiai pritaikius ženklą).
Svoriai komponento viduje lygūs (dokumentuota); bendras balas = produkcinio modelio procentilis (NE komponentų svertinis vidurkis).
Komponentų prognozavimo galia tikrinama atskirai (walk-forward), todėl jie rodomi kaip aprašomieji signalai.
Rizikos balas: kuo didesnis, tuo rizikingiau. Duomenų kokybės balas – absoliutus (ne procentilis).
"""
import numpy as np
import pandas as pd

from . import features as FT

COMPONENTS = {
    "growth": {"rev_g": 1, "g0": 1, "accel": 1, "rev_cagr3": 1, "gp_g": 1, "ebitda_margin_chg": 1, "opmargin_chg": 1},
    "health": {"cash_runway_y": 1, "netdebt_ebitda": -1, "fcf_conv": 1, "int_cov": 1, "debt_g": -1, "current_ratio": 1},
    "valuation": {"ev_sales": -1, "ebitda_ev": 1, "fcf_yield": 1, "bm": 1, "ps": -1},
    "momentum": {"mom3": 1, "mom6": 1, "ret12": 1, "rs12": 1, "rs_sector12": 1},
    "quality": {"gm": 1, "gm_stab": -1, "roic": 1, "asset_turn": 1, "cfo_pos_share": 1, "roa": 1},
    "risk": {"dilution": 1, "sbc_rev": 1, "vol12": 1, "mdd12": -1, "netdebt_ebitda": 1, "cash_runway_y": -1, "liq": -1},
}
RISK_RULES = [  # (sąlyga, tekstas) – slenksčiai užfiksuoti iš anksto
    (lambda r: (r.get("dilution") or 0) > 0.10, lambda r: f"Leidžia daug naujų akcijų: +{r['dilution'] * 100:.0f} % per metus"),
    (lambda r: r.get("cash_runway_y") is not None and r["cash_runway_y"] < 1.5, lambda r: f"Pinigų užtenka tik ~{r['cash_runway_y']:.1f} m. (deginant kaip dabar)"),
    (lambda r: (r.get("netdebt_ebitda") or 0) > 4, lambda r: f"Didelė skola: grynoji skola {r['netdebt_ebitda']:.1f}× EBITDA"),
    (lambda r: (r.get("fcf_yield") or 0) < 0, lambda r: "Neigiamas laisvas pinigų srautas"),
    (lambda r: (r.get("vol12") or 0) > 0.8, lambda r: f"Labai kintanti kaina ({r['vol12'] * 100:.0f} % per metus)"),
    (lambda r: (r.get("mdd12") or 0) < -0.5, lambda r: f"Per 12 mėn. buvo nukritusi {abs(r['mdd12']) * 100:.0f} %"),
    (lambda r: bool(r.get("stale")), lambda r: f"Finansiniai duomenys seni ({r.get('data_age_days', 0):.0f} d.)"),
    (lambda r: (r.get("sbc_rev") or 0) > 0.15, lambda r: f"Didelės akcijų kompensacijos: {r['sbc_rev'] * 100:.0f} % pajamų"),
]


def _pct(s):
    return s.rank(pct=True) * 100


def component_scores(df):
    out = pd.DataFrame(index=df.index)
    for comp, feats in COMPONENTS.items():
        parts, cnt = [], pd.Series(0, index=df.index)
        for f, sign in feats.items():
            if f not in df:
                continue
            x = df[f].astype(float) * sign
            parts.append(x.rank(pct=True))
            cnt += x.notna().astype(int)
        m = pd.concat(parts, axis=1).mean(axis=1, skipna=True) if parts else pd.Series(np.nan, index=df.index)
        m[cnt < 2] = np.nan
        out[f"score_{comp}"] = _pct(m).round(1)
    out["score_data_quality"] = data_quality(df)
    return out


def data_quality(df):
    avail = df[FT.ALL].notna().mean(axis=1)
    age = df.get("data_age_days", pd.Series(np.nan, index=df.index))
    fresh = np.where(age <= 135, 1.0, np.where(age <= 200, 0.5, 0.0))
    ident = (df.get("identity", pd.Series("no_public_float", index=df.index)) == "ok").astype(float)
    return (100 * (0.5 * avail + 0.3 * fresh + 0.2 * ident)).round(1)


def explain(row, comp_row, model_pct, size_pct, peer_pct):
    """Paaiškinimai TIK iš apskaičiuotų skaičių."""
    pos = []
    names = {"growth": "Augimas", "health": "Finansinė sveikata", "valuation": "Vertinimas", "momentum": "Momentum", "quality": "Kokybė"}
    for c, lab in names.items():
        v = comp_row.get(f"score_{c}")
        if v is not None and v == v and v >= 80:
            pos.append(f"{lab}: {v:.0f}-asis procentilis")
    detail = []
    if (row.get("rev_g") or 0) > 0.25:
        detail.append(f"Pajamos +{row['rev_g'] * 100:.0f} % per metus")
    if (row.get("accel") or 0) >= 2:
        detail.append(f"Augimas greitėja {int(row['accel'])} ketvirčius iš eilės")
    if (row.get("gm") or 0) > 0.5:
        detail.append(f"Bendroji marža {row['gm'] * 100:.0f} %")
    if (row.get("fcf_yield") or 0) > 0.05:
        detail.append(f"FCF pajamingumas {row['fcf_yield'] * 100:.1f} %")
    risks = [txt(row) for cond, txt in RISK_RULES if cond(row)]
    important = ["rev_g", "gm", "fcf_yield", "cash_runway_y", "netdebt_ebitda", "roic", "rs12", "sbc_rev"]
    labels = {"rev_g": "pajamų augimas", "gm": "bendroji marža", "fcf_yield": "laisvasis pinigų srautas", "cash_runway_y": "pinigų atsarga",
              "netdebt_ebitda": "grynoji skola / EBITDA", "roic": "ROIC", "rs12": "santykinė grąža 12 mėn.", "sbc_rev": "akcijų kompensacijos"}
    missing = [labels[k] for k in important if row.get(k) is None or (isinstance(row.get(k), float) and np.isnan(row.get(k)))]
    vs = ("Modelis ją vertina AUKŠČIAU nei dydžio taisyklė" if model_pct - size_pct >= 10 else
          "Modelis ją vertina PANAŠIAI kaip dydžio taisyklė" if abs(model_pct - size_pct) < 10 else "Modelis ją vertina ŽEMIAU nei dydžio taisyklė")
    return {"positives": pos + detail, "risks": risks, "missing": missing,
            "vs_size_baseline": f"{vs} ({model_pct:.0f} vs {size_pct:.0f} procentilis)", "peer_percentile_same_size": round(float(peer_pct), 1)}
