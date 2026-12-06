"""Vienas formulių šaltinis V6 požymiams ir išvestinių rodiklių (DM) varikliui.

Kiekviena formulė – grynoji funkcija nuo skaičių; ribiniai atvejai tokie patys kaip `v5.research.derived` (DM):
  trūksta įvesties → None (niekada 0); vardiklis = 0 → None; vardiklis < 0 → None (procentas būtų klaidinantis);
  ROIC: investuotas kapitalas ≤ 0 bet kurią datą → None.
`tests/test_v6_stage2.py` ir V6.2 paleidimas tikrina, kad su tomis pačiomis įvestimis DM variklis duoda tą pačią reikšmę
(ir tą pačią prieinamumo būseną).
"""
import math

# DM rodiklis → (formulė, V6 funkcija). Naudojama suderinamumo testams ir registrui.
SHARED = {
    "fcf": "cfo − capex",
    "fcf_minus_sbc": "(cfo − capex) − sbc",
    "shareholder_returns": "dividends + buybacks",
    "gross_margin": "gross_profit / revenue",
    "operating_margin": "operating_income / revenue",
    "net_margin": "net_income / revenue",
    "fcf_margin": "(cfo − capex) / revenue",
    "cash_conversion": "cfo / net_income",
    "fcf_conversion": "(cfo − capex) / net_income",
    "capex_to_cfo": "capex / cfo",
    "sbc_to_revenue": "sbc / revenue",
    "roic_proxy": "operating_income / ((IC_t + IC_t−1) / 2), IC = equity + lt_debt + cur_debt − cash",
}


def _ok(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def ratio(num, den):
    """DM taisyklė: None, jei trūksta, vardiklis 0 arba neigiamas."""
    if not (_ok(num) and _ok(den)) or den == 0 or den < 0:
        return None
    return num / den


def fcf(cfo, capex):
    return cfo - capex if _ok(cfo) and _ok(capex) else None


def fcf_minus_sbc(cfo, capex, sbc):
    f = fcf(cfo, capex)
    return f - sbc if _ok(f) and _ok(sbc) else None


def shareholder_returns(dividends, buybacks):
    return dividends + buybacks if _ok(dividends) and _ok(buybacks) else None


def gross_margin(gp, rev):
    return ratio(gp, rev)


def operating_margin(op, rev):
    return ratio(op, rev)


def net_margin(ni, rev):
    return ratio(ni, rev)


def fcf_margin(cfo, capex, rev):
    return ratio(fcf(cfo, capex), rev)


def cash_conversion(cfo, ni):
    return ratio(cfo, ni)


def fcf_conversion(cfo, capex, ni):
    return ratio(fcf(cfo, capex), ni)


def capex_to_cfo(capex, cfo):
    return ratio(capex, cfo)


def sbc_to_revenue(sbc, rev):
    return ratio(sbc, rev)


def invested_capital(equity, lt_debt, cur_debt, cash):
    if not all(_ok(x) for x in (equity, lt_debt, cur_debt, cash)):
        return None
    return equity + lt_debt + cur_debt - cash


def roic_proxy(op, cur, prev):
    """cur / prev – (equity, lt_debt, cur_debt, cash) dviem balanso datoms. DM: reikia abiejų datų ir visų dalių."""
    if not _ok(op) or cur is None or prev is None:
        return None
    a, b = invested_capital(*cur), invested_capital(*prev)
    if a is None or b is None or min(a, b) <= 0:
        return None
    return op / ((a + b) / 2)


# ---------------------------------------------------------------- V6 nauji (ne DM) – tos pačios trūkumo taisyklės
def growth(cur, prev):
    """cur / prev − 1, tik kai bazė > 0."""
    if not (_ok(cur) and _ok(prev)) or prev <= 0:
        return None
    return cur / prev - 1


def cagr(cur, base, years):
    if not (_ok(cur) and _ok(base)) or base <= 0 or cur <= 0:
        return None
    return (cur / base) ** (1.0 / years) - 1


def avg_pos(a, b):
    """Vidurkis dviejų teigiamų reikšmių (turtas, kapitalas); kitaip None."""
    if not (_ok(a) and _ok(b)) or a <= 0 or b <= 0:
        return None
    return (a + b) / 2
