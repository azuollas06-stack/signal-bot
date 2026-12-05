"""V5 1 etapo testai: saugykla ir kilmė, 8-K klasifikavimas ir PIT, XBRL aprėptis, EODHD susiejimas ir vartai."""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v5 import eodhd as EO  # noqa: E402
from v5 import events_8k as E8  # noqa: E402
from v5 import store as ST  # noqa: E402
from v5 import xbrl_coverage as XC  # noqa: E402


def test_raw_store_is_immutable_and_versioned(tmp_path):
    """1. Tas pats turinys – tas pats įrašas; kitas turinys – nauja versija; senas failas lieka."""
    rs = ST.RawStore(str(tmp_path / "raw"), man_dir=str(tmp_path / "m"))
    a = rs.put_bytes("src", "x.json", b"1", url="https://h/x?api_token=SECRET")
    a2 = rs.put_bytes("src", "x.json", b"1")
    b = rs.put_bytes("src", "x.json", b"2")
    assert a["id"] == a2["id"] and a["id"] != b["id"]
    assert os.path.exists(a["path"]) and os.path.exists(b["path"])
    assert "SECRET" not in open(rs.man_path).read()
    open(a["path"], "wb").write(b"changed")
    assert rs.verify() == [a["id"]]


def test_lineage_requires_inputs_and_traces_to_raw(tmp_path):
    """2. Processed be įvesčių neleidžiamas; grandinė atsekama iki raw."""
    rs = ST.RawStore(str(tmp_path / "raw"), man_dir=str(tmp_path / "m"))
    r = rs.put_bytes("src", "a.txt", b"abc")
    lin = ST.Lineage(man_dir=str(tmp_path / "m"))
    p = tmp_path / "out.csv"
    p.write_text("x\n1\n")
    with pytest.raises(ValueError):
        lin.record("x", str(p), [], "t")
    p1 = lin.record("first", str(p), [r["id"]], "t")
    p2 = tmp_path / "out2.csv"
    p2.write_text("y\n2\n")
    p2r = lin.record("second", str(p2), [p1["id"]], "t2")
    raws, missing = lin.trace(p2r["id"], rs.man)
    assert raws == [r["id"]] and missing == []


def test_encryption_roundtrip():
    """3. Licencijuoti duomenys šifruojami; neteisingas raktas neatšifruoja."""
    blob = ST.encrypt_bytes(b"licensed data", "k1")
    assert ST.decrypt_bytes(blob, "k1") == b"licensed data"
    with pytest.raises(Exception):
        ST.decrypt_bytes(blob, "k2")
    assert b"licensed" not in blob


def test_redact_hides_tokens():
    """4. Raktai pašalinami iš URL."""
    u = ST.redact("https://eodhd.com/api/eod/X.US?api_token=abc123&fmt=json")
    assert "abc123" not in u and "api_token=***" in u


def test_8k_item_parsing_and_categories():
    """5. Punktai išskaidomi, neteisingi atmetami; kategorijos priskiriamos."""
    assert E8.parse_items("2.02,9.01") == ("2.02", "9.01")
    assert E8.parse_items("1.01; 2.03,xx,") == ("1.01", "2.03")
    assert E8.parse_items(None) == ()
    cats = E8.categories(("4.02", "5.02"))
    assert "restatement" in cats and "accounting_flag" in cats and "management_change" in cats
    assert E8.categories(("9.01",)) == ()


def _events():
    rows = [{"cik": 1, "accession": "a1", "form": "8-K", "filing_date": "2015-03-01", "acceptance": None, "report_date": "2015-02-27", "items_raw": "1.01", "primary_doc": ""},
            {"cik": 1, "accession": "a2", "form": "8-K", "filing_date": "2015-11-01", "acceptance": None, "report_date": "2015-10-30", "items_raw": "4.02", "primary_doc": ""},
            {"cik": 1, "accession": "a3", "form": "8-K", "filing_date": "2016-01-05", "acceptance": None, "report_date": "2015-12-30", "items_raw": "1.03", "primary_doc": ""},
            {"cik": 1, "accession": "a4", "form": "8-K/A", "filing_date": "2015-06-01", "acceptance": None, "report_date": "2015-05-01", "items_raw": "1.01", "primary_doc": ""},
            {"cik": 1, "accession": "a4", "form": "8-K/A", "filing_date": "2015-06-01", "acceptance": None, "report_date": "2015-05-01", "items_raw": "1.01", "primary_doc": ""}]
    return E8.frame(rows)


def test_8k_features_point_in_time():
    """6. Įvykis, kurio ataskaitos data iki t, bet pateiktas po t, NEĮTRAUKIAMAS; pataisymai neskaičiuojami; dublikatai šalinami."""
    ev = _events()
    assert len(ev) == 4
    f = E8.features(ev, pd.DataFrame({"cik": [1, 2], "t": ["2015-12-31", "2015-12-31"]}))
    assert f.loc[0, "k8_agreement_12m"] == 1 and f.loc[0, "k8_restatement_12m"] == 1
    assert f.loc[0, "k8_distress_12m"] == 0
    assert f.loc[0, "k8_days_since_restatement"] == (pd.Timestamp("2015-12-31") - pd.Timestamp("2015-11-01")).days
    assert f.loc[1, "k8_total_12m"] == 0


def test_8k_coverage_counts():
    """7. Aprėptis: kiek tinkamų įmonių turėjo 8-K tais metais."""
    ev = _events()
    cov = E8.coverage(ev, pd.DataFrame({"cik": [1, 2], "year": [2015, 2015]}))
    assert cov["eligible_coverage"][2015]["with_8k_in_year"] == 0.5
    assert cov["per_year"][2015]["amendments"] == 1


def test_xbrl_scan_point_in_time_and_families():
    """8. Šeimos atpažįstamos pagal žymas; viešoji dalis tik iš iki metų pabaigos pateiktų duomenų."""
    cf = {"facts": {"us-gaap": {
        "ConcentrationRiskPercentage1": {"units": {"pure": [{"end": "2015-12-31", "val": 0.3, "filed": "2016-03-01", "form": "10-K"}]}},
        "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths": {"units": {"USD": [{"end": "2014-12-31", "val": 5, "filed": "2015-03-01", "form": "10-K"}]}},
        "Revenues": {"units": {"USD": [{"end": "2015-12-31", "val": 1, "filed": "2016-03-01", "form": "10-K"}]}}},
        "dei": {"EntityPublicFloat": {"units": {"USD": [{"end": "2015-06-30", "val": 5e7, "filed": "2016-03-01"},
                                                         {"end": "2014-06-30", "val": 4e7, "filed": "2015-03-01"}]}}}}}
    fam, pf = XC.scan_company(cf, [2015, 2016])
    assert 2016 in fam["customer_concentration"] and 2015 not in fam["customer_concentration"]
    assert 2015 in fam["debt_maturity"]
    assert pf[2015] == (4e7, 549) and pf[2016][0] == 5e7


def _need():
    return pd.DataFrame([{"cik": 10, "name": "Alpha Inc", "years": [2014, 2015], "first_year": 2014, "last_year": 2015, "exited": True, "exit_date": "2016-05-01", "exit_type": "acquired"},
                         {"cik": 20, "name": "Beta Corp", "years": [2014], "first_year": 2014, "last_year": 2014, "exited": True, "exit_date": "2015-02-01", "exit_type": "bankrupt"},
                         {"cik": 30, "name": "Gamma Holdings", "years": [2014], "first_year": 2014, "last_year": 2014, "exited": True, "exit_date": "2015-02-01", "exit_type": None},
                         {"cik": 40, "name": "Delta Ltd", "years": [2014], "first_year": 2014, "last_year": 2014, "exited": True, "exit_date": "2015-02-01", "exit_type": None}])


def test_matching_counts_only_unique_cik():
    """9. Patvirtinta tik vienintelis CIK atitikmuo; keli – dviprasmiška; pavadinimas – tik „tikėtina“."""
    idmap = pd.DataFrame({"symbol": ["ALP.US", "BET.US", "BET2.US", "PREF.US"], "cik": ["10", "20", "20", "10"]})
    idmap["sym"], idmap["cik_i"] = idmap.symbol.map(EO.norm_symbol), pd.to_numeric(idmap.cik)
    active = pd.DataFrame({"Code": [], "Name": []}).assign(sym=[], delisted=[])
    delisted = pd.DataFrame({"Code": ["ALP", "BET", "BET2", "GAM"], "Name": ["Alpha Inc", "Beta Corp", "Beta Corp B", "Gamma Holdings Inc."]})
    delisted["sym"], delisted["delisted"] = delisted.Code.map(EO.norm_symbol), True
    m = EO.match(_need(), idmap, active, delisted).set_index("cik")
    assert m.loc[10, "status"] == "confirmed_cik" and m.loc[10, "symbol"] == "ALP"     # PREF – ne paprastoji akcija
    assert m.loc[20, "status"] == "ambiguous_cik" and pd.isna(m.loc[20, "symbol"])
    assert m.loc[30, "status"] == "probable_name"
    assert m.loc[40, "status"] == "not_found"


def test_price_coverage_rules():
    """10. Kaina turi būti kiekvienų tinkamų metų pabaigoje ir tęstis iki SEC išbraukimo."""
    bars = [{"date": d} for d in ("2014-12-31", "2015-12-31", "2016-04-29")]
    assert EO.price_coverage(bars, [2014, 2015], "2016-05-01")["ok"]
    assert not EO.price_coverage(bars, [2014, 2015, 2016], None)["ok"]
    short = [{"date": d} for d in ("2014-12-31", "2015-12-31")]
    r = EO.price_coverage(short, [2014, 2015], "2016-09-01")
    assert not r["ok"] and not r["reaches_exit"]
    assert not EO.price_coverage([], [2014])["ok"]


def test_decision_thresholds():
    """11. Patvirtinti slenksčiai: ≥ 90 % tęsti, 80–90 % analizė, < 80 % sustoti."""
    assert EO.decision(0.95) == "tęsti" and EO.decision(0.90) == "tęsti"
    assert EO.decision(0.85) == "atskira analizė" and EO.decision(0.80) == "atskira analizė"
    assert EO.decision(0.79) == "sustoti" and EO.decision(None) == "nevertinta"


def test_summary_coverage_excludes_probable_and_failed_prices():
    """12. Aprėptis = patvirtinti CIK su tinkamomis kainomis / visos reikalingos."""
    m = _need().assign(status=["confirmed_cik", "ambiguous_cik", "probable_name", "confirmed_cik"], symbol=["A", None, "G", "D"], candidates=[["A"], ["B", "C"], ["G"], ["D"]])
    pc = pd.DataFrame({"cik": [10, 40], "ok": [True, False], "reason": [None, "trūksta metų pabaigos kainų"]})
    s = EO.summarize(m, pc, "t")
    assert s["coverage"] == 0.25 and s["confirmed_with_prices"] == 1 and s["decision"] == "sustoti"


def test_full_download_requires_key_and_encrypts():
    """13. Pilnas atsisiuntimas be DATA_KEY neleidžiamas; su raktu – tik užšifruotos dalys."""
    class Fake:
        calls = 0

        def get(self, path, params=None, raw=False):
            self.calls += 1
            return b"Date,Close\n2015-01-02,1\n" if path.startswith("eod") else b"[]"
    with pytest.raises(RuntimeError):
        next(EO.full_download(Fake(), ["A"], None))
    parts = list(EO.full_download(Fake(), ["A", "B", "C"], "key", part_size=2))
    assert len(parts) == 2
    _, blob, inner = parts[0]
    assert b"Date,Close" not in blob and inner["files"] == 6
    import io
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(ST.decrypt_bytes(blob, "key"))) as t:
        assert sorted(t.getnames())[0] == "div/A.json"


def test_client_call_limit_and_no_token_in_errors():
    """14. Užklausų limitas sustabdo; klaidų įrašuose nėra rakto."""
    class S:
        def get(self, url, params=None, timeout=None):
            class R:
                status_code = 403
                content = b""
            return R()
    c = EO.Client("SECRETKEY", max_calls=2, pause=0, session=S())
    assert c.get("x") is None and c.get("y") is None
    with pytest.raises(RuntimeError):
        c.get("z")
    assert "SECRETKEY" not in json.dumps(c.errors)


def test_needed_table_uses_sec_exit():
    """15. Reikalingų įmonių lentelė ima išėjimo datą ir tipą iš SEC listingo intervalo."""
    uni = {1: {"name": "A", "tickers": [], "intervals": [{"start": "2010-01-01", "end": "2016-03-01", "exit": "acquired"}]},
           2: {"name": "B", "tickers": ["B"], "intervals": [{"start": "2010-01-01", "end": None, "exit": None}]}}

    def listing_at(info, d):
        iv = info["intervals"][0]
        return True, iv
    el = pd.DataFrame({"cik": [1, 1, 2], "year": [2014, 2015, 2015]})
    n = EO.needed_table(el, uni, listing_at).set_index("cik")
    assert n.loc[1, "exited"] and n.loc[1, "exit_type"] == "acquired" and n.loc[1, "years"] == [2014, 2015]
    assert not n.loc[2, "exited"]


def test_fsn_audit_reads_dimensions_from_dim_table(tmp_path):
    """16. FS&Notes: dimensijos imamos iš dim.tsv (dimh → segments); klientų koncentracija atskiriama nuo nedimensinės."""
    import zipfile
    p = tmp_path / "x_notes.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("sub.tsv", "adsh\tcik\tform\na1\t1\t10-K\na2\t2\t10-K\na3\t3\t10-Q\n")
        z.writestr("num.tsv", "adsh\ttag\tdimh\tdimn\tvalue\n"
                              "a1\tConcentrationRiskPercentage1\th1\t2\t0.4\n"
                              "a2\tConcentrationRiskPercentage1\th0\t0\t0.2\n"
                              "a3\tLongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo\th0\t0\t5\n"
                              "a3\tRevenues\th0\t0\t9\n")
        z.writestr("dim.tsv", "dimhash\tsegments\tsegt\nh1\tConcentrationRiskByBenchmark=Revenue;MajorCustomers=CustomerA;\t\nh0\t\t\n")
    r = XC.fsn_audit(lambda url: str(p), dt.date(2026, 12, 4), {1, 2, 3})
    assert r["status"] == "ok" and r["universe_filers"] == 3
    assert r["concentration_customer_dim_share"] == round(1 / 3, 4)
    assert r["concentration_nondim_share"] == round(1 / 3, 4)
    assert r["debt_maturity_share"] == round(1 / 3, 4)


def test_processed_output_is_deterministic(tmp_path):
    """17. Tie patys duomenys bet kokia eilučių tvarka → tas pats processed failas (SHA-256)."""
    df = pd.DataFrame({"cik": [2, 1, 1], "year": [2015, 2016, 2015], "v": [3, 2, 1]})
    a = tmp_path / "a.csv.gz"
    b = tmp_path / "b.csv.gz"
    ST.write_csv_gz(df, str(a), ("cik", "year"))
    import time
    time.sleep(1.1)
    ST.write_csv_gz(df.sample(frac=1, random_state=3), str(b), ("cik", "year"))
    assert ST.sha256_file(str(a)) == ST.sha256_file(str(b))


def test_summary_with_real_price_coverage_output():
    """18. summarize veikia su tikru price_coverage rezultatu (stulpelių pavadinimai nesikerta)."""
    m = _need().iloc[:1].assign(status=["confirmed_cik"], symbol=["A"], candidates=[["A"]])
    pc = pd.DataFrame([{"cik": 10, **EO.price_coverage([{"date": "2014-12-31"}, {"date": "2015-12-31"}, {"date": "2016-04-29"}], [2014, 2015], "2016-05-01")}])
    s = EO.summarize(m, pc, "t")
    assert s["coverage"] == 1.0 and s["company_year_coverage"] == 1.0 and s["decision"] == "tęsti"


def _mb(sym_dates, start_price=10.0):
    return [{"date": d, "close": start_price, "adjusted_close": start_price} for d in sym_dates]


def test_stitch_sequential_tickers_and_rejections():
    """19. Tickerio pakeitimas (nepersidengia, tęsiasi, kaina tolygi) sujungiamas; persidengimas, tarpas ar šuolis – ne."""
    old = _mb(["2013-12-31", "2014-12-31", "2015-06-30"])
    new = _mb(["2015-07-31", "2015-12-31", "2016-04-29"])
    r = EO.stitch({"OLD": old, "NEW": new}, [2014, 2015], "2016-05-01")
    assert r["ok"] and [c[0] for c in r["chain"]] == ["OLD", "NEW"]
    over = _mb(["2014-12-31", "2015-12-31", "2016-04-29"])
    assert not EO.stitch({"A": old, "B": over}, [2014, 2015], "2016-05-01")["ok"]
    late = _mb(["2015-12-31", "2016-04-29"])
    assert "tarpas" in EO.stitch({"A": old, "B": late}, [2014, 2015], "2016-05-01")["reason"]
    jump = _mb(["2015-07-31", "2015-12-31", "2016-04-29"], start_price=50.0)
    assert "šuolis" in EO.stitch({"A": old, "B": jump}, [2014, 2015], "2016-05-01")["reason"]
    unrelated = _mb(["2021-01-29", "2022-12-30"])
    assert EO.stitch({"OLD": old, "NEW": new, "X": unrelated}, [2014, 2015], "2016-05-01")["ok"]   # už lango – ignoruojama


def test_apply_stitch_counts_in_coverage():
    """20. Sujungti CIK skaičiuojami į aprėptį; nesujungti lieka dviprasmiški."""
    m = _need().iloc[:2].assign(status=["confirmed_cik", "ambiguous_cik"], symbol=["A", None], candidates=[["A"], ["B", "C"]])
    pc = pd.DataFrame({"cik": [10], "ok": [True], "reason": [None]})
    st = pd.DataFrame({"cik": [20], "stitch_ok": [True], "stitch_reason": [None], "chain": ["B:2013..2014;C:2014..2015"]})
    m2, pc2 = EO.apply_stitch(m, pc, st)
    s = EO.summarize(m2, pc2, "t")
    assert s["coverage"] == 1.0 and m2.set_index("cik").loc[20, "status"] == "confirmed_cik_stitched"
    st_bad = st.assign(stitch_ok=[False])
    m3, pc3 = EO.apply_stitch(m, pc, st_bad)
    assert EO.summarize(m3, pc3, "t")["coverage"] == 0.5
