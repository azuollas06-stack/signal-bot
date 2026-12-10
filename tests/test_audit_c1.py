"""Auditas C1: griežto PIT `n_quarters_hist` prototipas (užšaldyta formulė + faktai filed ≤ t) ir užšaldyto kodo elgsena.
Prototipas niekur nenaudojamas; užšaldytas `v6/features_v6.py` nekeičiamas (SHA tikrinamas)."""
import json
import os

import pytest

from v6 import audit_c1 as C
from v6 import h1_e2 as E2

T = "2023-12-31"


def q(*rows):
    return {"q": {"rev": [(e, 1.0, f, "Revenues") for e, f in rows]}, "ttm": {}, "inst": {}}


@pytest.mark.parametrize("name,s,orig,pit", [
    ("visi pateikti iki t", q(("2023-06-30", "2023-08-05"), ("2023-09-30", "2023-11-05")), 2.0, 2.0),
    ("visi pateikti po t (nutekėjimas: 0 vs NaN)", q(("2023-09-30", "2024-02-10"), ("2024-03-31", "2024-05-10")), 0.0, None),
    ("duomenų nėra", {"q": {}, "ttm": {}, "inst": {}}, None, None),
    ("daliniai: dalis iki t, dalis po t", q(("2023-06-30", "2023-08-05"), ("2023-09-30", "2024-02-10")), 1.0, 1.0),
    ("paskelbimo data = t", q(("2023-09-30", "2023-12-31")), 1.0, 1.0),
    ("paskelbimo data = t + 1 d.", q(("2023-09-30", "2024-01-01")), 0.0, None),
    ("laikotarpis po t, pateikta po t", q(("2024-03-31", "2024-05-01"), ("2023-06-30", "2023-08-01")), 1.0, 1.0),
])
def test_prototype_cases(name, s, orig, pit):
    assert C.n_quarters_hist_original(s, T) == orig, name
    assert C.n_quarters_hist_pit(s, T) == pit, name
    if pit is not None:
        assert pit == orig                                   # skiriasi TIK „0 vs NaN“ atveju


def test_frozen_feature_code_unchanged():
    assert E2.V.sha256("v6/features_v6.py") == E2.FROZEN_CODE["v6/features_v6.py"]


@pytest.mark.skipif(not os.path.exists("out_audit/c1_model_equivalence.json"), reason="audito rezultatas neįrašytas")
def test_recorded_equivalence_matches_frozen_models():
    """Užfiksuotas rezultatas: XGBoost visuose skaidymuose 0 ir NaN siunčia skirtingomis šakomis (C1 keistų įvesties semantiką)."""
    r = json.load(open("out_audit/c1_model_equivalence.json"))
    assert r["manifest_sha256"] == "dc6eee5fa90ff1b67629305f30500f21e285bd0d38baf6df72ba753a744a7c08"
    m = r["models"]
    assert m["xgb"]["splits"] > 0 and m["xgb"]["equivalent"] == 0 and m["xgb"]["empirical"]["max_abs_diff"] > 0.05
    assert m["lgbm"]["equivalent_all"] and m["cat"]["equivalent_all"] and not m["hgb"]["equivalent_all"]
    assert not m["xgb_ab1_istorija"]["uses_feature"] and not m["pars_logit"]["uses_feature"]
    assert not m["ipw_availability"]["equivalent_all"]
