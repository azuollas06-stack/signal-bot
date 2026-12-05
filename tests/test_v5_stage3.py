"""V5 3 etapo testai: tyrimo variklio schema, įrodymai, PIT, konfliktai, registras, AI atsakymo tikrinimas, pasitikėjimas."""
import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v5.research import ai as AI  # noqa: E402
from v5.research import deterministic as DT  # noqa: E402
from v5.research import evidence as EV  # noqa: E402
from v5.research import registry as RG  # noqa: E402
from v5.research import render as RD  # noqa: E402
from v5.research import report as RP  # noqa: E402
from v5.research import schema as SC  # noqa: E402

RD_DATE = "2025-06-30"


def fy(tag_vals, form="10-K"):
    """{year: value} → companyfacts įrašai (metiniai, pateikti kitų metų vasarį)."""
    return [{"start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "filed": f"{y + 1}-02-20", "form": form, "accn": f"0000-{y}-{n}", "fy": y, "fp": "FY"}
            for n, (y, v) in enumerate(sorted(tag_vals.items()))]


def inst(tag_vals):
    return [{"end": f"{y}-12-31", "val": v, "filed": f"{y + 1}-02-20", "form": "10-K", "accn": f"0000-{y}-i"} for y, v in sorted(tag_vals.items())]


def company_facts(include_debt=True, future=True):
    yrs = [2022, 2023, 2024] + ([2025] if future else [])
    g = {"Revenues": {"units": {"USD": fy({y: 100e6 * 1.2 ** (y - 2022) for y in yrs})}},
         "GrossProfit": {"units": {"USD": fy({y: 60e6 * 1.2 ** (y - 2022) for y in yrs})}},
         "OperatingIncomeLoss": {"units": {"USD": fy({y: 10e6 for y in yrs})}},
         "NetIncomeLoss": {"units": {"USD": fy({y: 8e6 for y in yrs})}},
         "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": fy({y: 12e6 for y in yrs})}},
         "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": fy({y: 4e6 for y in yrs})}},
         "ShareBasedCompensation": {"units": {"USD": fy({y: 5e6 for y in yrs})}},
         "DepreciationDepletionAndAmortization": {"units": {"USD": fy({y: 3e6 for y in yrs})}},
         "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": inst({y: 50e6 for y in yrs})}},
         "AssetsCurrent": {"units": {"USD": inst({y: 80e6 for y in yrs})}},
         "LiabilitiesCurrent": {"units": {"USD": inst({y: 40e6 for y in yrs})}}}
    if include_debt:
        g["LongTermDebtNoncurrent"] = {"units": {"USD": inst({y: 30e6 for y in yrs})}}
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
        {"end": f"{y + 1}-02-01", "val": 1e7 * (1.02 ** (y - 2022)), "filed": f"{y + 1}-02-20", "form": "10-K", "accn": f"0000-{y}-s"} for y in yrs]}}}
    return {"facts": {"us-gaap": g, "dei": dei}}


def submissions():
    forms = [("10-K", "2025-02-20", "2024-12-31", "0000-25-1", "acme-10k.htm", ""),
             ("8-K", "2025-03-10", "2025-03-09", "0000-25-2", "a.htm", "1.01,9.01"),
             ("8-K", "2025-05-01", "2025-04-30", "0000-25-3", "b.htm", "2.02,9.01"),
             ("8-K", "2025-09-01", "2025-08-30", "0000-25-4", "c.htm", "1.03"),            # po tyrimo datos
             ("10-K", "2026-02-20", "2025-12-31", "0000-26-1", "acme-10k-2025.htm", "")]
    keys = ("form", "filingDate", "reportDate", "accessionNumber", "primaryDocument", "items")
    return {"name": "Acme Corp", "filings": {"recent": {k: [f[i] for f in forms] for i, k in enumerate(keys)}}}


HTML = """<html><body>
<p>Item 1. Business</p><p>Item 1A. Risk Factors</p><p>Item 7. Management's Discussion</p><p>Item 8. Financial Statements</p>
<p>Item 1. Business</p>
<p>Acme Corp designs and sells industrial sensors and related subscription software to manufacturers in North America and Europe, generating revenue from hardware sales and recurring software fees under multi-year contracts.</p>
<p>We face intense competition from larger companies with greater resources, and our competitors may introduce lower-priced sensors that could reduce our market share and margins over time significantly.</p>
<p>Our products are subject to regulation by safety agencies, and changes in regulation could require costly product redesigns, certifications and delays in shipping our products to our customers.</p>
<p>Item 1A. Risk Factors</p>
<p>We depend on a small number of customers, and the loss of any of them could adversely affect our revenue.</p>
<p>Our growth may slow if manufacturers delay capital spending, which could adversely affect our results.</p>
<p>Item 7. Management's Discussion</p>
<p>We expect to launch a new sensor platform in 2026 and plan to expand into Asian markets, which we believe represents a large market opportunity worth billions of dollars for industrial sensing and analytics software over the next decade.</p>
<p>Item 8. Financial Statements</p>
<p>Concentration of credit risk. One customer accounted for 23% of total revenue in 2024 and another customer represented 12% of accounts receivable at year end.</p>
</body></html>"""


def build(research_date=RD_DATE, price=True, cf=None, html=None):
    reg = EV.Registry(research_date)
    paras = EV.html_to_paragraphs(html or HTML)
    sub = submissions()
    tk = EV.latest(EV.filings_table(sub, research_date), ("10-K",))
    tenk = {"row": tk, "url": "https://www.sec.gov/Archives/edgar/data/1/0000251/acme-10k.htm", "paragraphs": paras, "items": EV.split_items(paras),
            "sha256": "ab" * 32, "retrieved_at": "2026-12-05T10:00:00+00:00"} if tk else None
    px = {"ticker": "ACME", "month": "2025-05", "month_end": "2025-05-31", "close": 40.0, "source": "Yahoo Finance",
          "retrieved_at": "2026-12-05T10:00:00+00:00"} if price else None
    B = DT.build(reg, research_date, {"ticker": "ACME", "cik": 1, "name": "Acme Corp"}, sub, cf or company_facts(), tenk, px)
    rep = RP.assemble({"ticker": "ACME", "cik": 1, "name": "Acme Corp"}, research_date, reg, B, "snap-test")
    return rep, B, reg


# ---------------------------------------------------------------- 1. kiekvienas faktinis teiginys turi šaltinį
def test_every_factual_claim_has_source():
    rep, _, _ = build()
    assert SC.validate_report(rep) == []
    ev = {e["evidence_id"]: e for e in rep["evidence"]}
    src = {s["source_id"]: s for s in rep["sources"]}
    facts = [c for c in rep["claims"] if c["category"] != "AI_HYPOTHESIS"]
    assert len(facts) > 20
    for c in facts:
        assert c["evidence_ids"], c
        for e in c["evidence_ids"]:
            s = src[ev[e]["source_id"]]
            assert s["url_or_identifier"] and s["retrieved_at"] and s["sha256"] and ev[e]["sha256"]


# ---------------------------------------------------------------- 2. trūkstami šaltiniai saugiai
def test_missing_sources_rejected():
    rep, _, _ = build()
    bad = copy.deepcopy(rep)
    bad["claims"][0]["evidence_ids"] = ["E_neegzistuoja"]
    assert any("nėra įrodymų" in e for e in SC.validate_report(bad))
    bad2 = copy.deepcopy(rep)
    c = next(c for c in bad2["claims"] if c["category"] == "VERIFIED_FACT")
    c["evidence_ids"] = []
    assert any("privalo turėti bent vieną įrodymą" in e for e in SC.validate_report(bad2))
    bad3 = copy.deepcopy(rep)
    bad3["evidence"][0]["source_id"] = "S_nera"
    assert any("nėra šaltinio" in e for e in SC.validate_report(bad3))


# ---------------------------------------------------------------- 3. publikavimo datos tikrinamos
def test_publication_dates_validated():
    rep, _, _ = build()
    bad = copy.deepcopy(rep)
    bad["sources"][0]["publication_date"] = "2025/01/01"
    assert any("neteisinga publikavimo data" in e for e in SC.validate_report(bad))
    bad["sources"][0]["date_status"] = "maybe"
    assert any("date_status" in e for e in SC.validate_report(bad))
    reg = EV.Registry("2025-06-30")
    sid = reg.add_source("independent_industry", "Straipsnis be datos", "https://example.org/x", None)
    assert reg.sources[sid]["date_status"] == "uncertain"
    eid = reg.add_evidence(sid, "text_excerpt", "Kažkas apie rinką 2026 m.")
    c = {"claim_id": "X", "section": "I", "text": "Katalizatorius be datos", "category": "ANALYST_INTERPRETATION", "evidence_ids": [eid], "origin": "t"}
    assert any("data nežinoma" in p for p in SC.claim_problems(c, reg.evidence, reg.sources, "2025-06-30"))


# ---------------------------------------------------------------- 4. ateities informacija nepatenka į istorinę kopiją
def test_future_information_cannot_enter_historical_snapshot():
    rep, B, reg = build("2025-06-30")
    pubs = [s["publication_date"] for s in rep["sources"] if s["publication_date"]]
    assert max(pubs) <= "2025-06-30"
    vals = {c.get("metric"): c.get("value") for c in rep["claims"] if c.get("metric")}
    assert vals["revenue"] == pytest.approx(100e6 * 1.2 ** 2)          # FY2024, ne FY2025 (pateikta 2026-02)
    assert not any("1.03" in c["text"] for c in rep["claims"] if c.get("metric") == "8k_event")   # 2025-09 8-K nepatenka
    assert not any("acme-10k-2025" in s["url_or_identifier"] for s in rep["sources"])
    assert reg.add_source("sec_filing", "Vėlesnis 10-K", "u", "2026-02-20") is None and reg.rejected
    bad = copy.deepcopy(rep)
    bad["sources"][0]["publication_date"] = "2026-01-01"
    assert any("po tyrimo datos" in e for e in SC.validate_report(bad))


# ---------------------------------------------------------------- 5. konfliktuojantys šaltiniai išsaugomi
def test_conflicting_sources_preserved():
    cf = company_facts()
    cf["facts"]["us-gaap"]["RevenueFromContractWithCustomerExcludingAssessedTax"] = {"units": {"USD": fy({2024: 130e6})}}
    rep, _, _ = build(cf=cf)
    assert rep["conflicts"], "konfliktas turi būti užfiksuotas"
    k = rep["conflicts"][0]
    vals = sorted(c["value"] for c in rep["claims"] if c["claim_id"] in k["claim_ids"])
    assert vals == pytest.approx([130e6, 144e6]) and "abu teiginiai išsaugoti" in k["description"]
    assert SC.validate_report(rep) == []


# ---------------------------------------------------------------- 6. kategorijos tik keturios
def test_claim_categories_valid():
    rep, _, _ = build()
    assert {c["category"] for c in rep["claims"]} <= set(SC.CATEGORIES)
    bad = copy.deepcopy(rep)
    bad["claims"][0]["category"] = "FACT"
    assert any("netinkama kategorija" in e for e in SC.validate_report(bad))


# ---------------------------------------------------------------- 7. neteisingas JSON atmetamas
def test_invalid_json_rejected():
    with pytest.raises(SC.SchemaError):
        SC.parse_report("{neteisingas json")
    with pytest.raises(SC.SchemaError):
        SC.parse_report(json.dumps({"meta": {}}))
    with pytest.raises(ValueError):
        AI.validate_ai("ne json", build()[0])


# ---------------------------------------------------------------- 8. privalomi laukai
def test_required_schema_fields_present():
    rep, _, _ = build()
    for k in SC.REQ_META:
        assert k in rep["meta"]
    assert set(rep["sections"]) == set(SC.SECTIONS)
    for k in ("meta", "claims", "sources"):
        bad = copy.deepcopy(rep)
        del bad[k]
        assert SC.validate_report(bad)
    bad = copy.deepcopy(rep)
    del bad["meta"]["model_id"]
    assert any("model_id" in e for e in SC.validate_report(bad))
    assert len(rep["evaluation_schedule"]) == 4 and [h["months"] for h in rep["evaluation_schedule"]] == [3, 6, 12, 24]


# ---------------------------------------------------------------- 9. registras – niekada neperrašoma
def test_reports_cannot_be_silently_overwritten(tmp_path):
    rep, _, _ = build()
    md = RD.render(rep)
    d1, m1 = RG.freeze(rep, md, root=str(tmp_path))
    d2, m2 = RG.freeze(rep, md, root=str(tmp_path))
    assert d1 != d2 and d1.endswith("v1") and d2.endswith("v2") and m2["previous_versions"] == ["v1"]
    with pytest.raises(FileExistsError):
        RG._write_once(os.path.join(d1, "report.json"), b"{}")
    assert RG.verify(d1) == []
    idx = json.load(open(tmp_path / "index.json"))
    assert [x["version"] for x in idx] == [1, 2]
    os.chmod(os.path.join(d1, "report.md"), 0o644)
    open(os.path.join(d1, "report.md"), "a").write("pakeista")
    assert RG.verify(d1) == ["report.md"]


def test_evaluation_only_after_due_and_write_once(tmp_path):
    rep, _, _ = build()
    d, _ = RG.freeze(rep, RD.render(rep), root=str(tmp_path))
    f = {"claims_correct": None, "risks_materialized": [], "growth_assumptions_supported": None, "thesis_still_valid": None, "missed_developments": []}
    with pytest.raises(ValueError):
        RG.create_evaluation(d, 3, "2025-07-01", f, "test")
    rec = RG.create_evaluation(d, 3, "2025-10-01", f, "test")
    assert rec["report_sha256"] and "automatiškai nekeičiami" in rec["policy"]
    with pytest.raises(FileExistsError):
        RG.create_evaluation(d, 3, "2025-10-02", f, "test")


# ---------------------------------------------------------------- 10. pasitikėjimas ≠ grąžos tikimybė
def test_research_confidence_is_not_return_probability():
    rep, _, _ = build()
    c = rep["confidence"]
    assert c["not_a_return_probability"] is True and c["level"] in ("high", "medium", "low", "insufficient")
    assert c["level"] != "high"                                       # scenarijai negeneruoti → ne aukščiau „medium“
    for k in ("probability", "score", "multibagger_probability", "price_target"):
        assert k not in rep and k not in rep["meta"]
    bad = copy.deepcopy(rep)
    bad["confidence"]["basis"].append("2x return probability 35 %")
    assert any("negali minėti grąžos" in e for e in SC.validate_report(bad))
    bad2 = copy.deepcopy(rep)
    bad2["probability"] = 0.4
    assert any("draudžiamas laukas" in e for e in SC.validate_report(bad2))


# ---------------------------------------------------------------- 11. trūkstami finansiniai duomenys ≠ 0
def test_missing_financial_data_not_zero():
    rep, B, _ = build(cf=company_facts(include_debt=False))
    metrics = {c.get("metric") for c in rep["claims"]}
    assert "total_debt" not in metrics and "net_debt" not in metrics and "ev" not in metrics
    miss = {m["metric"] for m in rep["sections"]["E"]["missing_data"]}
    assert {"total_debt", "lt_debt", "cur_debt"} <= miss
    assert not any(c.get("value") == 0 for c in rep["claims"] if c.get("metric") in ("total_debt", "net_debt", "buybacks", "dividends"))
    assert any("ev" == m["metric"] for m in rep["sections"]["E"]["missing_data"])


# ---------------------------------------------------------------- 12. AI hipotezė nepakeliama į faktą be įrodymų
def _ai_resp(rep, claims):
    secs = {k: {"status": "partial", "claims": []} for k in AI.AI_SECTIONS}
    for sec, c in claims:
        secs[sec]["claims"].append(c)
    sc = {"assumptions": ["Pajamos auga"], "required_developments": [], "key_risks": [], "supporting_evidence_ids": [], "invalidated_if": []}
    return json.dumps({"sections": secs, "scenarios": {"bear": sc, "base": sc, "bull": dict(sc, assumptions=["Akcija pakils 5x"])},
                       "invalidation": [], "unresolved": ["Ar konkurentai mažina kainas?"], "conflicts": []})


def _nodup(rep):
    """Ataskaitos kopija be deterministinio pajamų teiginio – kad testas tikrintų skaičių patikrą, o ne dublikatų taisyklę."""
    r = copy.deepcopy(rep)
    r["claims"] = [c for c in r["claims"] if "144" not in c["text"]]
    return r


def test_ai_hypothesis_cannot_be_promoted_without_evidence():
    full = build()[0]
    rev = next(c for c in full["claims"] if c.get("metric") == "revenue")
    rep = _nodup(full)
    e = rev["evidence_ids"][0]
    txt = _ai_resp(rep, [("A", {"text": "Pajamos siekė 144 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]}),
                         ("A", {"text": "Pajamos siekė 999 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]}),
                         ("G", {"text": "Bendrovė gali tapti rinkos lydere.", "category": "VERIFIED_FACT", "evidence_ids": []}),
                         ("G", {"text": "Bendrovė gali tapti rinkos lydere.", "category": "AI_HYPOTHESIS", "evidence_ids": []}),
                         ("C", {"text": "Rekomenduojame strong buy.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]})])
    out = AI.validate_ai(txt, rep)
    acc = {c["text"]: c["category"] for c in out["accepted"]}
    assert acc.get("Pajamos siekė 144 mln. $.") == "VERIFIED_FACT"
    assert acc.get("Bendrovė gali tapti rinkos lydere.") == "AI_HYPOTHESIS"
    rej = [c["text"] for c in out["rejected"]]
    assert "Pajamos siekė 999 mln. $." in rej and "Rekomenduojame strong buy." in rej
    assert any(c["text"] == "Bendrovė gali tapti rinkos lydere." and c["category"] == "VERIFIED_FACT" for c in out["rejected"])
    assert out["scenarios"]["bull"]["assumptions"] == [] and out["scenarios"]["bull"]["category"] == "AI_HYPOTHESIS"
    hyp = {"claim_id": "H1", "section": "G", "text": "Rinka sieks 999 mln. $.", "category": "AI_HYPOTHESIS", "evidence_ids": [], "origin": "ai"}
    with pytest.raises(ValueError):
        AI.reclassify(hyp, "VERIFIED_FACT", [], rep)
    with pytest.raises(ValueError):
        AI.reclassify(hyp, "VERIFIED_FACT", [e], rep)                 # skaičiaus nėra įrodyme
    ok = AI.reclassify(dict(hyp, text="Pajamos siekė 144 mln. $."), "VERIFIED_FACT", [e], rep)
    assert ok["reclassified_from"] == "AI_HYPOTHESIS"


def test_ai_merge_and_mock_provider_end_to_end(tmp_path):
    rep, B, reg = build()
    txt, usage = AI.call("mock", "gpt-6-luna", AI.evidence_pack(rep), mock_response=_ai_resp(rep, [
        ("A", {"text": "Bendrovė parduoda jutiklius ir programinę įrangą.", "category": "MANAGEMENT_CLAIM",
               "evidence_ids": [next(c for c in rep["claims"] if c["section"] == "A")["evidence_ids"][0]]})]))
    res = AI.validate_ai(txt, rep)
    full = RP.assemble({"ticker": "ACME", "cik": 1, "name": "Acme Corp"}, RD_DATE, reg, B, "snap-test", "mock", "gpt-6-luna", res, usage)
    assert SC.validate_report(full) == []
    assert full["sections"]["J"]["status"] == "partial" and full["meta"]["prompt_version"] == AI.PROMPT_VERSION
    assert full["meta"]["historical_ai_contamination_risk"] is True            # 2025-06-30 < modelio žinių riba
    assert any(c["origin"] == "ai" for c in full["claims"])
    d, _ = RG.freeze(full, RD.render(full), root=str(tmp_path))
    assert "AI HIPOTEZĖ" in open(os.path.join(d, "report.md")).read()


def test_ai_budget_caps(monkeypatch, tmp_path):
    monkeypatch.setattr(AI, "LEDGER", str(tmp_path / "u.json"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        AI.call("openai", "gpt-6-luna", "x")
    monkeypatch.setenv("OPENAI_API_KEY", "test-not-real")
    with pytest.raises(RuntimeError, match="limitas"):
        AI.call("openai", "gpt-6-luna", "x" * 10_000_000, max_usd=0.01)
    AI.record_usage({"month": __import__("datetime").date.today().strftime("%Y-%m"), "cost_usd": 9.999})
    with pytest.raises(RuntimeError, match="mėnesio"):
        AI.call("openai", "gpt-6-luna", "x" * 100_000, max_usd=1.0)
    with pytest.raises(RuntimeError, match="nežinoma modelio"):
        AI.call("openai", "nezinomas-modelis", "x")


def test_text_extraction_and_red_flags():
    rep, _, _ = build()
    cats = {(c["section"], c["category"]) for c in rep["claims"]}
    assert ("A", "MANAGEMENT_CLAIM") in cats and ("C", "MANAGEMENT_CLAIM") in cats and ("F", "MANAGEMENT_CLAIM") in cats
    conc = [c for c in rep["claims"] if c.get("metric") == "customer_concentration"]
    assert conc and conc[0]["category"] == "VERIFIED_FACT"              # 8 punktas (finansinių ataskaitų pastabos)
    assert any(c.get("rule") == "customer_concentration" for c in rep["claims"])
    assert any(c["section"] == "B" and "TAM nėra skaičiuojamas" in c["text"] for c in rep["claims"])
    k = [c for c in rep["claims"] if c["section"] == "K"]
    assert len(k) >= 4 and all(c["evidence_ids"] for c in k)
    assert any(c.get("metric") == "ps" for c in rep["claims"]) and any("Konkreti akcijos vertė (kaina) nesudaroma" in c["text"] for c in rep["claims"])
    md = RD.render(rep)
    assert "NE patikrinta investavimo rekomendacija" in md and "Kokia nauja informacija paneigtų" in md


def test_deterministic_report_is_reproducible():
    a, _, _ = build()
    b, _, _ = build()
    strip = lambda r: json.dumps({k: v for k, v in r.items() if k not in ("meta", "confidence")} | {"c": r["confidence"]["level"]}, sort_keys=True, default=str)
    s = lambda r: strip({**r, "sources": [{k: v for k, v in x.items() if k != "retrieved_at"} for x in r["sources"]]})
    assert s(a) == s(b)


def test_recommendation_filter_ignores_company_quotes_but_blocks_ours():
    ok = {"claim_id": "X", "section": "A", "text": "Bendrovė (10-K): „We design and sell sensors; customers buy subscriptions.“",
          "category": "MANAGEMENT_CLAIM", "evidence_ids": [], "origin": "t"}
    assert not any("rekomendacija" in p for p in SC.claim_problems(ok, {}, {}, RD_DATE))
    for bad in ("Strong buy – akcija pigi.", "Tikslinė kaina 120 $.", "Buy rating išlieka.", "Tikimybė 2x: 40 % tikimybė."):
        c = dict(ok, text=bad, category="ANALYST_INTERPRETATION")
        assert any("rekomendacija" in p for p in SC.claim_problems(c, {}, {}, RD_DATE)), bad


def test_negated_concentration_is_not_a_red_flag_and_stale_facts_are_missing():
    html = HTML.replace("One customer accounted for 23% of total revenue in 2024 and another customer represented 12% of accounts receivable at year end.",
                        "No customer represented more than 10% of total net sales for the years ended December 31, 2024, 2023 or 2022.")
    reg = EV.Registry(RD_DATE)
    paras = EV.html_to_paragraphs(html)
    sub = submissions()
    tk = EV.latest(EV.filings_table(sub, RD_DATE), ("10-K",))
    tenk = {"row": tk, "url": "u", "paragraphs": paras, "items": EV.split_items(paras), "sha256": "ab" * 32, "retrieved_at": "x"}
    cf = company_facts()
    cf["facts"]["us-gaap"]["PaymentsForRepurchaseOfCommonStock"] = {"units": {"USD": fy({2018: 0.0, 2017: 5e6})}}
    B = DT.build(reg, RD_DATE, {"ticker": "ACME", "cik": 1, "name": "Acme"}, sub, cf, tenk, None)
    conc = [c for c in B.claims if c.get("metric") == "customer_concentration"]
    assert conc and conc[0].get("negated") is True
    assert not any(c.get("rule") == "customer_concentration" for c in B.claims)
    assert not any(c.get("metric") == "buybacks" for c in B.claims)               # 2018 m. faktas – per senas, ne „0 $ dabar“
    assert any(m["metric"] == "buybacks" and "per senas" in m["note"] for m in B.missing)


def test_long_item_headings_are_split():
    paras = ["ITEM 7. MANAGEMENT’S DISCUSSION AND ANALYSIS OF FINANCIAL CONDITION AND RESULTS OF OPERATIONS (CONTINUED FROM PRIOR PAGE)",
             "x" * 300, "ITEM 8. FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA", "y" * 100]
    it = EV.split_items(paras)
    assert it["7"] == ["x" * 300] and it["8"] == ["y" * 100]


def test_derived_metrics_carry_all_input_evidence():
    rep, _, _ = build()
    ev = {c["claim_id"]: set(c["evidence_ids"]) for c in rep["claims"]}
    by = {c.get("metric"): c for c in rep["claims"] if c.get("metric")}
    assert ev[by["price"]["claim_id"]] <= set(by["ev_sales"]["evidence_ids"])      # EV/Sales remiasi ir kaina
    assert all(len(c["evidence_ids"]) == len(set(c["evidence_ids"])) for c in rep["claims"])


def test_number_check_handles_lithuanian_decimal_comma():
    ev = ['{"value": 646875000.0}', '{"value": 2779536000.0}']
    assert AI.numbers_supported("Įsigijimai: 646,875 mln. USD.", ev)
    assert AI.numbers_supported("Pajamos 2,779536 mlrd. USD.", ev)
    assert AI.numbers_supported("Įsigijimai: 646 875 000 USD.", ev)
    assert not AI.numbers_supported("Įsigijimai: 700,5 mln. USD.", ev)


def test_high_confidence_requires_broad_supported_evidence():
    rep, _, _ = build()
    r = copy.deepcopy(rep)
    for k in r["sections"]:
        r["sections"][k]["status"] = "partial"
    r["sections"]["J"]["status"] = "partial"
    assert RP.confidence(r)["level"] != "high"


def test_ai_interpretation_numbers_must_exist_in_evidence_or_deterministic_claims():
    rep, _, _ = build()
    e = next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    txt = _ai_resp(rep, [("F", {"text": "Pajamų augimas 20,0 % rodo paklausą.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]}),
                         ("F", {"text": "Pajamų augimas 45 % rodo paklausą.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]})])
    out = AI.validate_ai(txt, rep)
    assert [c["text"] for c in out["accepted"]] == ["Pajamų augimas 20,0 % rodo paklausą."]
    assert out["rejected"][0]["text"] == "Pajamų augimas 45 % rodo paklausą."


def test_year_abbreviation_is_not_millions():
    ev = ['{"value": 3710000000.0}']
    assert AI.numbers_supported("2025 m. pabaigoje trumpalaikis turtas buvo 3,71 mlrd. USD.", ev)


def test_anthropic_provider_parses_tool_output_and_records_cost(monkeypatch, tmp_path):
    import types
    rep, _, _ = build()
    resp = json.loads(_ai_resp(rep, []))
    monkeypatch.setattr(AI, "LEDGER", str(tmp_path / "u.json"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-real")
    sent = {}

    class R:
        ok = True
        def json(self):
            return {"model": "claude-haiku-5-5", "stop_reason": "end_turn", "usage": {"input_tokens": 20000, "output_tokens": 5000},
                    "content": [{"type": "text", "text": json.dumps(resp)}]}

    def post(url, **kw):
        sent.update(url=url, body=kw["json"], headers=kw["headers"])
        return R()
    monkeypatch.setitem(sys.modules, "requests", types.SimpleNamespace(post=post))
    txt, usage = AI.call("anthropic", "claude-haiku-5-5", "paketas")
    assert set(json.loads(txt)["sections"]) == set(AI.AI_SECTIONS)
    assert sent["url"].endswith("/v1/messages") and sent["body"]["output_config"]["format"]["type"] == "json_schema"
    assert usage["cost_usd"] == pytest.approx(20000 / 1e6 * 0.10 + 5000 / 1e6 * 0.50)
    assert "test-not-real" not in json.dumps(usage)
    assert AI.price_for("claude-haiku-5-5", 150_000) == (0.50, 2.50)        # > 100 tūkst. – brangesnė pakopa
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        AI.call("anthropic", "claude-haiku-5-5", "x")


def test_ai_output_with_stringified_nested_objects_is_handled():
    full, _, _ = build()
    e = next(c for c in full["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    rep = _nodup(full)
    resp = json.loads(_ai_resp(rep, [("A", {"text": "Pajamos siekė 144 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]})]))
    resp["scenarios"] = json.dumps(resp["scenarios"])                       # Claude kartais grąžina įdėtą objektą kaip tekstą
    resp["sections"]["A"] = json.dumps(resp["sections"]["A"])
    resp["invalidation"] = "ne sąrašas"
    out = AI.validate_ai(json.dumps(resp), rep)
    assert [c["text"] for c in out["accepted"]] == ["Pajamos siekė 144 mln. $."]
    assert set(out["scenarios"]) == {"bear", "base", "bull"} and out["invalidation"] == []
    bad = dict(resp, sections="nesuprantamas tekstas")
    with pytest.raises(ValueError):
        AI.validate_ai(json.dumps(bad), rep)


def test_flat_schema_roundtrip_gives_same_validation():
    full, _, _ = build()
    e = next(c for c in full["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    rep = _nodup(full)
    flat = {"section_status": [{"section": "A", "status": "partial"}],
            "claims": [{"section": "A", "text": "Pajamos siekė 144 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]},
                       {"section": "G", "text": "Pajamos siekė 999 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]}],
            "scenarios": [{"name": n, "assumptions": ["x"], "required_developments": [], "key_risks": [], "supporting_evidence_ids": [e], "invalidated_if": []}
                          for n in ("bear", "base", "bull")],
            "invalidation": [], "unresolved": ["?"], "conflicts": []}
    out = AI.validate_ai(json.dumps(flat), rep)
    assert [c["text"] for c in out["accepted"]] == ["Pajamos siekė 144 mln. $."] and len(out["rejected"]) == 1
    assert set(out["scenarios"]) == {"bear", "base", "bull"} and out["section_status"]["A"] == "partial"
    sch = json.dumps(AI.output_schema_flat())
    assert sch.count('"additionalProperties": false') >= 6


# ---------------------------------------------------------------- užklausa 1.1 (Claude vertinimo išvados)
def test_prompt_v11_contains_required_rules():
    assert AI.PROMPT_VERSION == "research-prompt-1.3"
    for must in ("DO NOT DUPLICATE deterministic_claims", "SECTION MAP", "Do not leave G empty", "DATA AVAILABILITY",
                 "temporary or structural", "Never invent numbers", "No buy/sell", "Quality over quantity", "Competitive advantages"):
        assert must in AI.SYSTEM, must
    assert {"E", "H"} <= set(AI.AI_SECTIONS)
    assert set(json.loads(json.dumps(AI.output_schema_flat()))["properties"]["claims"]["items"]["properties"]["section"]["enum"]) == set(AI.AI_SECTIONS)


def test_evidence_pack_declares_available_data():
    rep, _, _ = build()
    pack = json.loads(AI.evidence_pack(rep))
    av = pack["available_data"]
    assert av["market_price"] is True and {"ps", "pe", "market_cap"} <= set(av["valuation_metrics_computed"])
    assert av["annual_report_text"]["item_1_business"] > 0 and av["annual_report_text"]["item_1a_risk_factors"] > 0
    assert "revenue" in av["deterministic_metrics_already_in_report"] and "fcf_prev" in av["deterministic_metrics_already_in_report"]
    assert "2024" in av["xbrl_fiscal_years"]
    nop, _, _ = build(price=False)
    assert json.loads(AI.evidence_pack(nop))["available_data"]["market_price"] is False


def test_duplicate_deterministic_fact_rejected_but_interpretation_kept():
    rep, _, _ = build()
    e = next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    txt = _ai_resp(rep, [
        ("E", {"text": "Pajamos siekė 144 mln. $.", "category": "VERIFIED_FACT", "evidence_ids": [e]}),
        ("E", {"text": "Pajamų augimas 20,0 % kartu su stabilia bendrąja marža rodo, kad augimas kol kas nevyksta kainų sąskaita; "
                       "ar tai tvaru, iš vienų metų duomenų nustatyti negalima.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]})])
    out = AI.validate_ai(txt, rep)
    assert [c["category"] for c in out["accepted"]] == ["ANALYST_INTERPRETATION"]
    assert any("dublikatas" in p for c in out["rejected"] for p in c["problems"])


def test_false_missing_data_claims_are_dropped():
    rep, _, _ = build()
    e = next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    resp = json.loads(_ai_resp(rep, [("H", {"text": "Vertinimo rodiklių pateikti negalima, nes kainos duomenų nėra.",
                                            "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]})]))
    resp["unresolved"] = ["Kainos duomenys nepateikti, todėl vertinimas negalimas.", "Nėra nepriklausomų TAM įverčių."]
    out = AI.validate_ai(json.dumps(resp), rep)
    assert not out["accepted"] and any("prieštarauja turimiems duomenims" in p for c in out["rejected"] for p in c["problems"])
    assert out["unresolved"] == ["Nėra nepriklausomų TAM įverčių."] and len(out["dropped_unresolved"]) == 1
    nop, _, _ = build(price=False)                       # be kainos – toks teiginys teisingas ir paliekamas
    assert AI.validate_ai(json.dumps(resp), nop)["unresolved"][0].startswith("Kainos")


def test_ai_can_write_financial_quality_and_valuation_sections_with_pit_rules():
    rep, _, _ = build()
    rev = next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    price = next(c for c in rep["claims"] if c.get("metric") == "price")["evidence_ids"][0]
    txt = _ai_resp(rep, [("E", {"text": "Pelningumas plonas, todėl augimo kokybę reikia stebėti.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [rev]}),
                         ("H", {"text": "Vertinimas priklauso nuo to, ar augimas išliks.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [price, rev]})])
    out = AI.validate_ai(txt, rep)
    assert {c["section"] for c in out["accepted"]} == {"E", "H"}
    reg = EV.Registry(RD_DATE)                           # H skyriuje šaltinis be datos – atmetamas (PIT taisyklė nepakeista)
    r2 = copy.deepcopy(rep)
    r2["sources"].append({"source_id": "Sx", "source_type": "financial_news", "tier": 6, "name": "Naujiena", "url_or_identifier": "u",
                          "publication_date": None, "date_status": "uncertain", "period_covered": None, "retrieved_at": "x", "sha256": "y"})
    r2["evidence"].append({"evidence_id": "Ex", "source_id": "Sx", "kind": "text_excerpt", "excerpt_or_data": "tekstas", "sha256": "z"})
    bad = AI.validate_ai(_ai_resp(r2, [("H", {"text": "Rinka vertina optimistiškai.", "category": "ANALYST_INTERPRETATION", "evidence_ids": ["Ex"]})]), r2)
    assert not bad["accepted"] and "data nežinoma" in " ".join(bad["rejected"][0]["problems"])


def test_prompt_change_recorded_in_report_meta():
    rep, B, reg = build()
    res = AI.validate_ai(_ai_resp(rep, []), rep)
    full = RP.assemble({"ticker": "ACME", "cik": 1, "name": "Acme Corp"}, RD_DATE, reg, B, "snap-test", "mock", "claude-haiku-5-5", res, {"cost_usd": 0})
    assert full["meta"]["prompt_version"] == "research-prompt-1.3" and full["meta"]["prompt_hash"] == AI.prompt_hash()
    assert "ai_dropped_unresolved" in full and SC.validate_report(full) == []


# ---------------------------------------------------------------- validatorius 1.2 (4 bendrovių vertinimo išvados)
def test_availability_check_is_sentence_level_and_specific():
    rep, _, _ = build()
    av = AI.available_data(rep)
    bad = ["Vertinimo rodikliai (kaina, rinkos kapitalizacija, EV/Sales, P/E) nėra įtraukti į analizę.",
           "Kainos duomenys nepateikti, todėl vertinimas negalimas.", "Vertinimo rodiklių pateikti negalima, nes kainos duomenų nėra.",
           "P/E šiame pakete nėra."]
    ok = ["Bruto pelnas, pardavimo savikaina ir veiklos pelnas nepateikti, todėl maržų analizė neįmanoma.",
          "Nėra konkurentų rinkos dalių ar kainodaros duomenų, todėl pranašumo patvirtinti negalima.",
          "Vertinimas remiasi viena mėnesio uždarymo kaina ir nėra prognozių ar konsensuso duomenų.",
          "Paketas neturi mokesčių eilučių, todėl priežasties nustatyti negalima. Tai svarbu vertinant P/E ir pelno kokybę.",
          "Kadangi pelno rodikliai neigiami, P/E nėra prasmingas.", "P/S vertinimas be palyginimo nėra interpretuojamas."]
    assert all(AI.contradicts_availability(t, av) for t in bad)
    assert not any(AI.contradicts_availability(t, av) for t in ok)


def test_number_parsing_lists_dates_and_ranges():
    assert [v for v, _ in AI._numbers("11, 2026 ir 5.02")] == [[11.0], [2026.0], [5.02]]
    assert AI._numbers("1 201 147 000 USD")[0][0] == [1201147000.0]
    rng = AI._numbers("nuo 469,32 iki 343,34 mlrd. $")
    assert 469.32e9 in rng[0][0] and rng[1][0] == [343.34e9]
    assert AI._numbers("2026-12-05") == []
    assert AI.numbers_supported("Per 12 mėnesių pateikti 107 dokumentai.", ['{"filings": 107}'])
    assert not AI.numbers_supported("Pateikti 108 dokumentai.", ['{"filings": 107}'])          # mažas sveikas skaičius – be 1 % tolerancijos
    ev = [json.dumps({"filing_date": "2025-12-11", "items": ["5.02"]}), json.dumps({"filing_date": "2026-01-29", "items": ["5.02"]})]
    assert AI.numbers_supported("2025-12-11, 2026-01-29 pateikti 8-K su punktu 5.02.", ev)
    assert not AI.numbers_supported("2025-12-12 pateiktas 8-K su punktu 5.02.", ev)               # išgalvota data atmetama
    assert AI.numbers_supported("Kaina 1,09 $ yra 2026-11 uždarymo kaina, ne 2026-12-05 kaina.", [json.dumps({"close": 1.09, "month": "2026-11"})],
                                ("2026-12-05", "2026-12"))
    assert AI.numbers_supported("Pinigai sumažėjo nuo 469,32 iki 343,34 mlrd. $.", [json.dumps({"value": 469317000000}), json.dumps({"value": 343338000000})])


def test_direction_check_catches_wrong_trend_words():
    rep, _, _ = build()                                  # pajamos 120 → 144, veiklos pelnas 10 → 10, pinigai 50 → 50
    assert AI.direction_conflicts("Pajamos 2024 m. sumažėjo, todėl augimas sustojo.", rep)
    assert not AI.direction_conflicts("Pajamos 2024 m. išaugo, o veiklos pelnas nepakito.", rep)
    assert AI.direction_conflicts("Augimas vyko be pajamų augimo.", rep)
    assert not AI.direction_conflicts("Pajamų kokybė pagerėjo.", rep)            # ne veiksnys – netikrinama
    assert not AI.direction_conflicts("Jei pajamos mažės, marža kris.", rep)     # ateities sąlyga – netikrinama
    assert not AI.direction_conflicts("2019 m. pajamos sumažėjo.", rep)          # kiti metai – netikrinama
    e = next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]
    out = AI.validate_ai(_ai_resp(rep, [("G", {"text": "Pajamos krito, todėl augimo nėra.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]}),
                                         ("G", {"text": "Pajamos augo, bet veiklos svertas neatsirado.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e]})]), rep)
    assert [c["text"][:12] for c in out["accepted"]] == ["Pajamos augo"]
    assert "kryptis prieštarauja" in out["rejected"][0]["problems"][0]


def test_loss_wording_inverts_direction():
    rep, _, _ = build()
    r = copy.deepcopy(rep)
    for c in r["claims"]:
        if c.get("metric") == "net_income":
            c["value"] = -50
        if c.get("metric") == "net_income_prev":
            c["value"] = -80
    assert not AI.direction_conflicts("Grynasis nuostolis sumažėjo.", r)          # nuostolis mažėja = pelnas kyla
    assert AI.direction_conflicts("Grynasis nuostolis padidėjo.", r)


def test_prefers_original_10k_over_amendment():
    rows = [{"form": "10-K", "accession": "a1", "filing_date": "2026-02-25"}, {"form": "10-K/A", "accession": "a2", "filing_date": "2026-04-30"},
            {"form": "10-K", "accession": "a0", "filing_date": "2025-02-26"}]
    tk, am = EV.latest_annual(rows)
    assert tk["accession"] == "a1" and am["accession"] == "a2"
    tk, am = EV.latest_annual([{"form": "10-K/A", "accession": "x", "filing_date": "2026-04-30"}])
    assert tk["accession"] == "x" and am is None


def test_split_items_prefers_titled_section_and_stops_at_signatures():
    long = "x " * 200
    paras = ["Item 1. Business", "Item 1A. Risk Factors", "Item 7. Management's Discussion",       # turinys
             "PART I", "Item 1. Business", "We make sensors. " + long, "Item 1A. Risk Factors", "Our risks may hurt us. " + long,
             "Item 7. Management's Discussion and Analysis", "We expect growth. " + long, "Item 8. Financial Statements",
             "Report of Independent Registered Public Accounting Firm", "We have audited. " + long,
             "Item 15. Exhibits", "Item 1. Something", "SIGNATURES", "Pursuant to the requirements of the Securities Exchange Act " + long,
             "KNOW ALL MEN BY THESE PRESENTS " + long + long + long]
    it = EV.split_items(paras)
    assert it["1"][0].startswith("We make sensors") and all("KNOW ALL" not in p and "Pursuant" not in p for p in it["1"])
    assert any(p.startswith("We have audited") for p in it["8"])                 # 8 punkte auditoriaus išvada lieka


def test_fcf_prev_and_validator_version_recorded():
    rep, B, reg = build()
    assert any(c.get("metric") == "fcf_prev" and c["value"] == 8e6 for c in rep["claims"])
    full = RP.assemble({"ticker": "ACME", "cik": 1, "name": "Acme Corp"}, RD_DATE, reg, B, "s", "mock", "claude-haiku-5-5",
                       AI.validate_ai(_ai_resp(rep, []), rep), {"cost_usd": 0})
    assert full["meta"]["validator_version"] == "ai-validator-1.5" and full["meta"]["engine_version"] == "v5-research-engine-1.14"


def test_split_items_takes_f_pages_when_item8_is_only_a_reference():
    long = "x " * 1500
    paras = ["Item 1. Business", "We make sensors. " + long, "Item 8. Financial Statements and Supplementary Data",
             "The financial statements are included in Item 15 of this report.", "Item 15. Exhibits", "Exhibit 3.1 Charter",
             "Report of Independent Registered Public Accounting Firm", "We have audited. " + long,
             "One customer accounted for 23% of total revenue.", "SIGNATURES", "Name Title"]
    it = EV.split_items(paras)
    assert any(p.startswith("We have audited") for p in it["8"]) and any("23%" in p for p in it["8"])
    assert all("Name Title" != p for p in it["8"]) and all("audited" not in p for p in it.get("15", []))


def test_split_items_titled_crossref_does_not_hide_real_text():
    long = "Risk could hurt us. " * 400
    paras = ["Item 1A. Risk Factors", "See the Risk Factors section on pages 9-33. " * 3, "Item 1B. Unresolved Staff Comments", "None.",
             "Item 1A", long, "Item 2. Properties", "We lease offices. " * 20]
    assert EV.split_items(paras)["1a"][0] == long


def test_running_part_header_does_not_cut_item_text():
    paras = ["Item 1A. Risk Factors.", "Risk one could hurt us. " * 20, "Part I", "Risk two could hurt us. " * 20, "Part II",
             "Item 5. Market", "Stock trades on NYSE. " * 10]
    it = EV.split_items(paras)
    assert any(p.startswith("Risk two") for p in it["1a"]) and not any("NYSE" in p for p in it["1a"])


# ---------------------------------------------------------------- išvestiniai rodikliai (DERIVED_METRIC)
from v5.research import derived as DV  # noqa: E402

FY = {"cur": ("2025-01-01", "2025-12-31"), "prev": ("2024-01-01", "2024-12-31")}


def synth(vals, unit="USD", periods=None, rd="2026-06-30"):
    """Minimali ataskaita išvestiniams rodikliams: vals = {metrika: (dabartinė, ankstesnė)}; None – reikšmės nėra."""
    periods = periods or {}
    claims, evidence, n = [], [], 0
    for m, pair in vals.items():
        for slot, v in zip(("cur", "prev"), pair):
            if v is None:
                continue
            n += 1
            st, en = periods.get((m, slot), FY[slot])
            if m in DV.INSTANT:
                st = None
            u = unit.get(m, "USD") if isinstance(unit, dict) else unit
            eid = f"E{n:04d}"
            evidence.append({"evidence_id": eid, "source_id": "S1", "kind": "xbrl_fact",
                             "excerpt_or_data": {"tag": m, "value": v, "unit": u, "start": st, "end": en}})
            claims.append({"claim_id": f"C{n:04d}", "section": "E", "text": f"{m} {v}", "category": "VERIFIED_FACT", "evidence_ids": [eid],
                           "origin": "deterministic", "metric": m if slot == "cur" else m + "_prev", "period": en, "value": v})
    r = {"meta": {"research_date": rd}, "claims": claims, "evidence": evidence}
    r["derived_metrics"] = DV.compute(r)
    return r


def dm(r, key, end="2025-12-31"):
    return next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-{key}-{end}")


CHG = "2024-12-31_2025-12-31"
BASE = {"revenue": (200.0, 100.0), "gross_profit": (80.0, 50.0), "operating_income": (20.0, 10.0), "net_income": (10.0, 8.0),
        "cfo": (30.0, 20.0), "capex": (5.0, 4.0), "sbc": (8.0, 6.0), "dividends": (4.0, 3.0), "buybacks": (6.0, 2.0)}


def test_derived_every_formula():
    r = synth(BASE)
    assert dm(r, "fcf")["value"] == 25 and dm(r, "fcf", "2024-12-31")["value"] == 16
    assert dm(r, "shareholder_returns")["value"] == 10 and dm(r, "fcf_minus_sbc")["value"] == 17
    assert dm(r, "gross_margin")["value"] == 0.4 and dm(r, "operating_margin")["value"] == 0.1
    assert dm(r, "net_margin")["value"] == 0.05 and dm(r, "fcf_margin")["value"] == 0.125
    assert dm(r, "returns_to_net_income")["value"] == 1.0 and dm(r, "returns_to_fcf")["value"] == 0.4
    assert dm(r, "returns_to_net_income", "2024-12-31")["value"] == 5 / 8
    ch = next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-chg_pct_revenue-{CHG}")
    ab = next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-chg_abs_revenue-{CHG}")
    assert ch["value"] == 1.0 and ab["value"] == 100 and ch["periods"]["from"]["end"] == "2024-12-31" and ch["periods"]["to"]["end"] == "2025-12-31"
    assert next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-chg_pct_fcf-{CHG}")["value"] == 25 / 16 - 1
    d = dm(r, "returns_to_net_income")                     # kilmė
    assert d["type"] == "DERIVED_METRIC" and d["formula"] and d["as_of"] == "2026-06-30" and d["status"] == "ok"
    assert {i["metric"] for i in d["inputs"]} == {"shareholder_returns", "net_income"} and len(d["input_evidence_ids"]) == 3
    assert dm(r, "fcf")["currency"] == "USD" and dm(r, "fcf")["scale"] == 1 and "FCF − akcijomis" in dm(r, "fcf_minus_sbc")["name"]
    assert DV.compute(r) == r["derived_metrics"] and DV.verify(r) == {}          # deterministiška ir pakartojama


def test_derived_missing_inputs_never_zero():
    r = synth({**BASE, "buybacks": (None, None)})
    assert dm(r, "shareholder_returns")["status"] == "unavailable" and "buybacks" in dm(r, "shareholder_returns")["reason"]
    assert dm(r, "returns_to_net_income")["value"] is None and dm(r, "returns_to_fcf")["status"] == "unavailable"
    r = synth({**BASE, "sbc": (None, 6.0)})
    assert dm(r, "fcf_minus_sbc")["status"] == "unavailable" and dm(r, "fcf_minus_sbc", "2024-12-31")["value"] == 10


def test_derived_zero_and_negative_denominators_and_negative_fcf():
    r = synth({**BASE, "revenue": (0.0, 100.0), "net_income": (-10.0, 0.0), "cfo": (3.0, 20.0)})
    assert dm(r, "gross_margin")["status"] == "unavailable" and "lygus 0" in dm(r, "gross_margin")["reason"]
    assert "neigiamas" in dm(r, "returns_to_net_income")["reason"]
    assert "lygus 0" in dm(r, "returns_to_net_income", "2024-12-31")["reason"]
    assert dm(r, "fcf")["value"] == -2 and "neigiamas" in dm(r, "returns_to_fcf")["reason"]
    pct = next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-chg_pct_net_income-{CHG}")
    assert pct["status"] == "unavailable" and "lygi 0" in pct["reason"]


def test_derived_sign_changes_and_negative_base():
    r = synth({**BASE, "net_income": (10.0, -5.0), "operating_income": (-3.0, 4.0), "cfo": (-10.0, -20.0)})
    g = lambda k: next(d for d in r["derived_metrics"] if d["metric_id"] == f"DM-{k}-{CHG}")
    assert g("chg_abs_net_income")["value"] == 15 and g("chg_abs_net_income")["sign_change"] == "negative_to_positive"
    assert g("chg_pct_net_income")["status"] == "unavailable" and "neigiama → teigiama" in g("chg_pct_net_income")["reason"]
    assert g("chg_abs_operating_income")["sign_change"] == "positive_to_negative" and g("chg_pct_operating_income")["value"] is None
    assert g("chg_abs_cfo")["value"] == 10 and "neigiama bazė" in g("chg_pct_cfo")["reason"]


def test_derived_currency_unit_and_period_mismatches():
    r = synth(BASE, unit={"revenue": "EUR"})
    assert "valiutos" in dm(r, "gross_margin")["reason"] and "valiutos" in next(
        d for d in r["derived_metrics"] if d["metric_id"] == f"DM-chg_pct_revenue-{CHG}")["reason"]
    r = synth(BASE, unit={"buybacks": "shares"})
    assert "valiutos / vieneto" in dm(r, "shareholder_returns")["reason"]
    r = synth(BASE, periods={("gross_profit", "cur"): ("2024-10-01", "2025-09-30")})
    assert any("skirtingi" in (d["reason"] or "") for d in r["derived_metrics"] if d["metric_id"].startswith("DM-gross_margin"))
    r = synth(BASE, periods={("revenue", "cur"): ("2025-10-01", "2025-12-31")})          # ketvirtis, ne metai
    assert "ne metinis" in dm(r, "gross_margin")["reason"]
    r = synth(BASE, periods={("revenue", "prev"): ("2022-01-01", "2022-12-31")})          # ne gretimi metai
    assert "nepalyginami" in next(d for d in r["derived_metrics"] if d["metric_id"].startswith("DM-chg_pct_revenue"))["reason"]


def _dm_report():
    rep, _, _ = build(price=False)
    return rep, next(c for c in rep["claims"] if c.get("metric") == "revenue")["evidence_ids"][0]


def test_ai_claims_with_derived_metrics_validated():
    rep, e = _dm_report()
    gm = next(d for d in rep["derived_metrics"] if d["metric_id"].startswith("DM-chg_pct_revenue"))
    assert gm["display"] == "20,0 %"
    mk = lambda text, ids, cat="ANALYST_INTERPRETATION": ("G", {"text": text, "category": cat, "evidence_ids": [e], "derived_metric_ids": ids})
    out = AI.validate_ai(_ai_resp(rep, [
        mk("Pajamos augo 20,0 %, todėl augimas spartus, bet vienų metų duomenų nepakanka tvarumui.", [gm["metric_id"]]),
        mk("Pajamos augo 20 %.", [gm["metric_id"]]),
        mk("Pajamos augo 25 %.", [gm["metric_id"]]),                                              # neteisinga reikšmė
        mk("Pajamos augo 20,0 %.", ["DM-neegzistuoja"]),                                          # nežinomas ID
        mk("Pajamos augo 20,0 %.", [gm["metric_id"]], "VERIFIED_FACT"),                           # ne SEC faktas
        mk("Pajamos padidėjo 24,0 mln. $.", []),                                                  # be ID – tokio skaičiaus nėra įrodymuose
    ]), rep)
    acc = [c["text"] for c in out["accepted"]]
    assert acc == ["Pajamos augo 20,0 %, todėl augimas spartus, bet vienų metų duomenų nepakanka tvarumui.", "Pajamos augo 20 %."]
    a0 = out["accepted"][0]
    assert a0["derived_metric_ids"] == [gm["metric_id"]] and set(gm["input_evidence_ids"]) <= set(a0["evidence_ids"])
    probs = {c["text"] + str(c.get("derived_metric_ids")): " ".join(c["problems"]) for c in out["rejected"]}
    assert any("25 %" in k and "tekste nenurodyta" in v for k, v in probs.items())                # 25 % ≠ cituoto rodiklio 20,0 %
    assert any("nežinomas išvestinis rodiklis" in v for v in probs.values())
    assert any("nėra tiesioginis SEC faktas" in v for v in probs.values())
    assert any(k.startswith("Pajamos padidėjo 24,0") for k in probs)
    ab = next(d for d in rep["derived_metrics"] if d["metric_id"].startswith("DM-chg_abs_revenue"))
    assert AI.validate_ai(_ai_resp(rep, [mk("Pajamos padidėjo 24,0 mln. $.", [ab["metric_id"]])]), rep)["accepted"]


def test_derived_rounding_tolerance():
    d = [0.574800]                                         # 57,48 %
    assert AI.numbers_supported("apie 57 %", [], dm_values=d) and AI.numbers_supported("57,5 %", [], dm_values=d)
    assert AI.numbers_supported("57,48 %", [], dm_values=d)
    assert not AI.numbers_supported("58 %", [], dm_values=d) and not AI.numbers_supported("57,4 %", [], dm_values=d)
    assert AI.numbers_supported("apie 34 mlrd. $", [], dm_values=[33.61e9]) and not AI.numbers_supported("33,5 mlrd. $", [], dm_values=[33.61e9])


def test_unavailable_tampered_and_invalid_evidence_derived_metrics_rejected():
    rep, e = _dm_report()
    na = next(d for d in rep["derived_metrics"] if d["status"] == "unavailable")
    r2 = copy.deepcopy(rep)
    t = next(d for d in r2["derived_metrics"] if d["metric_id"].startswith("DM-chg_pct_revenue"))
    t["value"], t["display"] = 0.5, "50,0 %"                                                      # suklastota reikšmė
    out = AI.validate_ai(_ai_resp(r2, [("G", {"text": "Pajamos augo 50,0 %.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e],
                                              "derived_metric_ids": [t["metric_id"]]}),
                                       ("E", {"text": "Rodiklis neprasmingas.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e],
                                              "derived_metric_ids": [na["metric_id"]]})]), r2)
    ps = " ".join(p for c in out["rejected"] for p in c["problems"])
    assert [c["text"] for c in out["accepted"]] == ["Rodiklis neprasmingas."] and "nepakartojamas" in ps   # neprieinamą galima cituoti aiškinant
    bad = AI.validate_ai(_ai_resp(r2, [("E", {"text": "Rodiklis rodo augimą.", "category": "ANALYST_INTERPRETATION", "evidence_ids": [e],
                                              "derived_metric_ids": [na["metric_id"]]})]), r2)
    assert not bad["accepted"] and "neprieinamas" in bad["rejected"][0]["problems"][0]
    r3 = copy.deepcopy(rep)
    r3["derived_metrics"][0]["input_evidence_ids"] = ["Eneegzistuoja"]
    assert DV.verify(r3) and any("nėra įvesties įrodymų" in x for x in SC.validate_report(r3))


def test_derived_metrics_in_pack_report_and_render():
    rep, B, reg = build()
    pack = json.loads(AI.evidence_pack(rep))
    assert pack["derived_metrics"] and all(set(x) >= {"id", "formula", "value", "periods", "status"} for x in pack["derived_metrics"])
    assert "derived_metric_ids" in json.dumps(AI.output_schema_flat()) and "11. CALCULATIONS" in AI.SYSTEM
    assert SC.validate_report(rep) == [] and "DERIVED_METRIC" in RD.render(rep)
    old = copy.deepcopy(rep)
    del old["derived_metrics"]
    assert SC.validate_report(old) == []                   # senos (užšaldytos) ataskaitos be šio lauko lieka tinkamos


def test_jpm_shareholder_returns_from_frozen_source_data():
    """JPM: „išmokos išaugo nuo 57 % iki 84 % grynojo pelno“ – perskaičiuojama iš užšaldytų XBRL faktų (be AI, be tinklo)."""
    path = os.path.join(os.path.dirname(__file__), "..", "research_registry", "JPM_19617", "2026-12-05", "v2", "report.json")
    if not os.path.exists(path):
        pytest.skip("JPM užšaldyta ataskaita nerasta")
    r = json.load(open(path))
    base = copy.deepcopy(r)
    base["claims"] = [c for c in r["claims"] if c.get("origin") == "deterministic"]
    base["derived_metrics"] = DV.compute(base)
    ev = {x["evidence_id"]: x["excerpt_or_data"] for x in base["evidence"]}
    fact = lambda tag, end: next(v["value"] for v in ev.values() if isinstance(v, dict) and v.get("tag") == tag and v.get("end") == end)
    for end in ("2024-12-31", "2025-12-31"):
        d = next(x for x in base["derived_metrics"] if x["metric_id"] == f"DM-returns_to_net_income-{end}")
        expect = (fact("PaymentsOfDividends", end) + fact("PaymentsForRepurchaseOfCommonStock", end)) / fact("NetIncomeLoss", end)
        assert d["status"] == "ok" and abs(d["value"] - expect) < 1e-12
        sr = next(x for x in base["derived_metrics"] if x["metric_id"] == f"DM-shareholder_returns-{end}")
        assert {i["metric"] for i in sr["inputs"]} == {"dividends", "buybacks"} and {i["end"] for i in sr["inputs"]} == {end}
        assert {i["end"] for i in d["inputs"]} == {end} and {i["start"] for i in d["inputs"]} == {end[:4] + "-01-01"}
    ids = ["DM-shareholder_returns-2024-12-31", "DM-shareholder_returns-2025-12-31", "DM-returns_to_net_income-2024-12-31",
           "DM-returns_to_net_income-2025-12-31"]
    e = next(c for c in base["claims"] if c.get("metric") == "net_income")["evidence_ids"][0]
    mk = lambda t: ("D", {"text": t, "category": "ANALYST_INTERPRETATION", "evidence_ids": [e], "derived_metric_ids": ids})
    out = AI.validate_ai(_ai_resp(base, [
        mk("Kapitalo grąžinimas akcininkams išaugo nuo maždaug 34 mlrd. $ iki maždaug 48 mlrd. $. Tai sudarė apie 57 % grynojo pelno "
           "2024 m. ir apie 84 % 2025 m."),
        mk("Kapitalo grąžinimas akcininkams išaugo nuo maždaug 34 mlrd. $ iki maždaug 48 mlrd. $. Tai sudarė apie 57 % grynojo pelno "
           "2024 m. ir apie 84,5 % 2025 m.")]), base)
    assert len(out["accepted"]) == 1 and out["accepted"][0]["text"].endswith("apie 84,5 % 2025 m.")       # 84,52 % apvalinama į 85 %, ne 84 %
    assert "DM-returns_to_net_income-2025-12-31, bet jo reikšmė (84,5 %) tekste nenurodyta" in out["rejected"][0]["problems"][0]


# ---------------------------------------------------------------- validatorius 1.4 (v3 vertinimo išvados)
def _frozen(ticker, version="v3"):
    path = os.path.join(os.path.dirname(__file__), "..", "research_registry", ticker, "2026-12-05", version, "report.json")
    if not os.path.exists(path):
        pytest.skip("užšaldyta ataskaita nerasta")
    r = json.load(open(path))
    base = copy.deepcopy(r)
    base["claims"] = [c for c in r["claims"] if c.get("origin") == "deterministic"]
    return base


def _one(rep, text, ids, sec="E", cat="ANALYST_INTERPRETATION"):
    e = next(c for c in rep["claims"] if c.get("metric") == "net_income")["evidence_ids"][0]
    return AI.validate_ai(_ai_resp(rep, [(sec, {"text": text, "category": cat, "evidence_ids": [e], "derived_metric_ids": ids})]), rep)


def test_cited_derived_metric_value_must_be_in_text():
    rep = _frozen("JPM_19617")
    i25 = "DM-returns_to_net_income-2025-12-31"
    assert not _one(rep, "Akcininkams grąžinamų lėšų dalis 2025 m. smarkiai išaugo.", [i25])["accepted"]        # be reikšmės
    assert _one(rep, "Akcininkams grąžinta 84,5 % 2025 m. grynojo pelno.", [i25])["accepted"]
    assert _one(rep, "Akcininkams grąžinta apie 85 % 2025 m. grynojo pelno.", [i25])["accepted"]
    r = _one(rep, "Akcininkams grąžinta 84,5 % 2025 m. grynojo pelno.", [i25, "DM-chg_pct_equity-2024-12-31_2025-12-31"])
    assert not r["accepted"] and "chg_pct_equity" in r["rejected"][0]["problems"][0]                          # nesusijęs citavimas


def test_returns_exceeded_net_income_checked_against_ratio():
    rep = _frozen("JPM_19617")
    i25 = "DM-returns_to_net_income-2025-12-31"
    r = _one(rep, "Akcininkams grąžinamos sumos 2025 m. viršijo grynąjį pelną (84,5 %).", [i25])
    assert not r["accepted"] and "palyginimas prieštarauja" in " ".join(r["rejected"][0]["problems"])
    assert _one(rep, "Akcininkams grąžinamos sumos 2025 m. buvo mažesnės už grynąjį pelną (84,5 %).", [i25])["accepted"]
    r = _one(rep, "Akcininkams grąžinamos sumos 2025 m. viršijo grynąjį pelną.", [])                         # ir be citavimo
    assert not r["accepted"]
    mo = _frozen("MO_764180")
    ids = ["DM-returns_to_fcf-2024-12-31", "DM-returns_to_fcf-2025-12-31", "DM-returns_to_net_income-2025-12-31"]
    ok = _one(mo, "2024 m. grąžinimai akcininkams viršijo laisvąjį pinigų srautą (119,0 %), o 2025 m. jie buvo mažesni už FCF (87,7 %), "
                  "bet viršijo grynąjį pelną (114,6 %).", ids, "D")
    assert ok["accepted"], ok["rejected"]


def test_more_than_comparisons_checked_against_cited_kind():
    mo = _frozen("MO_764180")
    absd = ["DM-chg_abs_revenue-2024-12-31_2025-12-31", "DM-chg_abs_cogs-2024-12-31_2025-12-31"]
    pctd = ["DM-chg_pct_revenue-2024-12-31_2025-12-31", "DM-chg_pct_cogs-2024-12-31_2025-12-31"]
    r = _one(mo, "Pajamos sumažėjo 739,0 mln. $, bet savikaina mažėjo labiau (480,0 mln. $).", absd)
    assert not r["accepted"] and "palyginimas prieštarauja" in " ".join(r["rejected"][0]["problems"])
    assert _one(mo, "Pajamos sumažėjo 3,1 %, bet savikaina mažėjo labiau (7,9 %).", pctd)["accepted"]
    ok = _one(mo, "Veiklos pelnas krito labiau (1,34 mlrd. $) nei bendrasis pelnas augo (175,0 mln. $).",
              ["DM-chg_abs_operating_income-2024-12-31_2025-12-31", "DM-chg_abs_gross_profit-2024-12-31_2025-12-31"])
    assert ok["accepted"], ok["rejected"]
    assert not AI.comparison_conflicts("Bendrovė teigia, kad įdiegė daugiau nei 74 000 sistemų.", mo)
    assert not AI.comparison_conflicts("Bendroji marža pagerėjo iki mažiau neigiamos.", mo)


def test_direction_check_covers_derived_margins():
    snow = _frozen("SNOW_1640147")                          # veiklos marža −40,2 % → −30,6 %
    assert not AI.direction_conflicts("Veiklos marža pagerėjo.", snow)
    assert AI.direction_conflicts("Veiklos marža sumažėjo.", snow)


def test_unavailable_metric_may_be_cited_only_to_explain():
    mo = _frozen("MO_764180")
    na = "DM-chg_pct_equity-2024-12-31_2025-12-31"
    assert _one(mo, "Nuosavas kapitalas sumažėjo 1,26 mlrd. $; procentinis pokytis neprasmingas dėl neigiamos bazės.",
                ["DM-chg_abs_equity-2024-12-31_2025-12-31", na], "F")["accepted"]
    assert not _one(mo, "Nuosavas kapitalas krito 56 %.", [na], "F")["accepted"]


def test_word_dates_are_checked_as_dates():
    ev = ['{"filing_date": "2026-03-10", "items": ["5.02"]}', '{"filing_date": "2026-06-04"}', '{"filing_date": "2026-09-23"}']
    assert AI.normalize_word_dates("2026 m. kovo 10, birželio 4 ir rugsėjo 23 dienomis") == "2026 m. 2026-03-10, 2026-06-04 ir 2026-09-23 dienomis"
    assert AI.numbers_supported("Bendrovė 2026 m. kovo 10, birželio 4 ir rugsėjo 23 dienomis pateikė 8-K (5.02).", ev)
    assert not AI.numbers_supported("Bendrovė 2026 m. kovo 11 d. pateikė 8-K.", ev)                       # išgalvota diena
    assert AI.numbers_supported("Pranešimas pateiktas kovo 10 d.", ev) and AI.normalize_word_dates("March 10, 2026") == "2026-03-10"


# ---------------------------------------------------------------- validatorius 1.5 / variklis 1.11 (v4 regresijos)
def _v4(ticker):
    return _frozen(ticker, "v4")


def test_v4_jpm_unavailable_explanations_now_accepted():
    jpm = _v4("JPM_19617")
    t1 = ("Pajamos 2025 m. padidėjo 2,8 %, tačiau grynasis pelnas sumažėjo 2,4 %, o grynoji marža sumažėjo nuo 32,9 % iki 31,3 %. "
          "Veiklos marža ir veiklos pelnas nėra pateikti, todėl sąnaudų ar atidėjinių vaidmuo negali būti patikrintas.")
    ids1 = ["DM-chg_pct_revenue-2024-12-31_2025-12-31", "DM-chg_pct_net_income-2024-12-31_2025-12-31", "DM-net_margin-2024-12-31",
            "DM-net_margin-2025-12-31", "DM-operating_margin-2025-12-31"]
    t2 = ("Akcijomis atlyginta išlaidos išaugo 3,1 %, o pajamos – 2,8 %, todėl akcijomis atlyginimo sąnaudos auga kiek greičiau nei pajamos. "
          "Koreguotas FCF (FCF minus SBC) negali būti apskaičiuotas, nes capex nėra pateiktas.")
    ids2 = ["DM-chg_pct_sbc-2024-12-31_2025-12-31", "DM-chg_pct_revenue-2024-12-31_2025-12-31", "DM-fcf_minus_sbc-2025-12-31"]
    assert _one(jpm, t1, ids1)["accepted"], _one(jpm, t1, ids1)["rejected"]
    assert _one(jpm, t2, ids2)["accepted"], _one(jpm, t2, ids2)["rejected"]
    # JPM H (cituotas rodiklis be reikšmės) – taisyklė lieka
    h = _one(jpm, "P/E 15,0 grindžiamas grynuoju pelnu, kuris mažėjo.", ["DM-chg_pct_net_income-2024-12-31_2025-12-31"], "H")
    assert not h["accepted"] and "tekste nenurodyta" in h["rejected"][0]["problems"][0]


def test_unavailable_explanation_never_supports_numbers():
    jpm = _v4("JPM_19617")
    na = "DM-fcf_minus_sbc-2025-12-31"
    for t in ("Koreguotas FCF negali būti apskaičiuotas, nes capex nėra pateiktas.", "Adjusted FCF cannot be calculated because capex is not reported.",
              "Koreguoto FCF neįmanoma apskaičiuoti – trūksta capex.", "Adjusted FCF is unavailable (missing input)."):
        assert _one(jpm, t, [na])["accepted"], t
    bad = _one(jpm, "Koreguotas FCF negali būti apskaičiuotas, bet jis siekia apie -12,3 mlrd. $.", [na])
    assert not bad["accepted"]                                                       # skaičius be pagrindo – atmetamas
    assert not _one(jpm, "Koreguotas FCF išaugo.", [na])["accepted"]                # be aiškinimo – neprieinamo cituoti negalima


def test_price_target_negation_lt_en():
    ok = ["Kaina tokiu atveju priklauso nuo augimo; ši interpretacija nėra kainos tikslas.", "Tai nėra kainos tikslas.",
          "Kainos tikslas nenustatomas.", "Tikslinės kainos nepateikiame.", "Jokio kainos tikslo nėra.", "This is not a price target.",
          "No price target is provided.", "The price target is not set.", "We do not provide a target price.",
          "Šis vertinimas nelaikytinas kainos tikslu."]
    bad = ["Kainos tikslas – 350 $.", "Tikslinė kaina 350 $.", "Mūsų kainos tikslas yra 350 $.", "Our price target is $350.",
           "Target price: $350.", "Tai ne rekomendacija, o kainos tikslas 300 $.", "Ne tik augimas, bet ir kainos tikslas 300 $.",
           "Tai nėra rekomendacija, bet kainos tikslas yra 300 $.", "Strong buy.", "This is not a strong buy.",
           "Rekomenduojame pirkti.", "70 % tikimybė."]
    assert [t for t in ok if SC.forbidden_claim(t)] == []
    assert [t for t in bad if not SC.forbidden_claim(t)] == []
    assert not SC.forbidden_claim("Bendrovė rašo: „our price target is $350“.")    # citata – bendrovės žodžiai


def test_v4_snow_valuation_claim_with_negated_target_accepted():
    snow = _v4("SNOW_1640147")
    t = ("Akcijos kaina pagal 2026-11 mėn. uždarymą yra 291,21 $, o P/S rodiklis (22,1) yra aukštas, palyginti su 23,9 % FCF marža. "
         "Kaina tokiu atveju priklauso nuo tolesnio pajamų augimo; ši interpretacija nėra kainos tikslas.")
    out = _one(snow, t, ["DM-fcf_margin-2026-01-31"], "H")
    assert out["accepted"], out["rejected"]
    assert not _one(snow, "P/S (22,1) aukštas, todėl kainos tikslas – 250 $.", [], "H")["accepted"]


def test_concentration_classification_regressions():
    C = EV.classify_concentration
    snow71 = ("(1) Third-party cloud infrastructure expenses incurred in connection with customers’ use of the Snowflake platform and the deployment "
              "and maintenance of the platform on public clouds, including different regional deployments, represented approximately 71 %, 65 %, "
              "and 67 % for the fiscal years ended January 31, 2026, 2025, and 2024, respectively.")
    snow68 = "Such customers represented approximately 68% and 66% of our product revenue for the trailing 12 months ended January 31, 2026 and 2025, respectively."
    mo = ("For the years ended December 31, 2025, 2024 and 2023, we had one customer that accounted for approximately 23 %, 22 % and 25 % of our "
          "consolidated net revenues, respectively, and one customer that accounted for approximately 19 %, 20 % and 23 % of our consolidated net revenues.")
    assert C(snow71)[0] == "not_customer" and C(snow68)[0] == "group"
    assert C(mo) == ("single", 23.0)                                             # pirmas (naujausių metų) procentas, ne didžiausias (25)
    assert C("No other customer accounted for more than 10% of our consolidated net revenues.")[0] == "negated"
    assert C("No customer represented more than 10% of total net sales.")[0] == "negated"
    assert C("Customer A accounted for 15% of revenue.")[0] == "single" and C("Our top ten customers accounted for 45% of revenue.")[0] == "group"
    assert C("Payments to our largest supplier represented 30% of cost of revenue.")[0] is None or C(
        "Payments to our largest supplier represented 30% of cost of revenue.")[0] != "single"


def test_concentration_flags_only_for_single_customer_evidence():
    snow71 = ("Third-party cloud infrastructure expenses incurred in connection with customers’ use of the platform represented approximately 71 % "
              "for the fiscal year ended January 31, 2026.")
    snow68 = "Such customers represented approximately 68% and 66% of our product revenue for the trailing 12 months ended January 31, 2026 and 2025."
    rep, B, _ = build(html=HTML.replace("One customer accounted for 23% of total revenue in 2024 and another customer represented 12% of accounts receivable at year end.",
                                        snow71 + " " + snow68))
    flags = [c for c in rep["claims"] if c.get("rule") == "customer_concentration"]
    assert flags == []
    assert any(c.get("metric") == "customer_group_share" for c in rep["claims"])
    assert not any(c.get("metric") == "customer_concentration" for c in rep["claims"])
    miss = [m for m in rep["sections"]["E"]["missing_data"] if m["metric"] == "customer_concentration"]
    assert miss and "grupės" in miss[0]["note"]
    rep2, _, _ = build()                                                         # vieno kliento atvejis – vėliava lieka
    f2 = [c for c in rep2["claims"] if c.get("rule") == "customer_concentration"]
    assert len(f2) == 1 and "23 %" in f2[0]["text"] and "vienas klientas" in f2[0]["text"]
