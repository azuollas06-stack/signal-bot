"""C4 rinkinio rašymo komanda – tik sintetiniai duomenys (tikras rinkinys – 4 etapas, atskiras leidimas)."""
import hashlib
import json
import math
import zipfile

import numpy as np
import pandas as pd
import pytest

from v7_pit_clean import dataset as D
from v7_pit_clean import registry as R
from v7_pit_clean import semantics_b as SB
from v7_pit_clean import strict as ST
from v7_pit_clean import verify as VF

YEARS = range(2012, 2022)


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    cfs = {1: R.rich_company(), 2: R.burning(R.rich_company())}
    with zipfile.ZipFile(work / "companyfacts.zip", "w") as z:
        for c, cf in cfs.items():
            z.writestr(f"CIK{c:010d}.json", json.dumps({**cf, "cik": c}))
    sub = {"cik": "1", "filings": {"recent": {"accessionNumber": ["a1", "a2"], "form": ["8-K", "NT 10-K"],
                                              "filingDate": ["2019-03-01", "2020-04-01"], "acceptanceDateTime": ["", ""],
                                              "reportDate": ["2019-02-27", ""], "items": ["1.01,9.01", ""], "primaryDocument": ["a", "b"]},
                                   "files": []}}
    with zipfile.ZipFile(work / "submissions.zip", "w") as z:
        z.writestr("CIK0000000001.json", json.dumps(sub))
        z.writestr("CIK0000000002.json", json.dumps({**sub, "cik": "2", "filings": {"recent": {k: [] for k in sub["filings"]["recent"]}, "files": []}}))
    fsn = tmp_path / "fsn"
    fsn.mkdir()
    pd.DataFrame({"cik": [1], "adsh": ["x"], "form": ["10-K"], "filed": ["2019-03-01"], "period": ["2018-12-31"], "rev_top1_pct": [0.3],
                  "rev_n_ge10": [1], "rev_named_sum": [0.3], "rev_unnamed_max": [np.nan], "ar_top1_pct": [np.nan], "disclosure": [True],
                  "any_conc_item": [True]}).to_csv(fsn / "fsn_conc_2019q1.csv.gz", index=False)
    panel = pd.DataFrame([{"cik": c, "t": f"{y}-12-31", "year": y} for y in YEARS for c in (1, 2, 3)])
    pp = tmp_path / "panel.csv.gz"
    panel.to_csv(pp, index=False)
    man = {"archive_id": "NOT_ARCHIVED – testas", "data_version": "test",
           "files": {f: {"sha256": _sha(work / f)} for f in D.SOURCE_FILES}}
    mp = tmp_path / "manifest.json"
    mp.write_text(json.dumps(man))
    monkeypatch.setenv("V6_PANEL", str(pp))
    monkeypatch.setenv("V5_FSN_DIR", str(fsn))
    monkeypatch.setattr(VF, "PANEL", str(pp))
    return {"work": str(work), "manifest": str(mp), "parts": str(tmp_path / "parts"), "out": str(tmp_path / "ds"), "tmp": tmp_path}


def test_unarchived_source_refused_without_test_override(env, monkeypatch):
    monkeypatch.delenv("C4_ALLOW_UNARCHIVED", raising=False)
    with pytest.raises(RuntimeError, match="nearchyvuotas"):
        D.check_source(env["manifest"], env["work"])


def test_sha_mismatch_refused(env, monkeypatch):
    monkeypatch.setenv("C4_ALLOW_UNARCHIVED", "1")
    m = json.load(open(env["manifest"]))
    m["files"]["companyfacts.zip"]["sha256"] = "0" * 64
    json.dump(m, open(env["manifest"], "w"))
    with pytest.raises(RuntimeError, match="SHA-256 nesutampa"):
        D.check_source(env["manifest"], env["work"])


def test_years_outside_dev_refused(env, monkeypatch):
    monkeypatch.setenv("C4_ALLOW_UNARCHIVED", "1")
    with pytest.raises(AssertionError):
        D.facts(2023, env["manifest"], env["work"], env["parts"])


def test_end_to_end_dataset(env, monkeypatch):
    monkeypatch.setenv("C4_ALLOW_UNARCHIVED", "1")
    for y in YEARS:
        g = D.facts(y, env["manifest"], env["work"], env["parts"])
        assert g["passed"] and g["no_companyfacts"] == 1
    assert D.events(env["manifest"], env["work"], env["parts"])["passed"]
    man = D.assemble(env["parts"], env["manifest"], env["out"])
    df = pd.read_csv(f"{env['out']}/{D.OUT_FILE}")
    assert man["rows"] == len(df) == 30 and man["test_override_unarchived"] is True
    assert _sha(f"{env['out']}/{D.OUT_FILE}") == man["sha256"]
    model, variants = D.columns()
    assert set(model) <= set(df.columns) and len(model) == 115
    # jokių nuo kapitalizacijos priklausomų stulpelių
    for c in ("mcap", "log_mcap", "ps", "earn_yield", "fcf_yield", "bm", "ev_sales", "ebitda_ev", "eq_issue_mcap"):
        assert c not in df.columns
    # S2 invariantas rinkinyje (griežta A: šešiems S2-B požymiams – `__strictA`)
    for k in ST.FACT_STRICT + ST.AUX_STRICT + ST.INTER_STRICT:
        a, b = df[k + SB.STRICT_A if k in SB.FEATURES else k], df[k + ST.SUFFIX]
        assert ((a.isna()) | ((a - b).abs() <= 1e-12 * b.abs().clip(lower=1))).all(), k
    # S2 variantas B: A ≠ NaN ⇒ B = A; B ir V6.2 ≠ NaN ⇒ B = V6.2; būsenų stulpeliai yra
    for k in SB.FEATURES:
        a, b, z = df[k + SB.STRICT_A], df[k], df[k + SB.V62]
        assert (a.isna() | ((b - a).abs() <= 1e-12 * a.abs().clip(lower=1))).all(), k
        assert (b.isna() | z.isna() | ((b - z).abs() <= 1e-12 * z.abs().clip(lower=1))).all(), k
        assert f"__b_status_{k}" in df.columns
    for c in ("sti", "debt", "debt_cur", "st_borrow"):
        assert set(df[f"__b_comp_{c}"].dropna()) <= set(SB.STATUSES)
    # įmonė be companyfacts – faktų požymiai NaN, ne 0
    m3 = df[df.cik == 3]
    assert m3["fcf_margin"].isna().all() and (m3["__status"] == "no_companyfacts").all()
    # 8-K: CIK 3 nėra submissions → NaN; CIK 2 yra, įvykių nėra → 0
    assert df.loc[df.cik == 3, "k8_total_365d"].isna().all() and (df.loc[df.cik == 2, "k8_total_365d"] == 0).all()
    # FS&Notes: no_data → NaN pagrindinė, 0 – v62sem
    r = df[(df.cik == 2) & (df.year == 2019)].iloc[0]
    assert math.isnan(r["conc_disclosed"]) and r["conc_disclosed__v62sem"] == 0.0
    assert man["gates"]["events"]["passed"] and all(g["passed"] for g in man["gates"]["facts"].values())


def test_assemble_refuses_missing_years(env, monkeypatch):
    monkeypatch.setenv("C4_ALLOW_UNARCHIVED", "1")
    D.facts(2021, env["manifest"], env["work"], env["parts"])
    D.events(env["manifest"], env["work"], env["parts"])
    with pytest.raises(SystemExit, match="trūksta metų"):
        D.assemble(env["parts"], env["manifest"], env["out"])
