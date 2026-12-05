"""4.4 etapo regresiniai testai: išėjimų semantika, metrikų patikimumas, licencijų registro nuoseklumas, 10-K skaidymas, 13F sąjunga."""
import datetime as dt
import gzip
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v5 import data_sources as DSR  # noqa: E402
from v5 import exit_semantics as XS  # noqa: E402
from v5 import f13_union as FU  # noqa: E402
from v5 import sic_hist as SH  # noqa: E402
from v5.research import evidence as EV  # noqa: E402

D = dt.date


# ---------------------------------------------------------------- 1.2 išėjimų semantika
def test_exit_detail_categories_and_priority():
    end = D(2016, 6, 30)
    f = lambda *x: [(d, form, it) for d, form, it in x]
    assert XS.detail(f((D(2016, 3, 1), "8-K", "1.03,9.01"), (D(2016, 6, 1), "8-K", "3.01")), end)[0] == "bankruptcy"
    assert XS.detail(f((D(2016, 1, 10), "8-K", "3.01"), (D(2016, 6, 28), "25-NSE", "")), end)[0] == "distress_delisting"
    assert XS.detail(f((D(2016, 6, 20), "25", "")), end)[0] == "voluntary_delisting"
    assert XS.detail(f((D(2016, 6, 25), "25-NSE", "")), end)[0] == "exchange_removal"
    assert XS.detail(f((D(2016, 6, 25), "25", ""), (D(2016, 7, 15), "8-A12B", "")), end)[0] == "exchange_transfer"
    assert XS.detail(f((D(2016, 5, 1), "8-K", "5.01"), (D(2016, 6, 25), "25-NSE", "")), end)[0] == "acquisition"
    assert XS.detail(f((D(2016, 5, 1), "SC 13E3", "")), end)[0] == "going_private"
    assert XS.detail([], end)[0] == "unknown"                                     # nėra įrodymų → nežinoma, ne spėjimas
    # 8-K 3.01 PO išbraukimo (> 30 d.) – ne priežastis; vėlesnis bankrotas – tik požymis
    cat, fl = XS.detail(f((D(2016, 9, 1), "8-K", "3.01"), (D(2018, 1, 5), "8-K", "1.03"), (D(2017, 3, 1), "10-K", "")), end)
    assert cat == "unknown" and fl["later_bankruptcy"] and fl["otc_or_continued_reporting"]


def test_exit_detail_for_company_uses_next_interval():
    main = {"filings": {"recent": {"form": ["8-A12B", "25", "8-A12B"], "filingDate": ["2010-01-05", "2016-06-20", "2016-07-01"],
                                   "items": ["", "", ""]}}}
    info = {"intervals": [{"start": "2010-01-05", "end": "2016-06-20"}, {"start": "2016-07-01", "end": None}]}
    out = XS.for_company(main, [], info)
    assert out["2016-06-20"][0] == "exchange_transfer"


# ---------------------------------------------------------------- 1.3 metrikos
def test_sub_metrics_reliability_and_no_auc_for_tiny_groups():
    from v5 import run_stage44 as R
    rng = np.random.default_rng(0)
    o = pd.DataFrame({"year": np.repeat([2019, 2020], 200), "y": (rng.random(400) < 0.02).astype(float), "s": rng.random(400)})
    m = R.sub_metrics(o, "s", "y")
    assert m["reliability"] == "too_small" and m["auc_ci95"] is None
    o2 = o.assign(y=0.0)
    assert "auc" not in R.sub_metrics(o2, "s", "y")                             # be teigiamų – AUC nėra (ne 0,5)
    o3 = pd.DataFrame({"year": np.repeat([2019, 2020], 500), "y": np.r_[np.ones(100), np.zeros(900)], "s": np.r_[np.ones(100), np.zeros(900)]})
    m3 = R.sub_metrics(o3, "s", "y")
    assert m3["reliability"] == "ok" and m3["auc"] == 1.0 and m3["confusion"]["tp"] + m3["confusion"]["fn"] == 100
    assert abs(m3["f1"] - 2 * m3["precision"] * m3["recall"] / (m3["precision"] + m3["recall"])) < 1e-3


# ---------------------------------------------------------------- 5. licencijos
def test_registry_v2_consistency_rules():
    reg = DSR.load()
    assert DSR.problems(reg) == []
    ids = {s["id"]: s for s in reg["sources"]}
    a = ids["anthropic_api"]
    assert a["category"] != "COMMERCIAL_LICENSED"                               # be licencijos dokumento – nebe „licencijuota“
    assert a["rights"]["public_display"] == "REQUIRES_REVIEW" and a["rights"]["commercial_use"] == "REQUIRES_REVIEW"
    assert ids["cusip_identifiers"]["rights"]["public_display"] == "NOT_APPROVED"
    for sid in ("yahoo_yfinance", "eodhd_personal"):
        assert all(ids[sid]["rights"][k] == "NOT_APPROVED" for k in ("commercial_use", "public_display", "derivative_outputs", "redistribution"))
    for s in reg["sources"]:
        assert not DSR.public_output_allowed(reg, s["id"])
    # APPROVED be įrodymo – klaida; COMMERCIAL_LICENSED be licencijos – klaida; nepirktas su teisėmis – klaida
    x = dict(ids["sec_13f"], rights=dict(ids["sec_13f"]["rights"], commercial_use="APPROVED"))
    assert any("be dokumentinio" in p for p in DSR.problems({"sources": [x]}))
    y = dict(ids["sec_13f"], category="COMMERCIAL_LICENSED")
    assert any("COMMERCIAL_LICENSED" in p for p in DSR.problems({"sources": [y]}))
    z = dict(ids["sharadar_candidate"], rights=dict(ids["sharadar_candidate"]["rights"], internal_research="APPROVED"),
             evidence={"internal_research": ["x"]})
    assert any("nepirktas" in p for p in DSR.problems({"sources": [z]}))
    assert DSR.allowed(reg, "sec_companyfacts", "internal_research") and not DSR.allowed(reg, "sec_companyfacts", "public_display")
    assert not DSR.allowed(reg, "nežinomas", "internal_research")


# ---------------------------------------------------------------- 4.1 istorinis SIC
def test_sic_header_parsing():
    assert SH.parse_sic("<SEC-HEADER>\n<COMPANY-DATA>\n<CONFORMED-NAME>Apple Inc.\n<CIK>0000320193\n<ASSIGNED-SIC>3571\n") == "3571"
    assert SH.parse_sic("STANDARD INDUSTRIAL CLASSIFICATION:\tSTATE COMMERCIAL BANKS [6022]") == "6022"
    assert SH.parse_sic("no sic here") is None
    assert SH.header_url(320193, "0000320193-20-000096").endswith("/320193/000032019320000096/0000320193-20-000096.hdr.sgml")


# ---------------------------------------------------------------- 3.3 13F sąjunga
def test_f13_union_counts_distinct_managers():
    h = pd.DataFrame({"filer": [1, 2, 2, 3, 4], "cusip6": ["AAA111", "AAA111", "BBB222", "BBB222", "CCC333"], "shares": [5, 5, 5, 5, 5]})
    r = FU.union_counts([{"cik": 9, "t": "2020-12-31", "cusip6": ["AAA111", "BBB222"]}], {"2020-12-31": h})[0]
    assert r == {"cik": 9, "t": "2020-12-31", "union": 3, "max": 2, "sum": 4}     # max ≤ sąjunga ≤ suma; 2 neskaičiuojamas dukart
