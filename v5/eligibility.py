"""Strategijų tinkamumas (D4, D5) – tik tinkamumas, jokio rikiavimo.

Būsena kiekvienai (įmonė, data, strategija):
  INELIGIBLE             – žinoma reikšmė neatitinka ribos arba bankas / draudikas (D5)
  INSUFFICIENT_EVIDENCE  – trūksta PIT kapitalizacijos ar likvidumo (pvz., įmonė be istorinės kainos); niekada nelaikoma 0
  ELIGIBLE               – visos ribos patikrintos ir tenkinamos
Kapitalizacija – tik PIT (akcijų skaičius ir kaina datai t). Viešoji akcijų dalis (public float) NĖRA kapitalizacija ir
tinkamumui nenaudojama.
"""
import math

from . import fin_class as FC
from . import strategies as STR


def _num(x):
    try:
        x = float(x)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


REASONS = {"fin_institution": "bankas / draudikas (D5)", "mcap_below_min": "kapitalizacija < min.", "mcap_above_max": "kapitalizacija > maks.",
           "adv_below_min": "apyvarta < min.", "mcap_missing": "nėra PIT kapitalizacijos", "adv_missing": "nėra PIT likvidumo"}


def evaluate(strategy, mcap_pit, adv_pit, sic):
    """(būsena, priežasčių kodai). mcap_pit / adv_pit – PIT reikšmės datai t arba None."""
    s = STR.get(strategy) if isinstance(strategy, str) else strategy
    if FC.classify(sic)["class"] in s.excluded_fin_classes:
        return "INELIGIBLE", ["fin_institution"]
    m, a = _num(mcap_pit), _num(adv_pit)
    fails, missing = [], []
    if m is None:
        missing.append("mcap_missing")
    else:
        if s.mcap_min_usd is not None and m < s.mcap_min_usd:
            fails.append("mcap_below_min")
        if s.mcap_max_usd is not None and m > s.mcap_max_usd:
            fails.append("mcap_above_max")
    if s.adv_min_usd is not None:
        if a is None:
            missing.append("adv_missing")
        elif a < s.adv_min_usd:
            fails.append("adv_below_min")
    if fails:                       # žinoma neatitiktis – netinkama, net jei kito rodiklio trūksta
        return "INELIGIBLE", fails
    if missing:
        return "INSUFFICIENT_EVIDENCE", missing
    return "ELIGIBLE", []


def table(rows, strategy):
    """rows: iteruojamas (mcap, adv, sic) → (būsenų skaičiai, priežasčių skaičiai)."""
    from collections import Counter
    st, why = Counter(), Counter()
    for m, a, sic in rows:
        s, r = evaluate(strategy, m, a, sic)
        st[s] += 1
        why.update(r)
    return dict(st), dict(why)
