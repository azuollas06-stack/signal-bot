"""H1 E3 – H1 kohortų (2023-12-31, 2024-12-31) požymių ir būsenų paruošimas (savininko patvirtinta 2026-12-10 18:49: „E3 – GO“).

Tik E1 registruota metodika (preregistracija v4, 5 sk.) ir E2 užšaldyti požymių sąrašai. Modeliai NEVYKDOMI, prognozės NESKAIČIUOJAMOS.

Kaip skaičiuojama (be V6.2 / V6.3 kodo keitimo):
  * duomenys – tas pats `R4.load()` kaip V6.2 / V6.3 (SEC companyfacts, submissions, Yahoo kainos; šiandienos versija);
  * lentelė – `v6.run_v62.build_panel()` su kohortomis 2021, 2023, 2024 (2022 neliečiama) ir V6.2 `main()` papildomų stulpelių blokas,
    paimtas iš `v6/run_v62.py` šaltinio teksto TIKSLIAI (vykdomas tas pats kodas; bloko SHA-256 registruojamas). Form 4 ir FRED
    nenaudojami (ne modelio požymiai) – V6.2 kodas tada pats įrašo NaN;
  * būsenos – `v6.run_v63.row_ctx()` + `targets_v6.compute()` tik `hg_biz_g12_v1` (S1) ir `survivorship_v64.status_v64()`;
  * 2021 kohorta perskaičiuojama tik atkuriamumo vartams (lyginama su V6.2 lentele, V6.3 tikslais ir V6.4 būsenomis).

Užantspaudavimas (savininko sąlyga 5): etiketės (`hg_biz_g12_v1`, `scen_bankrupt`, kilmė) rašomos tik į `out_v6/h1/` žemu lygiu
(`os.open`, O_EXCL), niekada neskaitomos, nespausdinamos ir neagreguojamos. Suvestinėje – tik eilučių, būsenų, prieinamumo,
aprėpties ir poslinkio skaičiai; teigiamų / neigiamų klasių skaičiai ir S5 teigiamų / neigiamų slenksčiai NESKAIČIUOJAMI (paliekama E4).

Kritinės patikros (užregistruotos čia PRIEŠ paleidimą; nepraėjus – H1 failai neįrašomi, išėjimo kodas 3):
  R1 2021 eilučių aibė (cik, t) = V6.2 lentelės 2021 eilutės;
  R2 2021 modelio požymiai (E2 sąrašų sąjunga) + pfq, sector_hist, fin_class: |Δ| ≤ 1e-9, NaN vietos tapačios;
  R3 2021 `hg_biz_g12_v1` būsena, išėjimo tipas, prieinamumo data, lango pabaiga, fin_class_hist ir etiketė (kūrimo) = V6.3;
  R4 2021 `status_v64` = V6.4;
  P1–P7 PIT: H1 eilučių požymiai nesikeičia apribojus duomenis iki `filed ≤ t` (faktai, ketvirčiai, V5 papildomi, V3 bazė – imtis;
     8-K, FS&Notes, NT – visos eilutės);
  D1 datos: t = metų pabaiga; lango pabaiga = t + 12 mėn.; pilnų etikečių prieinamumo data ∈ (t, šiandien];
  U1 (cik, t) unikalu; cik unikalus kohortoje; tik 2023 ir 2024 H1 eilutės;
  Q1 visi modelio požymiai yra; jokių draudžiamų / tikslų stulpelių požymių faile;
  Q2 eilučių skaičius kiekvienoje H1 kohortoje ∈ [0,5; 2,0] × 2021;
  Q3 nė vieno modelio požymio aprėpties kolapso: kūrimo aprėptis ≥ 0,20 ir H1 < 0,5 × kūrimo;
  S1 E1 ir E2 artefaktų SHA nepakitę; 0 užantspauduotų failų atverta.

  python -m v6.h1_e3 build --sealed-dir out_v6/h1 --out out_v6/h1_e3
  python -m v6.h1_e3 sha --out out_v6/h1_e3/sha_before.json
"""
import argparse
import contextlib
import datetime as dt
import gzip
import hashlib
import inspect
import io
import json
import os
import sys
import textwrap
import time

import numpy as np
import pandas as pd

from . import h1_e2 as E2
from . import profile as P
from . import validation_v64 as V
from .h1_guard import SealedReadGuard, is_sealed, rel

TID = "hg_biz_g12_v1"
YEARS_E3 = [2021, 2023, 2024]
H1_YEARS = [2023, 2024]
REPRO_YEAR = 2021
OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_e3")
SEALED = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1")
PANEL_V62 = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
TARGETS_V63 = "out_v6/stage3/targets_v6.csv.gz"
STATES_V64 = "out_v6/stage4/targets_v6_states_v64.csv.gz"
E2_MANIFEST = "out_v6/h1_models/e2_manifest.json"
E2_MANIFEST_SHA = "dc6eee5fa90ff1b67629305f30500f21e285bd0d38baf6df72ba753a744a7c08"
FEATURE_LISTS = "out_v6/h1_models/feature_lists.json"
PIPELINE_CODE = {                         # nepakitęs nuo V6.2 (aaabbad) ir V6.3 (109aafb) paleidimų – `git diff` tuščias
    "v6/run_v62.py": "4fcb68eac6bae88195eac41889622c8f3ffdd344b5fd4987694e874e2fa95fa8",
    "v6/run_v63.py": "2d372e4673776e1a978ff36439d33286c940e2926f8e3e9ef4adf13932c87ee1",
    "v6/survivorship_v64.py": "3fe19613817429bb2f429349c9a2d0a9995f431fa2ec969fabdc4f7e641af6be",
    "v4/run_v4.py": "5a1300f155fd59d3c4dcbf60f1d7df41a7d332690c3c5eb9b6be6c4f97de0fda",
    "v5/run_stage2.py": "384650a0100304f76f2735ea620e33b78a60980ef379a411ef9bb8928923c472",
    "v3/dataset.py": "e66a8db13f6ea5ae3987d30d92e5a91e23fea775bcecc5558d5b48dbdbd77071",
    "v3/features.py": "d5a694e20c9a28a099f8db536d57b0a69cb7a89ce80c0e1bb7ea3d5d47c131ba",
    "v5/fsn_concentration.py": "8c1d961c8aeb9bc6cd140e6984174f743a5d3be3102fdaf551c6be83e6248d49",
    "v5/event_features.py": "7f2be2844cba3e166fc04de44827b5f2728cc928c818f6a7e151841625ad11c4",
    "v5/events_8k.py": "01d481fa1837d51aba07d8d842243e0b91a9f2b918c53878ba3bb650851bc91b",
    "v6/nt_filings.py": "517d37502b1d05ef08f412247c00e6c376f64c5dd564939e8b6be719e8a545c7",
    "v5/quarterly.py": "2258f03e5b0ceb92b533219181d6c3e33e36186bd92cbf5a2d84d07aca501ecb",
    "v5/features_v5.py": "d67228f4320b763237fb4b0f56a14a8aabe45da53157b46dbadbdc6093a4a852",
}
REPRO_TOL = 1e-9
PIT_SAMPLE = 500
PIT_SEED = 2023
ROW_RATIO = (0.5, 2.0)
COLLAPSE_DEV_MIN, COLLAPSE_RATIO = 0.20, 0.5
MIN_AVAIL = 0.70                                                  # S5 (tik prieinamumo dalis)
BLOCK_START = "# ---------------- papildomi stulpeliai"
BLOCK_END = 'res["registry_by_origin"] ='
LABEL_COLS = [TID, f"{TID}__scen_bankrupt"]
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}
FORBIDDEN_IN_FEATURES = {"priced_label", TID, f"{TID}__status", f"{TID}__scen_bankrupt"}
r4 = P.r4


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha_bytes(b):
    return hashlib.sha256(bytes(b)).hexdigest()


# ---------------------------------------------------------------- užantspauduotas rašymas
def sealed_write(path, data):
    """Rašo baitus į užantspauduotą kelią žemu lygiu (os.open, O_EXCL – neperrašo). Skaityti negalima (SealedReadGuard)."""
    if not is_sealed(path):
        raise PermissionError(f"ne užantspauduotas kelias: {rel(path)}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        mv = memoryview(bytes(data))
        while len(mv):
            n = os.write(fd, mv)
            mv = mv[n:]
    finally:
        os.close(fd)
    b = bytes(data)
    return {"path": rel(path), "sha256": sha_bytes(b), "bytes": len(b),
            "git_blob_sha1": hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()}      # tikrinama per `git ls-files -s` be atvėrimo


def csv_gz_bytes(df):
    s = io.StringIO()
    df.to_csv(s, index=False)
    return E2.gz_bytes(s.getvalue().encode("utf-8"))


def roundtrip(df):
    """Kaip V6.2 → V6.3 / V6.5b: lentelė per CSV (tie patys tipai, kaip skaitant užšaldytą lentelę)."""
    return pd.read_csv(io.BytesIO(csv_gz_bytes(df)), compression="gzip", low_memory=False)


# ---------------------------------------------------------------- V6.2 kodas
def v62_block():
    """V6.2 main() papildomų stulpelių blokas – tiksliai iš šaltinio teksto."""
    from . import run_v62 as R62
    src = inspect.getsource(R62.main).splitlines()
    i = next(k for k, l in enumerate(src) if BLOCK_START in l)
    j = next(k for k, l in enumerate(src) if BLOCK_END in l)
    code = textwrap.dedent("\n".join(src[i:j + 1]))
    return code, sha_bytes(code.encode("utf-8"))


class _E3Guards:
    """G2.Guards apvalkalas: V6.2 kūrimo kohortų patikra (≤ 2021) E3 eilutėms netaikoma – ji pakeičiama E3 kohortų patikra
    (atliekama iškart po `build_panel`). Visos kitos V6.2 patikros – nepakitusios ir lemtingos."""
    DEV_ONLY = "tik kūrimo kohortos 2012–2021 (H1 ir 2022 neliečiamos)"

    def __init__(self, g):
        self.g, self.replaced = g, []

    def check(self, name, ok, detail=None, fatal=True):
        if name == self.DEV_ONLY:
            self.replaced.append(name)
            return True
        return self.g.check(name, ok, detail, fatal)


@contextlib.contextmanager
def _patched(mod, **kv):
    old = {k: getattr(mod, k) for k in kv}
    for k, v in kv.items():
        setattr(mod, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(mod, k, v)


def build_panel(D, today, g):
    from . import run_v62 as R62
    eg = _E3Guards(g)
    with _patched(R62, YEARS=list(YEARS_E3)):
        allu, ev, filings, info = R62.build_panel(D, today, eg)
    g.check("E3 kohortos tik 2021, 2023, 2024 (2022 neliečiama)", set(map(int, allu.year.unique())) <= set(YEARS_E3) and 2022 not in set(allu.year))
    code, code_sha = v62_block()
    ns = dict(vars(R62))
    ns.update(allu=allu, D=D, today=today, res={}, F4_DIR="__e3_no_form4__", FRED_DIR="__e3_no_fred__")
    exec(compile(code, "<v6.run_v62.main:papildomi_stulpeliai>", "exec"), ns)
    allu = ns["allu"]
    info.update(replaced_dev_check=eg.replaced, v62_block_sha256=code_sha, missing_columns_in_panel=ns["res"].get("missing_columns_in_panel"),
                registry_size=ns["res"].get("registry_size"), form4="nenaudojama (ne modelio požymiai) – NaN", fred="nenaudojama (ne modelio požymiai) – NaN")
    panel = allu.drop(columns=[c for c in allu.columns if c.startswith("_")], errors="ignore")
    return panel, ev, filings, info


# ---------------------------------------------------------------- būsenos (V6.3 / V6.4 logika, tik g12)
def compute_states(panel, D, today):
    """→ (būsenos be etikečių, etiketės, kilmė). Laukai – kaip V6.3 `main()` (tik `hg_biz_g12_v1`)."""
    from . import run_v63 as R63
    from . import survivorship_v64 as S64
    from . import targets_v6 as TV
    cols = ["cik", "t", "year", "priced", "tic", "mcap", "sic", "sic_hist", "sector_hist", "fin_class", "szq", "pfq", "public_float", "listed_now"]
    df = panel[cols].copy()
    st, lab, prov = [], [], []
    for r in df.itertuples(index=False):
        ctx = R63.row_ctx(r, D)
        x = TV.compute(D["facts"].get(int(r.cik)), r.t, [TID], today, ctx)[TID]
        st.append({"cik": int(r.cik), "t": r.t, "year": int(r.year), "fin_class_hist": ctx["fin_class"], f"{TID}__status": x["status"],
                   f"{TID}__exit_type": x["exit_type"],
                   f"{TID}__available": TV.availability_date(x["prov"]) if x["status"] == "complete" else None,
                   f"{TID}__window_end": TV.add_months(r.t, TV.TARGETS[TID][1]).isoformat()})
        lab.append({"cik": int(r.cik), "t": r.t, TID: x["label"], f"{TID}__scen_bankrupt": x["scen_bankrupt"]})
        if x["status"] == "complete":
            prov.append({"cik": int(r.cik), "t": r.t, "target": TID, "prov": x["prov"]})
    S = pd.DataFrame(st)
    S[f"{TID}__status_v64"] = [S64.status_v64(s, e) for s, e in zip(S[f"{TID}__status"], S[f"{TID}__exit_type"])]
    return S, pd.DataFrame(lab), prov


# ---------------------------------------------------------------- atkuriamumas (2021)
def compare_frames(a, b, cols, key=("cik", "t"), tol=REPRO_TOL):
    """a, b – CSV-skaityti DataFrame'ai. → {stulpelis: {mismatch, max_abs_diff, nan_pattern_diff}}, eilučių aibių palyginimas."""
    ka = set(map(tuple, a[list(key)].astype(str).values))
    kb = set(map(tuple, b[list(key)].astype(str).values))
    m = a.assign(_k=a.cik.astype(str) + "|" + a.t.astype(str)).merge(b.assign(_k=b.cik.astype(str) + "|" + b.t.astype(str)), on="_k",
                                                                      suffixes=("_a", "_b"))
    out = {"rows_a": len(a), "rows_b": len(b), "only_a": len(ka - kb), "only_b": len(kb - ka), "matched": len(m), "columns": {}}
    for c in cols:
        ca, cb = f"{c}_a", f"{c}_b"
        if ca not in m or cb not in m:
            out["columns"][c] = {"missing_column": True, "ok": False}
            continue
        xa, xb = m[ca], m[cb]
        na, nb = xa.isna(), xb.isna()
        nan_diff = int((na != nb).sum())
        num_a, num_b = pd.to_numeric(xa, errors="coerce"), pd.to_numeric(xb, errors="coerce")
        numeric = bool(num_a[~na].notna().all() and num_b[~nb].notna().all())
        both = ~na & ~nb
        if numeric:
            d = (num_a[both] - num_b[both]).abs()
            mx = float(d.max()) if len(d) else 0.0
            bad = int((d > tol).sum())
        else:
            mx = None
            bad = int((xa[both].astype(str) != xb[both].astype(str)).sum())
        out["columns"][c] = {"mismatch": bad, "nan_pattern_diff": nan_diff, "max_abs_diff": mx, "ok": bad == 0 and nan_diff == 0}
        if not out["columns"][c]["ok"]:                            # tik kūrimo (2021) eilutės – pavyzdžiai diagnostikai
            if numeric:
                dif = (na != nb) | (~na & ~nb & ((num_a - num_b).abs() > tol))
            else:
                dif = (na != nb) | (~na & ~nb & (xa.astype(str) != xb.astype(str)))
            out["columns"][c]["examples"] = [[k, str(u), str(v)] for k, u, v in zip(m._k[dif].head(5), xa[dif].head(5), xb[dif].head(5))]
    out["only_a_examples"], out["only_b_examples"] = sorted(map("|".join, ka - kb))[:10], sorted(map("|".join, kb - ka))[:10]
    out["rowset_ok"] = out["only_a"] == 0 and out["only_b"] == 0
    out["all_ok"] = bool(out["rowset_ok"] and all(v["ok"] for v in out["columns"].values()))
    out["failing_columns"] = sorted(c for c, v in out["columns"].items() if not v["ok"])
    return out


# ---------------------------------------------------------------- PIT
def _cmp_dict(a, b, tol=1e-9):
    bad = []
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        xn = x is None or (isinstance(x, float) and x != x)
        yn = y is None or (isinstance(y, float) and y != y)
        if xn != yn or (not xn and abs(float(x) - float(y)) > tol * max(1.0, abs(float(x)))):
            bad.append(k)
    return bad


def pit_checks(panel, D, ev, filings, nt_frame, nt_seen, model_feats):
    """H1 eilutės: požymiai su visais duomenimis = požymiai su duomenimis tik `filed ≤ t`."""
    from v3 import features as FT3
    from v5 import event_features as EF
    from v5 import features_v5 as F5
    from v5 import fsn_concentration as FSN
    from v5 import quarterly as QF
    from v5.run_stage2 import truncate_facts
    from . import features_v6 as FV
    from . import nt_filings as NT
    out, fails = {}, {}
    h1 = panel[panel.year.isin(H1_YEARS)]
    smp = pd.concat([g.sample(min(PIT_SAMPLE, len(g)), random_state=PIT_SEED) for _, g in h1.groupby("year")])
    diff = {k: {} for k in ("P1_fund_v6", "P2_quarterly", "P3_extra_v5", "P7_base_v3")}
    for r in smp.itertuples(index=False):
        s = D["facts"].get(int(r.cik))
        if not s:
            continue
        td = dt.date.fromisoformat(r.t)
        st = truncate_facts(s, td)
        for k, fn in (("P1_fund_v6", lambda q: FV.fund_features(q, r.t)[0]), ("P2_quarterly", lambda q: QF.features(q, td)[0]),
                      ("P3_extra_v5", lambda q: F5.extra5(q, td, r._asdict())),
                      ("P7_base_v3", lambda q: FT3.row(FT3.features_fin(q, td, r.mcap)[0] or {}))):
            for f in _cmp_dict(fn(s), fn(st)):
                diff[k][f] = diff[k].get(f, 0) + 1
    for k, v in diff.items():
        out[k] = {"sample": int(len(smp)), "diffs": v, "ok": not v}
    keys = h1[["cik", "t"]]
    for k, fn, frame, col in (("P4_8k", lambda e: EF.compute(e, keys), ev, "filing_date"),
                              ("P5_fsn", lambda f: FSN.features(f, keys), filings, "filed"),
                              ("P6_nt", lambda n: NT.features(n, nt_seen, keys), nt_frame, "filing_date")):
        full = fn(frame)
        parts = []
        for y, g in keys.groupby(h1.year):
            cut = pd.Timestamp(f"{y}-12-31")
            tr = fn(frame[pd.to_datetime(frame[col]) <= cut]).loc[g.index]
            parts.append((full.loc[g.index], tr))
        bad = {}
        for a, b in parts:
            for c in a.columns:
                xa, xb = a[c], b[c]
                if not (pd.api.types.is_numeric_dtype(xa) and pd.api.types.is_numeric_dtype(xb)):
                    n = int((xa.astype(str) != xb.astype(str)).sum())
                else:
                    n = int(((xa - xb).abs() > 1e-9).sum() + (xa.isna() != xb.isna()).sum())
                if n:
                    bad[c] = bad.get(c, 0) + n
        out[k] = {"rows": int(len(keys)), "diffs": bad, "ok": not bad}
    model_diffs = sorted({f for v in out.values() for f in v["diffs"] if f in model_feats})
    out["model_feature_diffs"] = model_diffs
    out["all_ok"] = all(v["ok"] for k, v in out.items() if isinstance(v, dict))
    return out


# ---------------------------------------------------------------- suvestinės (be etikečių)
def availability(S, panel):
    """Prieinamumas tarp tinkamų eilučių pagal kohortą, dydį (PF kvintilis), sektorių, kainuotumą ir išėjimo tipą."""
    st, s64 = f"{TID}__status", f"{TID}__status_v64"
    x = S.merge(panel[["cik", "t", "pfq", "sector_hist", "priced"]], on=["cik", "t"], how="left", validate="1:1")
    out = {}
    for y, g in x.groupby("year"):
        el = g[~g[st].isin(NOT_ELIGIBLE)]
        av = (el[st] == "complete")
        r = {"rows": int(len(g)), "status_v63": g[st].value_counts().to_dict(), "status_v64": g[s64].value_counts().to_dict(),
             "eligible": int(len(el)), "complete": int(av.sum()), "availability": r4(av.mean()) if len(el) else None,
             "acquired_unknown_share_of_eligible": r4((el[s64] == "acquired_unknown").mean()) if len(el) else None,
             "exit_types_among_eligible": el.loc[el[s64] != "complete", s64].value_counts().to_dict()}
        r["s5_availability_ge_70pct"] = bool(r["availability"] is not None and r["availability"] >= MIN_AVAIL)
        for col in ("pfq", "sector_hist", "priced"):
            r[f"by_{col}"] = {str(k): {"eligible": int(len(z)), "availability": r4((z[st] == "complete").mean()),
                                       "acquired_unknown": r4((z[s64] == "acquired_unknown").mean())}
                              for k, z in el.groupby(el[col].astype(str), dropna=False)}
        out[int(y)] = r
    return out


def drift(dev, h1, feats):
    """Požymių aprėptis ir PSI (tinkamos eilutės): kūrimas 2012–2021, 2021, 2023, 2024."""
    out = {}
    ref21 = dev[dev.year == 2021]
    for f in feats:
        r = {"coverage": {"dev_2012_2021": r4(dev[f].notna().mean()), "2021": r4(ref21[f].notna().mean())}}
        for y in H1_YEARS:
            cur = h1[h1.year == y][f]
            r["coverage"][str(y)] = r4(cur.notna().mean()) if len(cur) else None
            p1 = P.psi(ref21[f], cur)
            p2 = P.psi(dev[f], cur)
            r[f"psi_{y}_vs_2021"] = {"psi": r4(p1[0]), "psi_values": r4(p1[1])}
            r[f"psi_{y}_vs_dev"] = {"psi": r4(p2[0]), "psi_values": r4(p2[1])}
        p3 = P.psi(h1[h1.year == 2023][f], h1[h1.year == 2024][f])
        r["psi_2024_vs_2023"] = {"psi": r4(p3[0]), "psi_values": r4(p3[1])}
        out[f] = r
    flags = {}
    for lvl, thr in (("major", P.PSI_MAJOR), ("moderate", P.PSI_MODERATE)):
        flags[lvl] = {str(y): sorted(f for f, r in out.items() if (r[f"psi_{y}_vs_dev"]["psi"] or 0) >= thr and
                                     (lvl == "major" or (r[f"psi_{y}_vs_dev"]["psi"] or 0) < P.PSI_MAJOR)) for y in H1_YEARS}
    collapse = {str(y): sorted(f for f, r in out.items() if (r["coverage"]["dev_2012_2021"] or 0) >= COLLAPSE_DEV_MIN and
                               (r["coverage"][str(y)] or 0) < COLLAPSE_RATIO * r["coverage"]["dev_2012_2021"]) for y in H1_YEARS}
    return {"features": out, "flags_vs_dev": flags, "coverage_collapse": collapse,
            "thresholds": {"psi_moderate": P.PSI_MODERATE, "psi_major": P.PSI_MAJOR, "collapse_dev_min": COLLAPSE_DEV_MIN,
                           "collapse_ratio": COLLAPSE_RATIO}}


def date_checks(S, today):
    st = f"{TID}__status"
    out = {}
    h = S[S.year.isin(H1_YEARS)]
    out["t_is_year_end"] = bool((h.t == h.year.astype(str) + "-12-31").all())
    we = pd.to_datetime(h[f"{TID}__window_end"])
    out["window_end_is_t_plus_12m"] = bool((we == pd.to_datetime(h.t) + pd.DateOffset(months=12)).all())
    c = h[h[st] == "complete"]
    av = pd.to_datetime(c[f"{TID}__available"])
    out["complete_available_after_t"] = bool((av > pd.to_datetime(c.t)).all())
    out["complete_available_le_today"] = bool((av <= pd.Timestamp(today)).all())
    out["complete_available_range"] = {str(y): [str(g.min().date()), str(g.max().date())] for y, g in av.groupby(c.year)} if len(c) else {}
    out["incomplete_window_rows"] = int((h[st] == "incomplete_window").sum())
    out["all_ok"] = all(v for k, v in out.items() if isinstance(v, bool))
    return out


def uniqueness(panel, S):
    h = panel[panel.year.isin(H1_YEARS)]
    out = {"panel_cik_t_unique": bool(not panel.duplicated(["cik", "t"]).any()), "states_cik_t_unique": bool(not S.duplicated(["cik", "t"]).any()),
           "cik_unique_per_cohort": bool(not h.duplicated(["cik", "year"]).any()), "years": sorted(map(int, panel.year.unique())),
           "no_2022": bool(2022 not in set(panel.year)), "states_match_panel": len(S) == len(panel)}
    out["all_ok"] = all(v for k, v in out.items() if isinstance(v, bool))
    return out


# ---------------------------------------------------------------- SHA
def sha_report():
    """Užšaldyti duomenys, E1 registruoti failai, užšaldytas kodas, E2 manifestas ir modelių failai, V6.2–V6.4 kodo grandinė."""
    from . import experiments_v65b as X
    rep = X.sha_report()
    rep["registered_e1"] = {p: {"expected": s, "actual": V.sha256(p)} for p, s in E2.REGISTERED.items()}
    rep["frozen_code"] = {p: {"expected": s, "actual": V.sha256(p)} for p, s in E2.FROZEN_CODE.items()}
    rep["pipeline_code"] = {p: {"expected": s, "actual": V.sha256(p)} for p, s in PIPELINE_CODE.items()}
    rep["all_match"] = bool(rep["all_match"] and all(v["expected"] == v["actual"] for k in ("registered_e1", "frozen_code", "pipeline_code")
                                                     for v in rep[k].values()))
    rep["e2_manifest"] = {"expected": E2_MANIFEST_SHA, "actual": V.sha256(E2_MANIFEST)}
    man = json.load(open(E2_MANIFEST))
    rep["e2_model_files"] = {n: {"expected": m["file_sha256"], "actual": V.sha256(os.path.join("out_v6", m["file"]))}
                             for n, m in man["models"].items() if "file" in m}
    rep["targets_v63_file"] = {"expected": V.TARGETS_V63_SHA, "actual": V.sha256(TARGETS_V63)}
    rep["all_match"] = bool(rep["all_match"] and rep["e2_manifest"]["expected"] == rep["e2_manifest"]["actual"]
                            and all(v["expected"] == v["actual"] for v in rep["e2_model_files"].values()))
    return rep


def model_features():
    fl = json.load(open(FEATURE_LISTS))
    return sorted({f for v in fl.values() for f in v["features"]})


# ---------------------------------------------------------------- pagrindinis
def build(sealed_dir=SEALED, out_dir=OUT):
    """Visada įrašo suvestinę (ir klaidos atveju); kritinės patikros nepraėjus – užantspauduoti failai neįrašomi."""
    import traceback
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    try:
        res = _build(sealed_dir, out_dir, res)
    except Exception as e:                                         # klaida = NO-GO; suvestinė vis tiek įrašoma
        res["error"] = f"{type(e).__name__}: {e}"
        res["traceback"] = traceback.format_exc()[-4000:]
        res.setdefault("critical", {})["no_error"] = False
        res["critical_all_ok"] = False
        res["finished"] = now()
    try:
        assert_no_label_info(res)
    except AssertionError as e:
        res = {"error": f"suvestinė neįrašyta: {e}", "critical_all_ok": False, "critical": {"label_info_guard": False}}
    json.dump(res, open(os.path.join(out_dir, "e3_summary.json"), "w"), ensure_ascii=False, indent=1, default=str)
    return res


def _build(sealed_dir, out_dir, res):
    from v2 import guards as G2
    from v4 import features_v4 as F4M
    from v4 import run_v4 as R4
    from v5 import features_v5 as F5
    from . import features_v6 as FV
    from . import nt_filings as NT
    from .experiments_v65b import FORBIDDEN_FEATURES
    today = dt.date.today()
    res.update({"stage": "H1 E3 – H1 požymiai ir būsenos (etiketės užantspauduotos)", "started": now(), "today": today.isoformat(),
           "owner_approval": "PATVIRTINU IPW nuokrypį su išlygomis ir E3 – GO (2026-12-10 18:49 Europe/Vilnius)",
           "cohorts": H1_YEARS, "repro_cohort": REPRO_YEAR, "target": TID, "predictions_computed": False, "labels_read": False})
    with SealedReadGuard() as guard:
        res["sha_before"] = sha_report()
        if not res["sha_before"]["all_match"]:
            raise SystemExit("užšaldytų / registruotų artefaktų SHA nesutampa – E3 nevykdomas")
        feats = model_features()
        g = G2.Guards()
        F4M.biz_label = lambda *a, **k: None                       # kaip V6.2: tikslai lentelės procese neskaičiuojami
        F5.extend_xbrl()
        FV.extend_xbrl()
        D = R4.load(today, g)
        res["data_version"] = "e3-" + D["data_version"]
        res["data_sources"] = {k: {kk: v.get(kk) for kk in ("sha256", "bytes", "downloaded_at", "url") if kk in v} for k, v in D["man"].items()}
        log("duomenys įkelti", res["data_version"])
        panel, ev, filings, info = build_panel(D, today, g)
        res["panel_info"] = {k: v for k, v in info.items() if k != "provenance"}
        panel = roundtrip(panel)
        log("lentelė", len(panel), panel.year.value_counts().to_dict())
        S, L, prov = compute_states(panel, D, today)
        log("būsenos", len(S))

        # ---- atkuriamumas (2021)
        v62 = pd.read_csv(PANEL_V62, low_memory=False)
        a21, b21 = panel[panel.year == REPRO_YEAR], v62[v62.year == REPRO_YEAR]
        crit_cols = feats + ["pfq", "sector_hist", "fin_class"]
        res["R1_R2_panel_2021"] = compare_frames(a21, b21, crit_cols)
        other = sorted(set(a21.columns) & set(b21.columns) - set(crit_cols) - {"cik", "t"})
        oth = compare_frames(a21, b21, other)
        res["panel_2021_noncritical"] = {"columns_compared": len(other), "failing_columns": oth["failing_columns"],
                                         "detail": {c: oth["columns"][c] for c in oth["failing_columns"]}}
        T63 = pd.read_csv(TARGETS_V63, low_memory=False)
        S21 = roundtrip(S[S.year == REPRO_YEAR].merge(L, on=["cik", "t"]))        # 2021 – kūrimo kohorta (etiketės leidžiamos)
        tcols = ["fin_class_hist"] + [f"{TID}__{k}" for k in ("status", "exit_type", "available", "window_end")] + [TID]
        res["R3_targets_2021"] = compare_frames(S21, T63[T63.year == REPRO_YEAR], tcols)
        S64 = pd.read_csv(STATES_V64, low_memory=False)
        res["R4_states_2021"] = compare_frames(S21, S64[S64.year == REPRO_YEAR], [f"{TID}__status_v64"])
        del S21
        for k in ("R1_R2_panel_2021", "R3_targets_2021", "R4_states_2021"):
            x = res[k]
            log("atkuriamumas", k, x["all_ok"], {"rows_a": x["rows_a"], "rows_b": x["rows_b"], "only_a": x["only_a"], "only_b": x["only_b"],
                                                 "failing": len(x["failing_columns"])})

        # ---- PIT, datos, unikalumas, kokybė
        nt, seen = NT.parse_zip(D["man"]["submissions"]["path"], sorted(set(panel.cik.astype(int))))
        res["pit"] = pit_checks(panel, D, ev, filings, nt, seen, set(feats))
        res["dates"] = date_checks(S, today)
        res["uniqueness"] = uniqueness(panel, S)
        h1p = panel[panel.year.isin(H1_YEARS)]
        n21 = int((panel.year == REPRO_YEAR).sum())
        res["quality"] = {"rows": {str(y): int((panel.year == y).sum()) for y in YEARS_E3},
                          "row_ratio_vs_2021": {str(y): r4((panel.year == y).sum() / max(1, n21)) for y in H1_YEARS},
                          "missing_model_features": sorted(set(feats) - set(panel.columns)),
                          "forbidden_in_panel": sorted((set(FORBIDDEN_FEATURES) & set(feats)) | (FORBIDDEN_IN_FEATURES & set(panel.columns)))}
        res["quality"]["rows_ok"] = all(ROW_RATIO[0] <= v <= ROW_RATIO[1] for v in res["quality"]["row_ratio_vs_2021"].values())
        dev = v62.merge(T63[["cik", "t", f"{TID}__status"]], on=["cik", "t"])
        dev = dev[~dev[f"{TID}__status"].isin(NOT_ELIGIBLE)]
        h1el = h1p.merge(S[["cik", "t", f"{TID}__status"]], on=["cik", "t"])
        h1el = h1el[~h1el[f"{TID}__status"].isin(NOT_ELIGIBLE)]
        res["drift"] = drift(dev, h1el, feats)
        res["availability"] = availability(S[S.year.isin(H1_YEARS)], panel)
        dev_states = S64.merge(T63[["cik", "t", f"{TID}__status"]], on=["cik", "t"], suffixes=("", "_t"))
        res["availability_dev_context"] = {int(y): {"eligible": int(len(z)), "availability": r4((z[f"{TID}__status"] == "complete").mean()),
                                                    "acquired_unknown": r4((z[f"{TID}__status_v64"] == "acquired_unknown").mean())}
                                           for y, z in dev_states[~dev_states[f"{TID}__status"].isin(NOT_ELIGIBLE)].groupby("year")}
        res["s5_note"] = ("S5 prieinamumo slenkstis (≥ 70 %) pateiktas. S5 teigiamų / neigiamų (≥ 30 / ≥ 30) patikra NEATLIKTA – savininko "
                          "E3 sąlyga 5 draudžia klasių skaičius; ji atliekama E4 (`h1_stats.decide`, INSUFFICIENT EVIDENCE).")

        crit = {"R1_rowset_2021": res["R1_R2_panel_2021"]["rowset_ok"], "R2_features_2021": res["R1_R2_panel_2021"]["all_ok"],
                "R3_targets_2021": res["R3_targets_2021"]["all_ok"], "R4_states_2021": res["R4_states_2021"]["all_ok"],
                "PIT": res["pit"]["all_ok"], "D1_dates": res["dates"]["all_ok"], "U1_uniqueness": res["uniqueness"]["all_ok"],
                "Q1_features_present_no_forbidden": not res["quality"]["missing_model_features"] and not res["quality"]["forbidden_in_panel"],
                "Q2_row_counts": res["quality"]["rows_ok"],
                "Q3_no_coverage_collapse": not any(res["drift"]["coverage_collapse"].values())}

        # ---- užantspauduoti H1 failai (tik jei visos kritinės patikros praėjo)
        res["critical"] = crit
        res["critical_all_ok"] = all(crit.values())
        sealed = {}
        if res["critical_all_ok"]:
            h1S = S[S.year.isin(H1_YEARS)].reset_index(drop=True)
            h1L = L[L.cik.astype(str).add("|").add(L.t.astype(str)).isin(set(h1S.cik.astype(str) + "|" + h1S.t.astype(str)))]
            h1prov = [p for p in prov if int(p["t"][:4]) in H1_YEARS]
            sealed["panel"] = sealed_write(os.path.join(sealed_dir, "h1_panel.csv.gz"), csv_gz_bytes(h1p))
            sealed["states"] = sealed_write(os.path.join(sealed_dir, "h1_states.csv.gz"), csv_gz_bytes(h1S))
            sealed["labels"] = sealed_write(os.path.join(sealed_dir, "h1_labels_sealed.csv.gz"), csv_gz_bytes(h1L.reset_index(drop=True)))
            sealed["label_provenance"] = sealed_write(os.path.join(sealed_dir, "h1_label_provenance.jsonl.gz"),
                                                      E2.gz_bytes("\n".join(json.dumps(p, sort_keys=True, default=str) for p in h1prov).encode()))
            sealed["counts"] = {"panel_rows": int(len(h1p)), "states_rows": int(len(h1S)), "label_rows": int(len(h1L))}
        del L, prov
        res["sealed_files"] = sealed
        res["guards_v62"] = g.results[-40:]
        res["sha_after"] = sha_report()
        res["guard"] = {"opened_files": len(set(guard.opened)), "sealed_opened": sorted(p for p in set(guard.opened) if is_sealed(p))}
    res["critical"]["S1_sha_and_guard"] = bool(res["sha_after"]["all_match"] and not res["guard"]["sealed_opened"])
    res["critical_all_ok"] = all(res["critical"].values())
    res["finished"] = now()
    res["code"] = {p: V.sha256(p) for p in ("v6/h1_e3.py", "v6/run_v62.py", "v6/run_v63.py", "v6/targets_v6.py", "v6/survivorship_v64.py",
                                             "v6/features_v6.py", "v6/formulas.py", "v4/run_v4.py", "v5/run_stage2.py", "v3/dataset.py")}
    return res


def assert_no_label_info(res):
    """Suvestinėje neturi būti etikečių reikšmių ar klasių skaičių (tik 2021 kūrimo atkuriamumo palyginimas leidžiamas)."""
    txt = json.dumps({k: v for k, v in res.items() if k != "R3_targets_2021"}, default=str)
    for bad in ('"positive', '"pos"', '"neg"', "positive_rate", "scen_bankrupt", '"label"'):
        assert bad not in txt, f"suvestinėje rastas etikečių laukas: {bad}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "sha"])
    ap.add_argument("--sealed-dir", default=SEALED)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    if a.cmd == "sha":
        with SealedReadGuard():
            rep = sha_report()
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(rep, open(a.out, "w"), indent=1)
        print("SHA", "OK" if rep["all_match"] else "NESUTAMPA")
        return 0 if rep["all_match"] else 1
    res = build(a.sealed_dir, a.out)
    print("E3 kritinės patikros:", json.dumps(res["critical"], ensure_ascii=False))
    return 0 if res["critical_all_ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
