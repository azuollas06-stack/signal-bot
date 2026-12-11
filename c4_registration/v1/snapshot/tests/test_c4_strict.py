"""C4 S2 (savininko sprendimas 2026-12-11): griežta trūkstamų reikšmių semantika pagrindinė, užšaldyta – `__v62sem`.

Invariantas: griežta reikšmė = užšaldyta reikšmė ARBA NaN (niekada nauja / kitokia reikšmė).
"""
import copy
import math

import numpy as np
import pandas as pd
import pytest

from v7_pit_clean import build as B
from v7_pit_clean import registry as R
from v7_pit_clean import semantics_b as SB
from v7_pit_clean import strict as ST

KEYS = ST.FACT_STRICT + ST.AUX_STRICT


def A(k):
    """Griežtos (A) semantikos stulpelis: šešiems S2-B požymiams A išlaikyta `__strictA` (savininko sprendimas 2026-12-11)."""
    return k + SB.STRICT_A if k in SB.FEATURES else k


def _isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def _drop(cf, key):
    from v3 import xbrl as XB
    c = copy.deepcopy(cf)
    tags = {**XB.DURATION, **XB.INSTANT}[key]
    for tg in tags:
        c["facts"]["us-gaap"].pop(tg, None)
    return c


def _check_invariant(f):
    for k in KEYS:
        s, z = f.get(A(k)), f.get(k + ST.SUFFIX)
        assert k + ST.SUFFIX in f, k
        assert _isnan(s) or (not _isnan(z) and abs(s - z) <= 1e-12 * max(1.0, abs(z))), (k, s, z)


@pytest.mark.parametrize("burn", [False, True])
def test_all_inputs_present_strict_equals_frozen(burn):
    cf = R.rich_company()
    cf = R.burning(cf) if burn else cf
    f = R._feat(cf)
    _check_invariant(f)
    for k in ST.FACT_STRICT:
        if not _isnan(f[k + ST.SUFFIX]):
            assert not _isnan(f[k]), f"{k}: visos įvestys yra, griežta neturi būti NaN"


@pytest.mark.parametrize("burn", [False, True])
@pytest.mark.parametrize("key", ["capex", "da", "sti", "inventory", "st_borrow", "debt_cur", "debt", "cash", "equity", "debt_due_12m"])
def test_invariant_holds_after_removing_any_input(key, burn):
    cf = R.rich_company()
    cf = R.burning(cf) if burn else cf
    _check_invariant(R._feat(_drop(cf, key)))


@pytest.mark.parametrize("key,feats", [
    ("capex", ["fcf_margin", "fcf_margin_chg", "fcf_conv", "cash_runway_y"]),
    ("da", ["ebitda_g", "ebitda_margin_chg", "netdebt_ebitda", "fcf_conv"]),
    ("sti", ["cash_runway_y", "netdebt_ebitda", "roic", "debt_due12_to_cash"]),
    ("inventory", ["quick_ratio"]),
    ("st_borrow", ["debt_equity", "no_debt", "netdebt_ebitda", "roic"]),
])
def test_missing_input_gives_nan_where_frozen_imputed_zero(key, feats):
    f = R._feat(_drop(R.rich_company(), key))
    for k in feats:
        assert _isnan(f[A(k)]), (key, k, f[A(k)])
        assert not _isnan(f[k + ST.SUFFIX]), f"{k}: užšaldyta semantika turėjo duoti reikšmę (imputacija 0)"


def test_burn_to_cash_and_runway_strict_for_burning_company():
    cf = R.burning(R.rich_company())
    f = R._feat(cf)
    assert not _isnan(f["burn_to_cash"]) and f["burn_to_cash"] == f["burn_to_cash__v62sem"]
    g = R._feat(_drop(cf, "sti"))
    assert _isnan(g["burn_to_cash"]) and _isnan(g["runway_burn_y"]) and _isnan(g[A("cash_runway_y")])
    assert not _isnan(g["burn_to_cash__v62sem"]) and not _isnan(g["runway_burn_y__v62sem"])
    h = R._feat(_drop(cf, "capex"))
    assert _isnan(h["burn_to_cash"]) and not _isnan(h["burn_to_cash__v62sem"])


def test_interactions_main_from_strict_and_variant_from_frozen():
    df = pd.DataFrame({"rev_g": [0.3, 0.3], "fcf_margin": [np.nan, 0.1], "fcf_margin__v62sem": [0.2, 0.1],
                       "burn_to_cash": [np.nan, 0.0], "burn_to_cash__v62sem": [10.0, 0.0],
                       "runway_burn_y": [np.nan, np.nan], "runway_burn_y__v62sem": [0.5, np.nan],
                       "fcf_positive": [0.0, 1.0], "accruals": [0.1, 0.1]})
    I = B.interactions(df)
    assert _isnan(I.loc[0, "growth_x_profitable"]) and I.loc[0, "growth_x_profitable__v62sem"] == pytest.approx(0.3)
    assert _isnan(I.loc[0, "burn_x_low_runway"]) and I.loc[0, "burn_x_low_runway__v62sem"] == pytest.approx(10.0)
    assert I.loc[1, "growth_x_profitable"] == I.loc[1, "growth_x_profitable__v62sem"]
    assert I.loc[1, "burn_x_low_runway"] == 0.0


def test_required_inputs_documented_for_every_strict_feature():
    for k in ST.FACT_STRICT + ST.AUX_STRICT + ST.INTER_STRICT + ST.FSN_STRICT:
        assert ST.REQUIRED_INPUTS.get(k), k


def test_feature_version_bumped():
    assert B.FEATURE_VERSION == "pit_clean_v3"
