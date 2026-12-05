"""V5 4.3 etapo testai: SEC klientas, licencijų registras, finansų institucijos, tinkamumas, R3 išvestiniai rodikliai,
ketvirtiniai PIT požymiai, 13F (PIT, pataisos, dublikatai, 0 ≠ trūksta, susiejimas), 10-K patikros euristikos."""
import datetime as dt
import io
import json
import os
import sys
import zipfile

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from v5 import data_sources as DSR  # noqa: E402
from v5 import eligibility as EL  # noqa: E402
from v5 import f13 as F  # noqa: E402
from v5 import fin_class as FC  # noqa: E402
from v5 import parser_audit as PA  # noqa: E402
from v5 import quarterly as Q  # noqa: E402
from v5 import strategies as STR  # noqa: E402
from v5.research import ai as AI  # noqa: E402
from v5.research import derived as DV  # noqa: E402
from v5.sec_client import SecClient  # noqa: E402

D = dt.date


# ---------------------------------------------------------------- SEC klientas
class _Resp:
    def __init__(self, code, body=b"ok"):
        self.status_code, self.content = code, body

    def iter_content(self, n):
        yield self.content


class _Sess:
    def __init__(self, codes):
        self.codes, self.calls = list(codes), []

    def get(self, url, headers=None, timeout=None, stream=False):
        self.calls.append(headers)
        c = self.codes.pop(0)
        if c == "exc":
            raise ConnectionError("x")
        return _Resp(c)


def _client(tmp_path, codes, ua="InvestAI test@example.com"):
    clock = [0.0]
    sleeps = []
    c = SecClient(ua, cache_dir=str(tmp_path), session=_Sess(codes), sleep=lambda s: (sleeps.append(s), clock.__setitem__(0, clock[0] + s)),
                  clock=lambda: clock[0])
    return c, sleeps


def test_sec_client_requires_identifiable_user_agent(tmp_path):
    with pytest.raises(ValueError):
        SecClient("", cache_dir=str(tmp_path), session=_Sess([]))
    with pytest.raises(ValueError):
        SecClient("python-requests", cache_dir=str(tmp_path), session=_Sess([]))


def test_sec_client_throttle_retry_backoff_cache(tmp_path):
    c, sleeps = _client(tmp_path, [429, 503, "exc", 200, 200])
    assert c.get("https://www.sec.gov/a.json") == b"ok"
    assert c.stats["retries"] == 3 and [s for s in sleeps if s >= 1] == [1.0, 2.0, 4.0]          # eksponentinė pauzė
    assert c.s.calls[0]["User-Agent"] == "InvestAI test@example.com"
    assert c.get("https://www.sec.gov/a.json") == b"ok" and c.stats["cache_hits"] == 1             # talpykla – be užklausos
    c.get("https://www.sec.gov/b.json")
    assert all(s <= 1 / 8 + 1e-9 for s in sleeps if s < 1)                                          # ≤ 8 užklausos/s
    c2, _ = _client(tmp_path, [404])
    with pytest.raises(RuntimeError):
        c2.get("https://www.sec.gov/missing.json")


# ---------------------------------------------------------------- licencijų registras
def test_data_source_registry_valid_and_conservative():
    reg = DSR.load()
    assert DSR.problems(reg) == []
    ids = {s["id"]: s for s in reg["sources"]}
    assert {"sec_companyfacts", "sec_13f", "yahoo_yfinance", "eodhd_personal", "sharadar_candidate"} <= set(ids)
    # 4.4: schema v2 – teisės `rights` objekte (anksčiau commercial_use / display_rights / derivative_outputs tiesiogiai)
    assert ids["yahoo_yfinance"]["category"] == "PERSONAL_USE" and ids["yahoo_yfinance"]["rights"]["commercial_use"] == "NOT_APPROVED"
    assert ids["eodhd_personal"]["rights"]["derivative_outputs"] == "NOT_APPROVED" and ids["sharadar_candidate"]["approval_status"] == "NOT_PURCHASED"
    assert not any(DSR.public_output_allowed(reg, s) for s in ids)          # šiuo metu niekas neviešinama
    bad = {"sources": [dict(ids["yahoo_yfinance"], rights=dict(ids["yahoo_yfinance"]["rights"], public_display="APPROVED"))]}
    assert DSR.problems(bad)


# ---------------------------------------------------------------- finansų institucijos (R5)
def test_fin_classification_sic_ranges_and_edge_cases():
    c = FC.classify
    assert c("6021")["class"] == "bank" and c(6035)["class"] == "bank" and c("6712")["class"] == "bank"
    assert c("6311")["class"] == "insurer" and c("6331")["class"] == "insurer"
    assert c("6324") == {"class": "insurer", "sic": 6324, "ambiguous": True, "note": FC.AMBIGUOUS[6324]}
    assert c("6411")["class"] == "other_financial" and c("6411")["ambiguous"]
    assert c("6798")["class"] == "other_financial" and c("6211")["class"] == "other_financial"
    assert c("3571")["class"] == "non_financial" and c(None)["class"] == "unknown" and c("abc")["class"] == "unknown"
    assert FC.is_excluded("6022") and not FC.is_excluded("6411") and not FC.is_excluded(None)
    assert not FC.metric_allowed("roic_proxy", "6021") and FC.metric_allowed("roic_proxy", "3571") and FC.metric_allowed("net_margin", "6021")


# ---------------------------------------------------------------- tinkamumas (D4, D5)
def test_strategy_thresholds_and_rebalancing_match_d4():
    want = {"hg_short": (50e6, 2e9, 1e6, "quarterly"), "hg_long": (50e6, 2e9, 2.5e5, "annually"),
            "qv_short": (300e6, None, 1e6, "quarterly"), "qv_long": (300e6, None, 1e6, "annually")}
    for s in STR.STRATEGIES:
        assert (s.mcap_min_usd, s.mcap_max_usd, s.adv_min_usd, s.rebalancing) == want[s.key]
        assert s.thresholds_meta["selected_on"] == "2026-12-05" and "neoptimizuotos" in s.thresholds_meta["reason"]
        assert s.excluded_fin_classes == ("bank", "insurer") and s.min_candidates == 0
    assert "NO_ACTION" in STR.STATUSES and "INSUFFICIENT_EVIDENCE" in STR.STATUSES


def test_eligibility_statuses():
    E = EL.evaluate
    assert E("hg_short", 1e8, 2e6, "3571") == ("ELIGIBLE", [])
    assert E("hg_short", 3e9, 2e6, "3571") == ("INELIGIBLE", ["mcap_above_max"])
    assert E("hg_long", 1e8, 3e5, "3571") == ("ELIGIBLE", []) and E("hg_short", 1e8, 3e5, "3571")[0] == "INELIGIBLE"
    assert E("qv_short", 1e8, 2e6, "3571") == ("INELIGIBLE", ["mcap_below_min"])
    assert E("qv_long", None, 2e6, "3571") == ("INSUFFICIENT_EVIDENCE", ["mcap_missing"])
    assert E("qv_long", 1e9, float("nan"), "3571") == ("INSUFFICIENT_EVIDENCE", ["adv_missing"])
    assert E("hg_short", 3e9, None, "3571") == ("INELIGIBLE", ["mcap_above_max"])           # žinoma neatitiktis svarbesnė už trūkumą
    assert E("qv_long", 5e9, 1e8, "6021") == ("INELIGIBLE", ["fin_institution"])
    st, why = EL.table([(1e8, 2e6, "3571"), (None, None, "3571"), (1e8, 2e6, "6311")], "hg_short")
    assert st == {"ELIGIBLE": 1, "INSUFFICIENT_EVIDENCE": 1, "INELIGIBLE": 1} and why["fin_institution"] == 1


# ---------------------------------------------------------------- R3 išvestiniai rodikliai
FY = {"cur": ("2025-01-01", "2025-12-31"), "prev": ("2024-01-01", "2024-12-31")}


def synth(vals, sic=None):
    claims, evidence, n = [], [], 0
    for m, pair in vals.items():
        for slot, v in zip(("cur", "prev"), pair):
            if v is None:
                continue
            n += 1
            st, en = FY[slot]
            if m in DV.INSTANT:
                st = None
            evidence.append({"evidence_id": f"E{n:04d}", "source_id": "S1", "kind": "xbrl_fact",
                             "excerpt_or_data": {"tag": m, "value": v, "unit": "USD", "start": st, "end": en}})
            claims.append({"claim_id": f"C{n:04d}", "section": "E", "text": f"{m} {v}", "category": "VERIFIED_FACT", "evidence_ids": [f"E{n:04d}"],
                           "origin": "deterministic", "metric": m if slot == "cur" else m + "_prev", "period": en, "value": v})
    r = {"meta": {"research_date": "2026-06-30", "sic": sic}, "claims": claims, "evidence": evidence}
    r["derived_metrics"] = DV.compute(r)
    return r


BASE = {"revenue": (200.0, 100.0), "gross_profit": (80.0, 50.0), "operating_income": (30.0, 10.0), "net_income": (20.0, 8.0),
        "cfo": (30.0, 20.0), "capex": (5.0, 4.0), "sbc": (8.0, 6.0), "dividends": (4.0, 3.0), "buybacks": (6.0, 2.0), "acquisitions": (5.0, 0.0),
        "equity": (100.0, 80.0), "lt_debt": (50.0, 50.0), "cur_debt": (10.0, 10.0), "cash": (40.0, 40.0)}


def dm(r, key, end="2025-12-31"):
    return next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-{key}-{end}")


def test_r3_roic_proxy_formula_and_edge_cases():
    r = synth(BASE)
    d = dm(r, "roic_proxy")                                       # IC: 100+50+10−40 = 120 ir 80+50+10−40 = 100 → vid. 110
    assert d["status"] == "ok" and abs(d["value"] - 30 / 110) < 1e-12 and "prieš mokesčius" in d["name"] and d["limitations"]
    assert "IC = equity + lt_debt + cur_debt − cash" in d["formula"]
    assert "trūksta" in dm(synth({**BASE, "cur_debt": (None, None)}), "roic_proxy")["reason"]         # skola nelaikoma 0
    assert "≤ 0" in dm(synth({**BASE, "equity": (-100.0, -90.0)}), "roic_proxy")["reason"]
    assert "finansų institucija" in dm(synth(BASE, sic="6021"), "roic_proxy")["reason"]
    assert dm(synth(BASE, sic="6021"), "net_margin")["status"] == "ok"                               # suderinami lieka


def test_r3_margin_pp_conversion_and_capital_allocation():
    r = synth(BASE)
    pp = next(d for d in r["derived_metrics"] if d["metric_id"] == "DM-chg_pp_gross_margin-2024-12-31_2025-12-31")
    assert pp["kind"] == "pp_change" and abs(pp["value"] - (0.4 - 0.5)) < 1e-12 and pp["display"] == "-10,0 p. p."
    assert dm(r, "cash_conversion")["value"] == 1.5 and dm(r, "cash_conversion")["display"] == "1,50×"
    assert dm(r, "fcf_conversion")["value"] == 25 / 20 and dm(r, "capex_to_cfo")["value"] == 5 / 30 and dm(r, "sbc_to_revenue")["value"] == 0.04
    assert dm(r, "capital_deployed_to_cfo")["value"] == (5 + 5 + 6 + 4) / 30
    assert "acquisitions" in dm(synth({**BASE, "acquisitions": (None, None)}), "capital_deployed_to_cfo")["reason"]
    assert "neigiamas" in dm(synth({**BASE, "net_income": (-5.0, 8.0)}), "cash_conversion")["reason"]
    assert all(d.get("limitations") for d in r["derived_metrics"])
    assert DV.verify(r) == {}


def test_r3_new_kinds_validated_in_ai_text():
    pp = {"kind": "pp_change", "value": -0.1}
    assert AI.dm_value_in_text("Bendroji marža sumažėjo 10,0 p. p.", pp) and not AI.dm_value_in_text("sumažėjo 9 p. p.", pp)
    mul = {"kind": "multiple", "value": 1.5}
    assert AI.dm_value_in_text("CFO sudarė 1,50× grynojo pelno", mul) and not AI.dm_value_in_text("CFO sudarė 1,7×", mul)


# ---------------------------------------------------------------- R2 ketvirtiniai požymiai
def _q(vals, filed_lag=40, tag="T"):
    out = []
    for end, v in vals:
        e = D.fromisoformat(end)
        out.append((end, v, (e + dt.timedelta(days=filed_lag)).isoformat(), tag))
    return sorted(out)


QE = ["2023-03-31", "2023-06-30", "2023-09-30", "2023-12-31", "2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31"]
S = {"q": {"rev": _q(zip(QE, [100, 110, 120, 130, 120, 140, 156, 182])), "gp": _q(zip(QE, [40, 44, 48, 52, 48, 56, 62.4, 80])),
           "opinc": _q(zip(QE, [10] * 8)), "ni": _q(zip(QE, [5] * 8))},
     "ttm": {"rev": _q([("2024-12-31", 598)]), "cfo": _q([("2024-12-31", 50)]), "capex": _q([("2024-12-31", 70)]), "sbc": _q([("2024-12-31", 12)])},
     "inst": {"cash": _q([("2024-12-31", 40)]), "debt": _q([("2023-12-31", 100), ("2024-12-31", 130)]),
              "assets_cur": _q([("2024-12-31", 90)]), "liab_cur": _q([("2024-12-31", 60)])}}


def test_quarterly_features_values():
    f, prov = Q.features(S, D(2025, 3, 1))                       # Q4 2024 pateikta 2025-02-09
    assert f["q_rev"] == 182 and abs(f["q_rev_yoy"] - (182 / 130 - 1)) < 1e-12 and abs(f["q_rev_yoy_prev"] - (156 / 120 - 1)) < 1e-12
    assert abs(f["q_rev_accel_pp"] - ((182 / 130 - 1) - (156 / 120 - 1)) * 100) < 1e-9
    assert abs(f["q_gm"] - 80 / 182) < 1e-12 and abs(f["q_gm_chg_pp_yoy"] - (80 / 182 - 52 / 130) * 100) < 1e-9
    assert f["ttm_fcf"] == -20 and abs(f["ttm_fcf_margin"] - (-20 / 598)) < 1e-12 and f["q_cash_runway_y"] == 2.0
    assert f["q_debt_lt_chg_yoy"] == 30 and f["q_current_ratio"] == 1.5 and prov["q_rev"][0][0] == "rev"


def test_quarterly_pit_missing_stale_and_zero():
    f, _ = Q.features(S, D(2025, 2, 1))                          # Q4 dar nepateikta → naudojamas Q3
    assert f["q_rev"] == 156
    assert Q.features(S, D(2025, 2, 1)) == Q.features(Q.truncate(S, D(2025, 2, 1)), D(2025, 2, 1))
    assert Q.features(S, D(2026, 6, 1))[0]["q_rev"] is None      # > 200 d. – nežinoma, ne pasenęs skaičius
    s0 = {"q": {"rev": _q([("2024-12-31", 0)]), "gp": _q([("2024-12-31", 5)])}, "ttm": {}, "inst": {}}
    f0, _ = Q.features(s0, D(2025, 3, 1))
    assert f0["q_rev"] == 0 and f0["q_gm"] is None and f0["q_rev_yoy"] is None   # 0 pajamų – santykiai nežinomi
    fe, _ = Q.features({}, D(2025, 3, 1))
    assert all(v is None for v in fe.values())                   # trūksta – None, niekada 0


def test_quarterly_fiscal_year_offset():
    ends = ["2024-01-31", "2024-04-30", "2024-07-31", "2024-10-31", "2025-01-31"]
    s = {"q": {"rev": _q(zip(ends, [100, 100, 100, 100, 125]))}, "ttm": {}, "inst": {}}
    f, _ = Q.features(s, D(2025, 4, 1))
    assert abs(f["q_rev_yoy"] - 0.25) < 1e-12


# ---------------------------------------------------------------- R1 13F
def test_13f_reference_quarter_respects_45_days():
    assert F.ref_quarter(D(2014, 11, 10)) == D(2014, 6, 30)        # 2014-09-30 + 45 d. = 11-14 > 11-10
    assert F.ref_quarter(D(2014, 11, 14)) == D(2014, 9, 30)
    assert F.ref_quarter(D(2014, 12, 31)) == D(2014, 9, 30) and F.ref_quarter(D(2015, 3, 31)) == D(2014, 12, 31)
    assert F.parse_date("31-MAR-2014") == D(2014, 3, 31) and F.parse_date("bad") is None


def _subs(rows):
    return pd.DataFrame(rows, columns=["accession", "filer_cik", "filed", "period", "kind"])


HOLD = pd.DataFrame([("A1", "111111", 10, 1), ("A1", "222222", 5, 1), ("A2", "111111", 7, 1), ("A2b", "111111", 9, 1),
                     ("A3", "333333", 4, 1), ("A4", "222222", 3, 1), ("A5", "111111", 8, 1), ("A6", "111111", 0, 0),
                     ("A7", "444444", 2, 1), ("A8", "222222", 6, 1)], columns=["accession", "cusip6", "shares", "value_usd"])


def test_13f_pit_amendments_duplicates_and_late_filings():
    subs = _subs([
        ("A1", 1, "2014-11-10", "2014-09-30", "original"),
        ("A2", 2, "2014-11-12", "2014-09-30", "original"),
        ("A2b", 2, "2014-11-13", "2014-09-30", "original"),        # dublikatas → vėliausias
        ("A3", 3, "2014-11-14", "2014-09-30", "original"),
        ("A4", 3, "2014-12-01", "2014-09-30", "new_holdings"),     # papildo
        ("A5", 4, "2014-11-14", "2014-09-30", "original"),
        ("A8", 4, "2014-12-10", "2014-09-30", "restatement"),      # pakeičia: 111111 nebeturi
        ("A6", 5, "2015-01-20", "2014-09-30", "original"),         # pateikta po t – neįtraukiama
        ("A7", 6, "2014-12-15", "2014-09-30", "unknown"),          # nežinoma pataisa – neįtraukiama
    ])
    load = lambda acc: HOLD[HOLD.accession.isin(acc)]
    g, info = F.holders_at(subs, load, D(2014, 12, 31))
    h = dict(zip(g.cusip6, g.holders))
    assert h == {"111111": 2, "222222": 3, "333333": 1}          # filer1, filer2(A2b); 222222: filer1, filer3 (A4), filer4 (A8)
    assert info["late_filings_excluded"] == 1 and info["duplicate_originals"] == 1 and info["unknown_amendments"] == 1
    assert info["restatements_applied"] == 1 and info["new_holdings_applied"] == 1
    g2, _ = F.holders_at(subs, load, D(2014, 11, 30))            # A4, A8 dar nepateiktos
    assert dict(zip(g2.cusip6, g2.holders)) == {"111111": 3, "222222": 1, "333333": 1}
    assert F.holders_at(subs, load, D(2013, 6, 30))[0] is None   # iki 13F duomenų – nėra


def test_13f_zero_vs_missing_and_mapping():
    grid = {"2014-12-31": pd.DataFrame({"cusip6": ["111111"], "holders": [3], "shares": [30.0]})}
    cf = F.company_features
    assert cf(10, D(2014, 12, 31), grid, {10: {"111111"}}, 100)["inst_holders"] == 3
    z = cf(11, D(2014, 12, 31), grid, {11: {"999999"}}, 100)
    assert z["inst_holders"] == 0 and z["inst_status"] == "ok"                      # susieta, niekas neturi → 0
    m = cf(12, D(2014, 12, 31), grid, {}, 100)
    assert m["inst_holders"] is None and m["inst_status"] == "unmapped"             # nesusieta → trūksta, ne 0
    assert cf(10, D(2012, 12, 31), grid, {10: {"111111"}}, 100)["inst_status"] == "before_13f_data"
    assert cf(10, D(2014, 12, 31), grid, {10: {"111111"}}, 10)["inst_status"].startswith("suspicious")
    mp = F.build_mapping({"037833": {"APPLE INC"}, "084670": {"BERKSHIRE HATHAWAY INC DEL"}, "999999": {"ACME CORP"}, "888888": {"ZZZ UNKNOWN"}},
                         {320193: ["Apple Inc."], 1067983: ["BERKSHIRE HATHAWAY INC"], 1: ["Acme Corp"], 2: ["ACME CORPORATION"]})
    assert mp["037833"] == (320193, "exact") and mp["084670"] == (1067983, "core")
    assert mp["999999"] == (None, "ambiguous") and mp["888888"] == (None, "none")   # dvi įmonės tuo pačiu vardu → nesusiejama
    # svetimas CUSIP6, kuriame keli valdytojai klaidingai įrašė „APPLE INC“ → nesusiejama su Apple (mažuma)
    mp2 = F.build_mapping({"29250X": {"ENBRIDGE ENERGY PARTNERS": 400, "APPLE INC": 3}, "037833": {"APPLE INC": 900, "APPLE COMPUTER INC": 50}},
                          {320193: ["Apple Inc.", "APPLE COMPUTER INC"]})
    assert mp2["29250X"] == (None, "minority") and mp2["037833"] == (320193, "exact")
    # tikrame CUSIP pasitaikantis kitos visatos įmonės pavadinimas (klaida) nepadaro jo dviprasmišku
    mp3 = F.build_mapping({"037833": {"APPLE INC": 900, "APPLE HOSPITALITY REIT INC": 2}},
                          {320193: ["Apple Inc."], 1418121: ["Apple Hospitality REIT, Inc."]})
    assert mp3["037833"] == (320193, "exact")


def _tsv(cols, rows):
    return "\t".join(cols) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows)


def test_13f_process_zip_filters_and_units(tmp_path):
    p = tmp_path / "x.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("SUBMISSION.tsv", _tsv(["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"],
                                          [("A1", "14-NOV-2022", "13F-HR", 5, "30-SEP-2022"), ("A2", "10-FEB-2023", "13F-HR", 6, "31-DEC-2022"),
                                           ("A3", "10-FEB-2023", "13F-NT", 7, "31-DEC-2022"), ("A4", "10-FEB-2023", "13F-HR", 8, "15-DEC-2022")]))
        z.writestr("COVERPAGE.tsv", _tsv(["ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE", "REPORTTYPE"],
                                         [("A1", "N", "", "13F HOLDINGS REPORT"), ("A2", "Y", "RESTATEMENT", "13F HOLDINGS REPORT"),
                                          ("A3", "N", "", "13F NOTICE"), ("A4", "N", "", "13F HOLDINGS REPORT")]))
        z.writestr("INFOTABLE.tsv", _tsv(["ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"],
                                         [("A1", "Apple Inc", "COM", "037833100", 5, 100, "SH", ""), ("A1", "Apple Inc", "COM", "037833100", 9, 50, "SH", "Put"),
                                          ("A1", "Apple Inc", "NOTE 1%", "037833AA1", 7, 1000, "PRN", ""),
                                          ("A2", "Apple Inc", "COM", "037833100", 5000, 100, "SH", ""), ("A4", "Apple Inc", "COM", "037833100", 1, 1, "SH", "")]))
    sub, hold, nm = F.process_zip(str(p), "t")
    assert set(sub.accession) == {"A1", "A2"}                                         # NT ir ne ketvirčio pabaiga – ne
    assert sub.set_index("accession").kind.to_dict() == {"A1": "original", "A2": "restatement"}
    h = hold.set_index("accession")
    assert h.loc["A1", "shares"] == 100 and h.loc["A1", "value_usd"] == 5000            # opcionai ir obligacijos neįtraukti; tūkst. → USD
    assert h.loc["A2", "value_usd"] == 5000                                             # nuo 2023-01-03 – USD
    assert nm.iloc[0].cusip6 == "037833"


# ---------------------------------------------------------------- R6 10-K patikros euristikos
def test_parser_audit_section_status():
    long = "Our products and services serve customers; competition and employees and segments. " * 40
    risks = "Risks could adversely affect us and may harm results. " * 60
    assert PA.section_status("1", [long])[0] == "ok"
    assert PA.section_status("1", [])[0] == "missing"
    assert PA.section_status("1", [long, "SIGNATURES", "Pursuant to the requirements of the Securities Exchange Act of 1934"])[0] == "contaminated"
    assert PA.section_status("7", ["The information appears on pages 40-90 of the Annual Report and is incorporated herein by reference."])[0] == "cross_reference"
    assert PA.section_status("1a", ["Not required for smaller reporting companies."])[0] == "not_required"
    assert PA.section_status("1a", [risks, "Item 2. Properties"])[0] == "boundary_leak"
    assert PA.section_status("7", ["lorem ipsum " * 400])[0] == "suspect_assignment"
    assert PA.division("6021")[0] == "H" and PA.division("3571")[0] == "D" and PA.division(None) is None


def test_item_regex_does_not_read_item_10_15_as_item_1():
    from v5.research import evidence as EV
    got = {t: EV.ITEM_RE.match(t).group(1).lower() for t in ["Item 10. Directors, Executive Officers", "ITEM 15. EXHIBITS", "Item 1. Business",
                                                               "Item 1A. Risk Factors", "Item 13 Certain Relationships", "Item 7A."]}
    assert got == {"Item 10. Directors, Executive Officers": "10", "ITEM 15. EXHIBITS": "15", "Item 1. Business": "1",
                   "Item 1A. Risk Factors": "1a", "Item 13 Certain Relationships": "13", "Item 7A.": "7a"}
    paras = ["Item 1. Business", "We make widgets for customers. " * 120, "Item 1A. Risk Factors", "Risks could adversely affect us. " * 120,
             "Item 15. Exhibits and Financial Statement Schedules", "(a) Documents filed as a part of this Form 10-K"]
    items = EV.split_items(paras)
    assert "widgets" in "\n".join(items["1"]) and "Documents filed" not in "\n".join(items["1"])


def test_split_headings_from_html_tables_are_merged():
    from v5.research import evidence as EV
    body = "We design and sell widgets to customers in many segments. " * 60
    risk = "Our business could be adversely affected by many risks. " * 60
    # M2 Compliance tipas: „Item“ ir numeris atskirose lentelės ląstelėse; turinys su puslapiais ir tikri skyriai
    paras = ["Item", "1.", "Business", "4", "Item", "1A.", "Risk Factors", "12",
             "Item", "1.", "Business", body, "Item", "1A.", "Risk Factors", risk, "Item", "2.", "Properties", "We lease an office."]
    it = EV.split_items(paras)
    assert "widgets" in "\n".join(it["1"]) and "adversely" in "\n".join(it["1a"]) and "adversely" not in "\n".join(it["1"])
    # Donnelley tipas: „Item 1.“ ir pavadinimas atskirai; ITEM 1A antraštė nesujungiama su ankstesne
    paras = ["Item 1.", "Business", body, "ITEM 1A.", "RISK FACTORS", risk, "Items 1 and 2. Business and Properties"]
    m = EV.merge_split_headings(paras)
    assert m[0] == "Item 1. Business" and m[2] == "ITEM 1A. RISK FACTORS" and EV.ITEM_RE.match(m[-1]).group(1) == "1"
    assert EV.merge_split_headings(["Item 8.", "We are a company. This is text."]) == ["Item 8.", "We are a company. This is text."]
