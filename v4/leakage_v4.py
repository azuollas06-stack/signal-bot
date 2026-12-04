"""V4 papildomos apsaugos (be V3 apsaugų, kurios kviečiamos taip pat)."""
import hashlib
import json
import os

import numpy as np
import pandas as pd

from v3 import leakage_tests as LT3

from . import features_v4 as F
from . import settings as S
from . import snapshots_v4 as SN


def prereg_unchanged(g):
    start = json.load(open(os.path.join(os.path.dirname(__file__), "START.json")))
    h = hashlib.sha256(open(S.PREREG, "rb").read()).hexdigest()
    g.check("išankstinė registracija nepakeista nuo įregistravimo (SHA-256 = START.json)", h == start["preregistration_sha256"],
            {"now": h[:16], "registered": start["preregistration_sha256"][:16]})


def v3_snapshots_unchanged(g):
    start = json.load(open(os.path.join(os.path.dirname(__file__), "START.json")))
    bad = []
    for name, sha in start["v3_snapshots_sha256"].items():
        p = os.path.join("prediction_snapshots", name)
        if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != sha:
            bad.append(name)
    g.check("V3 snapshot'ai nepakeisti (SHA-256 = V4 pradžios būsena)", not bad, {"changed_or_missing": bad})
    LT3.snapshots_immutable(g)


def v4_snapshots_unchanged(g):
    v = SN.verify_manifest()
    g.check("V4 snapshot'ai nekeičiami", not v["changed_or_missing"], v)


def size_groups_pit(g, df, n=200):
    """Kvintilis turi priklausyti tik nuo tos pačios datos kapitalizacijų: perskaičiuojama atsitiktinei imčiai."""
    rng = np.random.default_rng(S.SEED)
    bad = 0
    for t in rng.choice(df.t.unique(), size=min(5, df.t.nunique()), replace=False):
        d = df[df.t == t]
        q = pd.qcut(d.mcap.rank(method="first"), S.N_Q, labels=False).astype(int)
        bad += int((q.values != d.szq.values).sum())
    g.check("dydžio grupės skaičiuojamos kiekvienai datai atskirai, tik iš tos dienos kapitalizacijos", bad == 0, {"mismatches": bad})


def no_size_in_primary(g):
    leak = [f for f in F.NON_SIZE if f in F.SIZE]
    g.check("pirminio modelio požymiuose nėra log_mcap ir liq", not leak, {"found": leak})


def within_q_uses_same_date(g, df, feat="rev_g"):
    """B požymis = procentilis (data × kvintilis) viduje: perskaičiuota reikšmė turi sutapti."""
    d = df[df.t == df.t.max()]
    re = d.groupby("szq")[feat].rank(pct=True)
    diff = float(np.nanmax(np.abs(re.values - d[feat + "__b"].values))) if len(d) else 0.0
    g.check("B požymiai skaičiuojami tik iš tos pačios datos ir dydžio grupės", diff < 1e-9, {"max_abs_diff": diff})


def no_holdout(g, *frames):
    n = sum(int((f.year == S.HOLDOUT_YEAR_V2).sum()) for f in frames if f is not None and len(f) and "year" in f)
    g.check("2022 m. V2 holdout nenaudojamas jokiame V4 vertinime", n == 0, {"rows_2022": n})


def labels_not_features(g):
    bad = [f for f in F.ALL if f in ("biz_g4", "biz25", "S1", "S2", "S3", "r36", "m36", "r60", "y3x36", "y5x36", "y10x60")]
    g.check("tikslai (verslo augimas, išgyvenimas, grąža) nenaudojami kaip požymiai", not bad, {"found": bad})


def survival_label_complete(g, dfS, today):
    import datetime as dt
    lab = dfS[dfS.S2.notna()]
    late = int(sum(dt.date(int(y) + 3, 12, 31) > today for y in lab.year))
    g.check("išgyvenimo tikslas tik pasibaigusiems 36 mėn. langams", late == 0, {"open_windows": late})
