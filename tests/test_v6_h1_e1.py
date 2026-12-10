"""H1 E1: užregistruoti failai nekeičiami (SHA = E1 manifestas). Pakeitimas = nauja registracija."""
import hashlib
import json
import os

from v6.h1_guard import REPO

MAN = os.path.join(REPO, "out_v6", "h1_registration", "e1_manifest.json")


def _sha(p):
    return hashlib.sha256(open(os.path.join(REPO, p), "rb").read()).hexdigest()


def test_registered_files_unchanged_since_e1():
    m = json.load(open(MAN))
    for p, v in m["registered_files"].items():
        assert _sha(p) == v["sha256"], f"{p} pakeistas po E1"
    assert m["registered_files"]["v6/h1_stats.py"]["sha256"].startswith("236f53ef")
    assert m["registered_files"]["INVESTAI_H1_PREREGISTRATION_DRAFT.md"]["sha256"].startswith("b7f6cbb6")


def test_e1_evidence_and_frozen_artifacts_unchanged():
    m = json.load(open(MAN))
    for p, h in m["evidence_files"].items():
        if p.endswith("h1_readiness_audit.json") or p.endswith("READINESS.md"):
            continue                                                  # gyvi audito / ataskaitos failai (papildomi)
        assert _sha(p) == h, p
    from v6 import h1_readiness as HR
    for k, p in HR.FILES.items():
        assert _sha(p) == m["frozen_artifacts"][k], k
