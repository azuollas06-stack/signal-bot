"""C4 požymių skaičiavimas iš PIT faktų (`pit_clean_v2` = v1 + savininko sprendimai S2–S5).

Architektūra (`INVESTAI_C4_IMPLEMENTATION_REPORT.md` 2 sk.):
  1. `asof.asof_cf` – faktai, žinomi t (latest ≤ t, griežti vienetai, kilmė);
  2. užšaldytas serijų kūrėjas `v3.xbrl.company_series` (su V4/V5/V6 žymų plėtiniais, kaip V6.2) – TTM, ketvirčiai, momentinės
     reikšmės. Gauna TIK t datai tinkamus faktus, todėl jokia jo logika negali matyti ateities;
  3. `strict_cleanup` – tuščios serijos pašalinamos (užšaldytas kūrėjas jas sukuria; jos virsdavo 0);
  4. užšaldytos formulės (V3 `features_fin`, V4 `extra`, V5 `extra5`, V5 ketvirtiniai, V6 `fund_features`) su ta pačia pirmenybe kaip
     V6.2 lentelėje + V6.2 maskavimai (`accel`, `gm_up`);
  5. pakeitimai (overrides) defektiniams požymiams: `eq_issue_assets`, `eq_issue_mcap`, `acq_int` (trūksta → NaN; 0 tik pateiktas);
     jautrumo variantas `eq_issue_assets__prior0` (0, jei sąvoka pateikta ankstesniame laikotarpyje IR tas faktas pateiktas ≤ t);
  6. S2 griežta semantika (`strict.py`): 13 faktų požymių, `runway_burn_y`, sąveikos ir `conc_disclosed` – trūksta → NaN;
     užšaldyta semantika – variantai `__v62sem` (jautrumo);
  7. sąveikos – užšaldyta `v6.features_v6.interactions` (NaN plinta).
Kapitalizacija (Yahoo) C4 modelio požymiams nenaudojama: V3 funkcijai reikalingas argumentas pakeičiamas fiksuota reikšme
(`MCAP_SENTINEL`); nepriklausomybė tikrinama perskaičiuojant su kita reikšme (`MCAP_SENTINEL_2`).
"""
import datetime as dt
import math

import numpy as np

from . import semantics_b as SB
from . import strict as ST

FEATURE_VERSION = "pit_clean_v3"   # v3 = v2 + S2 variantas B šešiems sudėtiniams požymiams (2026-12-11); v2 = v1 + S2–S5 (griežta A)
MCAP_SENTINEL, MCAP_SENTINEL_2 = 1.0e9, 3.7e7
_EXT = {"done": False}


def ensure_extensions():
    """Kaip V6.2: F5.extend_xbrl(), FV.extend_xbrl(), tada V4 (R4.load → F.extend_xbrl()). Vienkartinis."""
    if _EXT["done"]:
        return
    from v4 import features_v4 as F4M
    from v5 import features_v5 as F5
    from v6 import features_v6 as FV
    F5.extend_xbrl()
    FV.extend_xbrl()
    F4M.extend_xbrl()
    _EXT["done"] = True


def strict_cleanup(s):
    """Pašalina tuščias serijas ir grupes. Kitų reikšmių nekeičia."""
    if not s:
        return s
    out = {}
    for grp, d in s.items():
        if isinstance(d, dict):
            out[grp] = {k: v for k, v in d.items() if v}
        else:
            out[grp] = d
    return out


def series_t(cf_t):
    ensure_extensions()
    from v3 import xbrl as XB
    return strict_cleanup(XB.company_series(cf_t)) if cf_t and cf_t.get("facts") else None


def series_provenance_ok(s, t):
    """Kiekviena serijos reikšmė pateikta ≤ t ir laikotarpis baigėsi ≤ t."""
    ts = str(t)[:10]
    for grp in ("ttm", "q", "inst"):
        for ser in (s or {}).get(grp, {}).values():
            for x in ser:
                if x[2] > ts or x[0] > ts:
                    return False
    return True


def _none(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def _num(x):
    return np.nan if _none(x) else float(x)


def fact_features(s, t, mcap=MCAP_SENTINEL, clean=True, evidence=None, semantics="B"):
    """→ {požymis: reikšmė} visiems companyfacts požymiams + variantai + statuso laukai. `s` – jau PIT serijos.
    `clean=False` – tik užšaldytos formulės be C4 pakeitimų (V6.2 palyginimo grandinei).
    `evidence` – `semantics_b.evidence_a/_b(cf, t)` (žalieji faktai iki t); be jo šeši B požymiai – NaN.
    `semantics="A"` – v2 elgsena (griežta A pagrindinė, be B) – tik regresijos patikrai."""
    from v3 import features as FT3
    from v4 import features_v4 as F4M
    from v5 import features_v5 as F5
    from v5 import quarterly as QF
    from v6 import features_v6 as FV
    td = dt.date.fromisoformat(str(t)[:10])
    out, status = {}, {}
    if not s or not s.get("ttm"):
        return {"__status": "no_ttm_series"}
    f3, _ = FT3.features_fin(s, td, mcap)
    if not f3:
        return {"__status": "no_revenue_at_t"}
    row = {**FT3.row(f3), "cash": f3.get("cash"), "debt": f3.get("debt"), "mcap": mcap}
    e4 = F4M.extra(s, td, mcap, None, dict(row))
    e5 = F5.extra5(s, td, dict(row))
    q = QF.features(s, td)[0]
    v6 = FV.fund_features(s, str(t)[:10])[0]
    # pirmenybė kaip V6.2 lentelėje: V4 tik stulpeliams, kurių nėra V3; V5 extra5, ketvirtiniai ir V6 – perrašo
    for k, v in e4.items():
        out[k] = v
    for k, v in row.items():
        out[k] = v
    for d in (e5, q, v6):
        out.update(d)
    # V6.2 maskavimai (`v6/run_v62.py` build_panel)
    if _none(out.get("g0")) or _none(out.get("g1")):
        out["accel"] = np.nan
    if _none(out.get("gm_stab")):
        out["gm_up"] = np.nan
    if not clean:
        res = {k: _num(v) for k, v in out.items() if not isinstance(v, (list, str, dict))}
        res["__status"] = "ok"
        return res
    # pakeitimai defektiniams požymiams
    T, I = s["ttm"], s["inst"]
    rev = FT3.known(T.get("rev"), td)
    assets = FT3.known(I.get("assets"), td)
    eqi = FT3.at_end(T.get("eq_issue"), rev[0], td, 5) if rev else None
    acq = FT3.at_end(T.get("acq"), rev[0], td, 5) if rev else None
    ok_a = assets is not None and assets[1] > 0
    out["eq_issue_assets"] = (eqi / assets[1]) if eqi is not None and ok_a else np.nan
    out["eq_issue_mcap"] = np.nan                                                   # reikalauja rinkos kapitalizacijos – C4 neskaičiuojama
    out["acq_int"] = (acq / rev[1]) if acq is not None and rev and rev[1] > 0 else np.nan
    prior = [x for x in (T.get("eq_issue") or []) if rev and x[0] < rev[0]]       # s jau PIT – visi faktai ≤ t
    out["eq_issue_assets__prior0"] = out["eq_issue_assets"] if eqi is not None else (0.0 if prior and ok_a else np.nan)
    status["eq_issue_assets"] = ("value_zero" if eqi == 0 else "value") if eqi is not None and ok_a else (
        "not_applicable" if assets is not None and not ok_a else ("missing_no_period" if T.get("eq_issue") else "missing_no_facts"))
    status["n_quarters_hist"] = "value" if not _none(out.get("n_quarters_hist")) else "missing_no_facts"
    res = {k: _num(v) if not isinstance(v, (list, str, dict)) else v for k, v in out.items()}
    ST.apply_fact(res, s, t)                         # S2: griežta semantika (A); užšaldyta → `__v62sem`
    if semantics == "B":                             # S2 variantas B (pagrindinis) šešiems požymiams; A → `__strictA`
        SB.apply(res, s, t, evidence) if evidence is not None else SB.nan_apply(res)
    res["__status"] = "ok"
    res["__status_eq_issue_assets"] = status["eq_issue_assets"]
    res["__status_n_quarters_hist"] = status["n_quarters_hist"]
    return res


def interactions(df):
    """Sąveikos: pagrindinės – iš griežtų stulpelių; `__v62sem` – iš užšaldytos semantikos (S2)."""
    from v6 import features_v6 as FV
    return ST.apply_interactions(df, FV.interactions)


def k8_clean(ev, keys, seen_ciks):
    """8-K: užšaldytas `EF.compute`; CIK, kurio nėra šaltinyje (submissions), → NaN (ne 0)."""
    from v5 import event_features as EF
    E = EF.compute(ev, keys)
    miss = ~keys.cik.astype(int).isin(seen_ciks)
    E.loc[miss.values, :] = np.nan
    return E


def fsn_clean(filings, keys):
    """FS&Notes: užšaldytas `FSN.features`; `conc_disclosed` – kaip V6.2 (no_data → 0) IR C4 variantas `__nan_nodata` (no_data → NaN)."""
    from v5 import fsn_concentration as FSN
    C = FSN.features(filings, keys)
    frozen = (C.conc_status == "disclosed").astype(float)
    C["conc_disclosed__v62sem"] = frozen                                   # užšaldyta: no_data → 0 (jautrumo, S2)
    C["conc_disclosed"] = frozen.where(C.conc_status != "no_data")          # S2: pagrindinė – no_data → NaN
    C["conc_disclosed__nan_nodata"] = C["conc_disclosed"]                   # v1 pavadinimas (suderinamumui)
    return C


def nt_clean(nt, seen, keys):
    from v6 import nt_filings as NT
    return NT.features(nt, seen, keys)
