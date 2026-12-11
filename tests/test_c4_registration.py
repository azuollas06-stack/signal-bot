"""C4 registracija v1 (UŽŠALDYTA, 2026-12-11T14:06:00Z). Šie testai neleidžia tyliai pakeisti registracijos, jos įrodymų ar
metodiką apibrėžiančio kodo. Jei testas nepavyksta – reikia NAUJOS registracijos versijos (c4_registration/v2/) su savininko leidimu,
o ne šio testo keitimo."""
import hashlib
import json

import pytest

MANIFEST = "c4_registration/v1/C4_REGISTRATION_v1_MANIFEST.json"
MANIFEST_SHA256 = "d0369ab50521e62db4d2fd0a5b9e29c36859fe31eb712dc6989f04021afbd7ea"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def man():
    return json.load(open(MANIFEST))


def test_manifest_unchanged():
    assert sha(MANIFEST) == MANIFEST_SHA256


@pytest.mark.parametrize("path", sorted(json.load(open(MANIFEST))["files"]))
def test_registered_file_unchanged(path):
    assert sha(path) == man()["files"][path]["sha256"], f"{path} pakeistas po registracijos v1 – reikia naujos versijos"


def test_registration_identity():
    from v7_pit_clean import build as B
    from v7_pit_clean import evaluate as EV
    m = man()
    assert m["status"] == "REGISTERED, FROZEN" and m["registration_timestamp_utc"] == "2026-12-11T14:06:00Z"
    assert m["feature_version"] == B.FEATURE_VERSION == "pit_clean_v3" and m["evaluation_adapter"] == EV.ADAPTER_VERSION
    assert all(v == "NO-GO" for v in m["gates_after_freeze"].values())
    doc = open("c4_registration/v1/INVESTAI_C4_REGISTRATION_v1.md").read()
    assert "UŽREGISTRUOTA IR UŽŠALDYTA" in doc and "Priedas D" in doc and "Priedas E" in doc and "Priedas F" in doc


def test_inventory_reproducible_from_frozen_coverage():
    from v7_pit_clean import evaluate as EV
    cov = json.load(open("c4_registration/v1/snapshot/out_c4/c4_feature_coverage.json"))
    meta = EV.c4_meta(cov)
    for tid, h in man()["holm"].items():
        inv = EV.inventory(tid, meta)
        assert inv["n"] == h["registered_hypotheses"] == 191 and inv["m_used"] == h["m_used"] == 196
        assert hashlib.sha256("\n".join(x["id"] for x in inv["hypotheses"]).encode()).hexdigest() == h["ordered_ids_sha256"]
