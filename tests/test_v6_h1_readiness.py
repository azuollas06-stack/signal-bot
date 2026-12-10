"""H1 pasirengimas: užantspauduotų H1 failų negalima skaityti audito metu; auditas naudoja tik metaduomenis; juodraštis turi
privalomus teiginius. Testai NEATVERIA jokių H1 rezultatų (apsauga kelia klaidą prieš atidarymą)."""
import builtins
import gzip
import json
import os

import pandas as pd
import pytest

from v6 import h1_readiness as HR
from v6.h1_guard import REPO, SealedPathError, SealedReadGuard, is_sealed

SNAP = os.path.join(REPO, "prediction_snapshots", "2023-12-31_future_cohort.csv")


@pytest.mark.parametrize("path,sealed", [
    ("prediction_snapshots/2023-12-31_future_cohort.csv", True),
    ("prediction_snapshots/v4/2023-12-31_confirmatory.csv", True),
    ("out_v6/h1/sealed/labels.csv.gz", True),
    ("work_h1/features.csv", True),
    ("research_registry/MO_764180/2026-12-05/report.json", True),
    ("out_v6/stage9/h1_targets.csv", True),
    ("out_v6/stage3/targets_v6.csv.gz", False),
    ("out_v6/stage2/h1_audit.json", False),
    ("INVESTAI_H1_PREREGISTRATION_DRAFT.md", False),
])
def test_sealed_classification(path, sealed):
    assert is_sealed(os.path.join(REPO, path)) is sealed


def test_guard_blocks_all_read_paths_and_restores():
    orig = builtins.open
    with SealedReadGuard() as g:
        with pytest.raises(SealedPathError):
            open(SNAP)
        with pytest.raises(SealedPathError):
            pd.read_csv(SNAP, nrows=1)
        with pytest.raises(SealedPathError):
            gzip.open(os.path.join(REPO, "out_v6", "h1", "sealed", "labels.csv.gz"))
        assert not any(is_sealed(os.path.join(REPO, p)) for p in g.opened)
    assert builtins.open is orig


def test_readiness_audit_reads_no_sealed_file_and_reports_no_h1_outcomes():
    r = HR.audit()
    assert r["sealed_files_opened"] == [] and r["files_opened_during_audit"]
    assert not any(is_sealed(os.path.join(REPO, p)) for p in r["files_opened_during_audit"])
    assert all(r["frozen_checks"].values())
    i = r["independence"]
    assert i["targets_v63_years"] == [2012, 2021] and not i["targets_v63_has_h1_or_2022"] and i["v65b_max_test_year"] == 2021
    assert i["experiment_log_cohort_years_max"] <= 2021 and i["experiment_log_h1_date_strings"] == 0
    assert r["h1_sample"]["status"].startswith("UNKNOWN")
    assert r["maturity"]["hg_biz_g12_v1"]["2024-12-31"]["status"] == "MATURE"
    assert r["maturity"]["hg_biz_g36_v1"]["2023-12-31"]["status"] == "NOT_MATURE"
    h1_txt = json.dumps({k: r[k] for k in ("h1_sample", "maturity")}).lower()
    assert "auc" not in h1_txt and "precision" not in h1_txt and "positives" not in h1_txt   # jokių H1 rezultatų metrikų
    assert set(r["h1_sample"]["dev_projection_not_h1_data"]) == {"hg_biz_g12_v1", "qv_q12_v1"}  # tik kūrimo projekcija


def test_audit_fails_if_it_would_touch_sealed_file(monkeypatch):
    monkeypatch.setitem(HR.FILES, "x", "prediction_snapshots/2023-12-31_future_cohort.csv")
    with pytest.raises(SealedPathError):
        HR.audit()


def test_preregistration_draft_has_required_statements():
    s = open(os.path.join(REPO, "INVESTAI_H1_PREREGISTRATION_DRAFT.md")).read()
    for phrase in ("JUODRAŠTIS", "RIBOTA IŠORINĖ LAIKO VALIDACIJA", "2023-12-31", "2024-12-31", "≥ 4", "ACCEPTED", "NOT PROVEN",
                   "INSUFFICIENT EVIDENCE", "akcijų grąž", "visoje rinkoje", "b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c",
                   "c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd", "184a507", "užantspauduot"):
        assert phrase in s, phrase
