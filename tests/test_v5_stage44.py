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


# ---------------------------------------------------------------- 2. 10-K skaidytuvas: tikrų dokumentų skeletai (rankinė peržiūra 4.4)
FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "tenk")


def _doc(t):
    fx = json.load(gzip.open(os.path.join(FIX, f"{t}.json.gz"), "rt"))
    # ilgos pastraipos atkuriamos iki pradinio ilgio neutraliu tekstu (antraštės ir trumpos pastraipos – tikros)
    return [s if n < 200 else s + " " + "Text continues here." * ((n - len(s)) // 20 + 1) for s, n in fx["paragraphs"]]


def _det(t):
    return EV.split_items_detail(_doc(t))


def test_tenk_letter_spaced_and_run_in_headings_donnelley():
    for t in ("CDNL", "NB", "RCKT", "OSW", "TIPT"):
        paras, det = _det(t)
        assert det["1"]["chars"] > 10000 and det["1a"]["chars"] > 50000, t
        assert det["1"]["end"] <= det["1a"]["start"], t                       # 1 punktas nebeapima rizikos veiksnių
        assert det["1"]["confidence"] == "ok" and det["1a"]["confidence"] == "ok", t
    for t in ("CDNL", "NB"):
        assert _det(t)[1]["7"]["chars"] > 20000, t
    # prieš 4.4: OSW / TIPT 1 punktas apėmė 1A (ribos klaida), CDNL / NB / RCKT – tik turinys
    assert _det("OSW")[1]["1"]["chars"] < 80000 and _det("TIPT")[1]["1"]["chars"] < 20000


def test_tenk_roman_numeral_split_cells_and_items_1_and_2():
    assert _det("HCSG")[1]["1"]["chars"] > 10000                                # „Item I. Business.“
    paras, det = _det("ALIS")                                                     # „Item“ | „1.“ | „Business“ atskirose ląstelėse
    assert all(det[k]["chars"] > 5000 for k in ("1", "1a", "7"))
    assert _det("VNOM")[1]["1"]["chars"] > 30000                                 # „ITEMS 1 and 2. BUSINESS AND PROPERTIES“
    assert _det("CXW")[1]["1"]["title_ok"]                                       # „ITEM 1. B US INESS.“


def test_tenk_auditor_heading_split_over_two_paragraphs():
    paras, det = _det("BCTX")                                                     # „REPORT“ + „OF INDEPENDENT REGISTERED …“
    assert det["8"].get("f_pages", {}).get("chars", 0) > 50000


def test_tenk_no_signature_or_auditor_inside_business_risk_mdna():
    sig = __import__("re").compile(r"^\s*SIGNATURES?\s*$", 2)
    for t in ("CDNL", "NB", "RCKT", "OSW", "TIPT", "HCSG", "BCTX", "CHCI", "VNOM", "ALIS", "CXW", "GLRE"):
        paras, det = _det(t)
        for it in ("1", "1a", "7"):
            if it in det and det[it].get("start") is not None:
                part = paras[det[it]["start"]:det[it]["end"]]
                assert not any(len(p) < 200 and (EV.AUDIT_RE.match(p) or sig.match(p)) for p in part), (t, it)


def test_tenk_genuinely_absent_sections_are_not_parser_failures():
    from v5 import parser_audit as PA
    paras = _doc("CHCI")                                                         # 1A nėra nei turinyje, nei tekste
    merged, det = EV.split_items_detail(paras)
    a = PA.audit_doc(paras, EV.split_items(paras), det, merged)
    assert a["1a"]["status"] == "not_present"
    paras = _doc("GJH")                                                          # trust sertifikatai: „Not Applicable“
    merged, det = EV.split_items_detail(paras)
    a = PA.audit_doc(paras, EV.split_items(paras), det, merged)
    assert a["1"]["status"] == "not_applicable" and a["7"]["status"] == "not_applicable"
    # bet jei punkto nėra, o kitų antraščių irgi nerasta – tai skaidymo klaida („missing“), ne „nėra“
    assert PA.section_status("1a", None, None, False, 2)[0] == "missing"


def test_tenk_cross_reference_sentence_is_not_a_heading_and_leak_returns_no_text(monkeypatch):
    body = "We make products for customers. " * 200
    # normalizacija neperrašo sakinio su nuoroda (išretinta forma nelaikoma antrašte, jei po pavadinimo – sakinio tęsinys)
    assert EV.normalize_headings(["Ite m 1A. Risk Factors, of this report describes risks"]) == ["Ite m 1A. Risk Factors, of this report describes risks"]
    assert EV.heading_item("Ite m 1A. Risk Factors, of this report") is None and EV.heading_item("Ite m 1A. Risk Factors") == "1A"
    # jei kito punkto antraštė lieka skyriaus viduje (pvz., neatpažinta normalizacijos), ribos neaiškios → tekstas nenaudojamas
    monkeypatch.setattr(EV, "normalize_headings", lambda p, _depth=0: p)
    leak = ["Item 1. Business", body, "Ite m 1A. Risk Factors", body, "Item 2. Properties", "We lease."]
    _, det = EV.split_items_detail(leak)
    assert det["1"]["confidence"] == "uncertain" and "1" not in EV.split_items(leak)


def test_tenk_nested_table_heading_cells_html():
    html = ("<html><body><table><tr><td><table><tr><td>Item</td><td>1.</td></tr></table></td><td>Business</td></tr></table>"
            + "<p>" + "We sell widgets to customers in many segments and markets. " * 80 + "</p>"
            + "<table><tr><td>Item</td><td>1A.</td><td>Risk Factors</td></tr></table>"
            + "<p>" + "Our business could be adversely affected by risks. " * 80 + "</p>"
            + "<p>Item 2. Properties</p><p>We lease an office.</p></body></html>")
    it = EV.split_items(EV.html_to_paragraphs(html))
    assert "widgets" in " ".join(it.get("1", [])) and "adversely" in " ".join(it.get("1a", [])) and "adversely" not in " ".join(it.get("1", []))


# ---------------------------------------------------------------- 3. 13F: skolos emisijos su emitento CUSIP6, susiejimas
def test_13f_drops_debt_issue_codes_under_issuer_cusip6(tmp_path):
    import zipfile
    from v5 import f13 as F

    def tsv(cols, rows):
        return "\t".join(cols) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows)
    p = tmp_path / "x.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("SUBMISSION.tsv", tsv(["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"],
                                         [("A1", "14-NOV-2014", "13F-HR", 5, "30-SEP-2014")]))
        z.writestr("COVERPAGE.tsv", tsv(["ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE", "REPORTTYPE"], [("A1", "N", "", "13F HOLDINGS REPORT")]))
        z.writestr("INFOTABLE.tsv", tsv(["ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"],
                                        [("A1", "PRICELINE GRP INC", "COM NEW", "741503403", 5, 100, "SH", ""),
                                         ("A1", "PRICELINE GRP INC", "DBCV 1.000% 3/1", "741503AQ9", 9, 5000000, "SH", "")]))
    sub, hold, nm = F.process_zip(str(p), "t")
    assert hold.shares.sum() == 100 and hold.attrs["dropped_non_equity_issue_code"] == 1     # obligacijos nelaikomos akcijomis


def test_13f_cusips_by_company_prefers_exact_and_abbreviations():
    from v5 import f13 as F
    mp = {"453440": (701869, "exact"), "G4761A": (701869, "core"), "001103": (69499, "core")}
    c = F.cusips_by_company(mp)
    assert c[701869] == {"453440"} and c[69499] == {"001103"}                   # core – tik jei tikslaus nėra
    assert F.norm("DIGITAL RIV INC") == F.norm("Digital River Inc") and F.norm("PHYSICIANS RLTY TR") == F.norm("Physicians Realty Trust")
    assert F.core("CBL & ASSOC PPTYS INC") == F.core("CBL & Associates Properties, Inc.")


def test_exit_detail_v2_transfer_registered_before_delisting():
    end = D(2016, 6, 30)
    fl = [(D(2016, 6, 10), "8-A12B", ""), (D(2016, 6, 30), "25-NSE", "")]
    assert XS.detail(fl, end)[0] == "exchange_transfer" and XS.VERSION == "exit_detail_v2"


def test_tenk_unknown_item_codes_and_fpages_stop_at_later_items():
    assert EV.squeezed_heading("Item 8C. Something") is None                     # MMED: KeyError '8C' prieš pataisymą
    assert EV.ITEM_RE.match("Item 16. Form 10-K Summary").group(1) == "16"
    body = "Balance sheets and statements of operations with notes to financial statements. " * 60
    paras = ["Item 8. Financial Statements and Supplementary Data", "See pages F-1.", "Item 9. Changes in and Disagreements with Accountants",
             "None.", "Item 15. Exhibits and Financial Statement Schedules", "Report of Independent Registered Public Accounting Firm", body,
             "I TEM 16. FORM 10-K SUMMARY", "None."]
    _, det = EV.split_items_detail(paras)
    fp = det["8"]["f_pages"]
    assert paras[fp["start"]].startswith("Report of") and fp["end"] <= len(paras) - 2   # F puslapiai baigiasi prieš 16 punktą


def test_contamination_check_ignores_quoted_cross_reference():
    from v5 import parser_audit as PA
    txt = "Our results were audited (see “ Report of Independent Registered Public Accounting Firm ” in the Exhibits)."
    assert PA.contam_context(txt) is None
    assert PA.contam_context("Report of Independent Registered Public Accounting Firm\nTo the shareholders") is not None
