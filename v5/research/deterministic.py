"""Deterministiniai teiginiai iš SEC duomenų (be AI): finansai, kapitalo paskirstymas, rizikos taisyklės, vertinimas,
8-K įvykiai, bendrovės pačios aprašymai (MANAGEMENT_CLAIM) ir išmatuojamos tezės paneigimo sąlygos.

Trūkstami duomenys niekada nėra 0: jei XBRL žymos nėra – teiginys nekuriamas, rodiklis įrašomas į „missing_data“.
"""
import datetime as dt
import re

from . import evidence as EV

TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "gross_profit": ["GrossProfit"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "sbc": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "dividends": ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"],
    "acquisitions": ["PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesGross"],
}
INST = {
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "lt_debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "cur_debt": ["LongTermDebtCurrent", "DebtCurrent"],
    "assets_cur": ["AssetsCurrent"],
    "liab_cur": ["LiabilitiesCurrent"],
    "equity": ["StockholdersEquity"],
}
NAMES = {"revenue": "pajamos", "gross_profit": "bendrasis pelnas", "cogs": "pardavimų savikaina", "operating_income": "veiklos pelnas",
         "net_income": "grynasis pelnas", "cfo": "pinigų srautai iš veiklos", "capex": "kapitalo investicijos", "sbc": "akcijomis atlyginta",
         "da": "nusidėvėjimas ir amortizacija", "buybacks": "akcijų supirkimas", "dividends": "išmokėti dividendai",
         "acquisitions": "įsigijimai", "cash": "pinigai", "lt_debt": "ilgalaikė skola", "cur_debt": "trumpalaikė skola",
         "assets_cur": "trumpalaikis turtas", "liab_cur": "trumpalaikiai įsipareigojimai", "equity": "nuosavas kapitalas"}
SEVERE_8K = {"1.03": "bankrotas / restruktūrizavimas", "2.04": "įsipareigojimų pagreitinimas", "3.01": "biržos reikalavimų neatitikimas",
             "4.01": "auditoriaus pakeitimas", "4.02": "ankstesnių ataskaitų nepatikimumas"}
EVENT_8K = {"1.01": "reikšminga sutartis", "2.01": "įsigijimo / pardavimo užbaigimas", "2.02": "rezultatų paskelbimas",
            "5.02": "vadovų / direktorių pokyčiai", "7.01": "FD informacija", "8.01": "kiti įvykiai", "2.05": "restruktūrizavimo kaštai",
            "2.06": "turto nuvertėjimas", "3.02": "neregistruotas akcijų išleidimas"}
MAX_FACT_AGE_DAYS = 550          # metinis faktas senesnis – laikomas nežinomu (ne 0 ir ne „dabartiniu“)
RULES = {  # raudonų vėliavų taisyklės (ANALYST_INTERPRETATION) – slenksčiai užfiksuoti iš anksto
    "fcf_negative": "Laisvasis pinigų srautas (CFO − capex) < 0 paskutiniais finansiniais metais",
    "runway_short": "Esant neigiamam FCF, pinigų užtektų < 2 metams (pinigai / |FCF|)",
    "leverage_high": "Grynoji skola / EBITDA > 3",
    "dilution_high": "Apyvartinių akcijų skaičius per ~1 m. išaugo > 5 %",
    "sbc_high": "Akcijomis atlyginta > 15 % pajamų",
    "revenue_decline": "Pajamos sumažėjo, palyginti su ankstesniais metais",
    "operating_loss": "Veiklos nuostolis paskutiniais metais",
    "customer_concentration": "10-K mini klientą (-us), sudarantį ≥ 10 % pajamų ar gautinų sumų",
    "going_concern": "10-K tekste minima abejonė dėl veiklos tęstinumo (going concern)",
    "current_ratio_low": "Trumpalaikis turtas / trumpalaikiai įsipareigojimai < 1",
}


def num(x, d=1):
    """Skaičius lietuvišku formatu: tarpas tūkstančiams, kablelis dešimtainėms."""
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def fmt_usd(v):
    a = abs(v)
    return f"{num(v / 1e9, 2)} mlrd. $" if a >= 1e9 else f"{num(v / 1e6, 1)} mln. $" if a >= 1e6 else f"{num(v, 0)} $"


def pct(x, d=1):
    return f"{x * 100:.{d}f} %".replace(".", ",")


class Builder:
    def __init__(self, reg, research_date):
        self.reg, self.rd = reg, research_date
        self.claims, self.conflicts, self.missing, self.unresolved = [], [], [], []
        self.values = {}                  # metrika → (reikšmė, claim_id, evidence_id, faktas)
        self.ev_of = {}                   # claim_id → visi jo įrodymai (išvestiniams rodikliams perduodami toliau)
        self.n = 0

    def claim(self, section, text, category, evidence_ids, origin="deterministic", **kw):
        self.n += 1
        cid = f"C{self.n:04d}"
        eids = list(dict.fromkeys(e for e in evidence_ids if e))
        self.claims.append({"claim_id": cid, "section": section, "text": text, "category": category,
                            "evidence_ids": eids, "origin": origin, **{k: v for k, v in kw.items() if v is not None}})
        self.ev_of[cid] = eids
        return cid

    def _eids(self, inputs):
        out = []
        for x in inputs:
            if not x:
                continue
            out += self.ev_of.get(x[1], []) if x[1] else ([x[2]] if isinstance(x[2], str) else list(x[2] or []))
        return sorted(set(out))

    # ---------------- XBRL
    def xbrl(self, cf, key, tags, duration=True, section="E"):
        cur, prev = EV.xbrl_facts(cf, tags, self.rd, duration=duration)
        if cur is None:
            self.missing.append({"metric": key, "section": section, "note": "XBRL žymos nėra iki tyrimo datos – reikšmė nežinoma (≠ 0)"})
            return None, None
        if (dt.date.fromisoformat(self.rd) - dt.date.fromisoformat(cur["end"])).days > MAX_FACT_AGE_DAYS:
            self.missing.append({"metric": key, "section": section,
                                 "note": f"naujausias XBRL faktas – už laikotarpį iki {cur['end']} (per senas, > {MAX_FACT_AGE_DAYS} d.); dabartinė reikšmė nežinoma (≠ 0)"})
            return None, None
        out = []
        for f in (cur, prev):
            if f is None:
                out.append(None)
                continue
            sid = self.reg.add_source("sec_structured_data", f"SEC XBRL ({f.get('form')} {f.get('accn')})", f"sec:accession:{f.get('accn')}",
                                      f.get("filed"), period=f"{f.get('start', '')}–{f['end']}".lstrip("–"))
            data = {"tag": f["tag"], "value": f["val"], "unit": "USD", "start": f.get("start"), "end": f["end"], "accn": f.get("accn"),
                    "form": f.get("form"), "filed": f.get("filed"), "fy": f.get("fy"), "fp": f.get("fp")}
            eid = self.reg.add_evidence(sid, "xbrl_fact", data, locator=f"companyfacts/us-gaap/{f['tag']}")
            per = f"FY iki {f['end']}" if duration else f"{f['end']}"
            cid = self.claim(section, f"{NAMES.get(key, key).capitalize()} ({per}): {fmt_usd(f['val'])} (XBRL `{f['tag']}`).", "VERIFIED_FACT", [eid],
                             metric=key if f is cur else key + "_prev", period=f["end"], value=f["val"])
            out.append((f["val"], cid, eid, f))
        self.values[key] = out[0]
        if out[1]:
            self.values[key + "_prev"] = out[1]
        return out[0], out[1]

    def derived(self, section, key, text, value, inputs):
        """Aritmetinis rodiklis iš patikrintų faktų – VERIFIED_FACT su formule ir įvesčių teiginiais."""
        eids = self._eids(inputs)
        cid = self.claim(section, text, "VERIFIED_FACT", eids, metric=key, value=value, derivation={"inputs": [x[1] for x in inputs if x and x[1]]})
        self.values[key] = (value, cid, eids[0] if eids else None, None)
        return cid

    def rule(self, section, rule_id, text, inputs):
        return self.claim(section, text, "ANALYST_INTERPRETATION", self._eids(inputs), rule=rule_id, rule_text=RULES.get(rule_id))

    def revenue_conflicts(self, cf):
        """Skirtingos pajamų žymos tam pačiam laikotarpiui su skirtingomis reikšmėmis – abu teiginiai išsaugomi."""
        base = self.values.get("revenue")
        if not base:
            return
        end = base[3]["end"]
        for tag in TAGS["revenue"]:
            if tag == base[3]["tag"]:
                continue
            cur, _ = EV.xbrl_facts(cf, [tag], self.rd)
            if cur and cur["end"] == end and abs(cur["val"] - base[0]) > 0.01 * abs(base[0]):
                sid = self.reg.add_source("sec_structured_data", f"SEC XBRL ({cur.get('form')} {cur.get('accn')})", f"sec:accession:{cur.get('accn')}",
                                          cur.get("filed"), period=f"{cur.get('start')}–{cur['end']}")
                eid = self.reg.add_evidence(sid, "xbrl_fact", {"tag": tag, "value": cur["val"], "end": end, "accn": cur.get("accn"), "filed": cur.get("filed")})
                cid = self.claim("E", f"Pajamos pagal kitą XBRL žymą `{tag}` (FY iki {end}): {fmt_usd(cur['val'])}.", "VERIFIED_FACT", [eid],
                                 metric="revenue_alt", period=end, value=cur["val"])
                self.conflicts.append({"conflict_id": f"K{len(self.conflicts) + 1:03d}", "claim_ids": [base[1], cid],
                                       "description": f"Tam pačiam laikotarpiui dvi pajamų žymos rodo skirtingas sumas ({fmt_usd(base[0])} ir {fmt_usd(cur['val'])}). "
                                                      "Galimos priežastys: skirtinga apimtis (pvz., su / be akcizų ar kitų pajamų). Pagrindine laikoma "
                                                      f"`{base[3]['tag']}` pagal iš anksto nustatytą žymų prioritetą; abu teiginiai išsaugoti.",
                                       "resolution": "neišspręsta – reikia peržiūrėti ataskaitos pastabas"})


def build(reg, research_date, company, sub, cf, tenk=None, price=None):
    """company: {ticker, cik, name}; sub – submissions JSON; cf – companyfacts JSON;
    tenk: {row, paragraphs, items, sha256, retrieved_at, url} arba None; price: {month, close, source, retrieved_at} arba None."""
    B = Builder(reg, research_date)
    rows = EV.filings_table(sub, research_date)
    # ---------------- E: finansai
    for k in ("revenue", "gross_profit", "cogs", "operating_income", "net_income", "cfo", "capex", "sbc", "da"):
        B.xbrl(cf, k, TAGS[k])
    for k in ("cash", "lt_debt", "cur_debt", "assets_cur", "liab_cur", "equity"):
        B.xbrl(cf, k, INST[k], duration=False)
    for k in ("buybacks", "dividends", "acquisitions"):
        B.xbrl(cf, k, TAGS[k], section="D")
    B.revenue_conflicts(cf)
    V = B.values
    rev, revp = V.get("revenue"), V.get("revenue_prev")
    if rev and revp and revp[0] > 0:
        g = rev[0] / revp[0] - 1
        B.derived("E", "revenue_growth", f"Pajamų pokytis per metus: {pct(g)} ({fmt_usd(revp[0])} → {fmt_usd(rev[0])}).", g, [rev, revp])
        if g < 0:
            B.rule("F", "revenue_decline", f"Raudona vėliava: pajamos sumažėjo {pct(-g)}.", [rev, revp])
    gp = V.get("gross_profit")
    if not gp and rev and V.get("cogs"):
        val = rev[0] - V["cogs"][0]
        B.derived("E", "gross_profit_calc", f"Bendrasis pelnas (pajamos − savikaina): {fmt_usd(val)}.", val, [rev, V["cogs"]])
        gp = V["gross_profit_calc"]
    if rev and rev[0] > 0:
        if gp:
            B.derived("E", "gross_margin", f"Bendroji marža: {pct(gp[0] / rev[0])}.", gp[0] / rev[0], [gp, rev])
        if V.get("operating_income"):
            om = V["operating_income"][0] / rev[0]
            B.derived("E", "operating_margin", f"Veiklos marža: {pct(om)}.", om, [V["operating_income"], rev])
            if om < 0:
                B.rule("F", "operating_loss", f"Raudona vėliava: veiklos nuostolis ({pct(om)} pajamų).", [V["operating_income"]])
        if V.get("sbc"):
            s = V["sbc"][0] / rev[0]
            B.derived("E", "sbc_to_revenue", f"Akcijomis atlyginta sudaro {pct(s)} pajamų.", s, [V["sbc"], rev])
            if s > 0.15:
                B.rule("F", "sbc_high", f"Raudona vėliava: akcijomis atlyginta {pct(s)} pajamų (> 15 %).", [V["sbc"], rev])
    cfo, capex = V.get("cfo"), V.get("capex")
    if cfo and capex:
        fcf = cfo[0] - capex[0]
        B.derived("E", "fcf", f"Laisvasis pinigų srautas (CFO − capex): {fmt_usd(fcf)}.", fcf, [cfo, capex])
        if rev and rev[0] > 0:
            B.derived("E", "fcf_margin", f"FCF marža: {pct(fcf / rev[0])}.", fcf / rev[0], [cfo, capex, rev])
        if fcf < 0:
            B.rule("F", "fcf_negative", f"Raudona vėliava: neigiamas laisvasis pinigų srautas ({fmt_usd(fcf)}).", [cfo, capex])
            if V.get("cash"):
                yrs = V["cash"][0] / -fcf
                B.derived("E", "runway_years", f"Pinigų užtektų maždaug {num(yrs, 1)} m. esant dabartiniam FCF (pinigai / |FCF|).", yrs,
                          [V["cash"], cfo, capex])
                if yrs < 2:
                    B.rule("F", "runway_short", f"Raudona vėliava: finansinis rezervas ~{num(yrs, 1)} m. (< 2 m.).", [V["cash"], cfo, capex])
    elif cfo or capex:
        B.missing.append({"metric": "fcf", "section": "E", "note": "trūksta CFO arba capex – FCF neskaičiuojamas (≠ 0)"})
    cfop, capexp = V.get("cfo_prev"), V.get("capex_prev")
    if cfop and capexp:                         # praėjusių metų FCF – kad būtų galima palyginti (ne vien dabartinis)
        B.derived("E", "fcf_prev", f"Laisvasis pinigų srautas, ankstesni metai (CFO − capex): {fmt_usd(cfop[0] - capexp[0])}.",
                  cfop[0] - capexp[0], [cfop, capexp])
    ni = V.get("net_income")
    if cfo and ni and ni[0] > 0:
        B.derived("E", "cash_conversion", f"Pinigų konversija (CFO / grynasis pelnas): {num(cfo[0] / ni[0], 2)}.", cfo[0] / ni[0], [cfo, ni])
    debt_parts = [V.get("lt_debt"), V.get("cur_debt")]
    if any(debt_parts):
        debt = sum(x[0] for x in debt_parts if x)
        B.derived("E", "total_debt", f"Finansinė skola (ilgalaikė + trumpalaikė, kiek pateikta XBRL): {fmt_usd(debt)}.", debt, [x for x in debt_parts if x])
        if V.get("cash"):
            nd = debt - V["cash"][0]
            B.derived("E", "net_debt", f"Grynoji skola (skola − pinigai): {fmt_usd(nd)}.", nd, [x for x in debt_parts if x] + [V["cash"]])
            oi, da = V.get("operating_income"), V.get("da")
            if oi and da and oi[0] + da[0] > 0:
                lev = nd / (oi[0] + da[0])
                B.derived("E", "net_debt_to_ebitda", f"Grynoji skola / EBITDA (veiklos pelnas + D&A): {num(lev, 2)}.", lev,
                          [x for x in debt_parts if x] + [V["cash"], oi, da])
                if (oi[0] + da[0]) < 0.05 * (rev[0] if rev else float("inf")):
                    B.claim("E", "Pastaba: EBITDA sudaro < 5 % pajamų, todėl skolos / EBITDA ir EV / EBITDA santykiai labai jautrūs ir menkai informatyvūs.",
                            "ANALYST_INTERPRETATION", B._eids([oi, da, rev]), rule="ebitda_small")
                if lev > 3:
                    B.rule("F", "leverage_high", f"Raudona vėliava: grynoji skola / EBITDA = {num(lev, 1)} (> 3).", [x for x in debt_parts if x] + [oi, da])
    else:
        B.missing.append({"metric": "total_debt", "section": "E", "note": "skolos žymų nėra – skola nežinoma (≠ 0); gali būti, kad skolos nėra, bet tai nepatvirtinta"})
    if V.get("assets_cur") and V.get("liab_cur") and V["liab_cur"][0] > 0:
        cr = V["assets_cur"][0] / V["liab_cur"][0]
        B.derived("E", "current_ratio", f"Einamojo likvidumo koeficientas: {num(cr, 2)}.", cr, [V["assets_cur"], V["liab_cur"]])
        if cr < 1:
            B.rule("F", "current_ratio_low", f"Raudona vėliava: einamojo likvidumo koeficientas {num(cr, 2)} (< 1).", [V["assets_cur"], V["liab_cur"]])
    # akcijų skaičius (dei) – praskiedimas
    sh = EV.dei_fact(cf, "EntityCommonStockSharesOutstanding", research_date)
    if sh:
        sid = reg.add_source("sec_structured_data", f"SEC XBRL dei ({sh.get('form')} {sh.get('accn')})", f"sec:accession:{sh.get('accn')}", sh.get("filed"),
                             period=sh["end"])
        eid = reg.add_evidence(sid, "xbrl_fact", {"tag": "dei:EntityCommonStockSharesOutstanding", "value": sh["val"], "end": sh["end"], "accn": sh.get("accn")})
        cid = B.claim("E", f"Apyvartinių akcijų: {num(sh['val'], 0)} (būklė {sh['end']}).", "VERIFIED_FACT", [eid], metric="shares", value=sh["val"], period=sh["end"])
        V["shares"] = (sh["val"], cid, eid, sh)
        d = ((cf.get("facts") or {}).get("dei") or {}).get("EntityCommonStockSharesOutstanding") or {}
        old = [f for f in (d.get("units") or {}).get("shares") or [] if f.get("filed", "9999") <= research_date and
               300 <= (dt.date.fromisoformat(sh["end"]) - dt.date.fromisoformat(f["end"])).days <= 430]
        if old:
            o = max(old, key=lambda f: f["end"])
            sid2 = reg.add_source("sec_structured_data", f"SEC XBRL dei ({o.get('form')} {o.get('accn')})", f"sec:accession:{o.get('accn')}", o.get("filed"), period=o["end"])
            eid2 = reg.add_evidence(sid2, "xbrl_fact", {"tag": "dei:EntityCommonStockSharesOutstanding", "value": o["val"], "end": o["end"], "accn": o.get("accn")})
            if o["val"] > 0:
                dil = sh["val"] / o["val"] - 1
                B.derived("E", "dilution_1y", f"Akcijų skaičiaus pokytis per ~1 m.: {pct(dil)} ({o['end']} → {sh['end']}).", dil,
                          [V["shares"], (o["val"], None, eid2, o)])
                if dil > 0.05:
                    B.rule("F", "dilution_high", f"Raudona vėliava: akcijų skaičius per ~1 m. išaugo {pct(dil)}.", [V["shares"], (o["val"], None, eid2, o)])
    else:
        B.missing.append({"metric": "shares", "section": "E", "note": "dei akcijų skaičiaus nėra"})
    # ---------------- 10-K tekstas
    if tenk:
        text_claims(B, reg, research_date, tenk)
    else:
        B.unresolved.append({"question": "Nėra 10-K (ar 20-F) iki tyrimo datos – verslo aprašymas, rizikos ir konkurencija nepatikrinti.", "section": "A"})
    # ---------------- 8-K įvykiai (365 d.)
    lo = (dt.date.fromisoformat(research_date) - dt.timedelta(days=365)).isoformat()
    if rows:
        last = max(r["filing_date"] for r in rows)
        sid = reg.add_source("sec_filing", "SEC EDGAR pateikimų sąrašas (submissions), atfiltruotas iki tyrimo datos",
                             EV.SEC_SUBMISSIONS.format(cik=int(company["cik"])) + f"#iki={research_date}", last, period=f"{lo}–{research_date}")
        sev_n = sum(1 for r in rows if (r["form"] or "").startswith("8-K") and r["filing_date"] >= lo
                    and any(i.strip() in SEVERE_8K for i in r["items"].split(",")))
        eid = reg.add_evidence(sid, "filing_index", {"window": [lo, research_date], "filings": sum(1 for r in rows if r["filing_date"] >= lo),
                                                     "severe_8k": sev_n, "latest_filing": last})
        B.values["filings_index"] = (sev_n, None, eid, None)
    for r in rows:
        if not (r["form"] or "").startswith("8-K") or r["filing_date"] < lo:
            continue
        items = [i.strip() for i in r["items"].split(",") if i.strip()]
        sev = [i for i in items if i in SEVERE_8K]
        ev_ = [i for i in items if i in EVENT_8K and i != "2.02"]
        if not sev and not ev_:
            continue
        url = EV.SEC_ARCHIVE.format(cik=int(company["cik"]), acc=r["accession"].replace("-", ""), doc=r["primary_doc"] or "")
        sid = reg.add_source("sec_filing", f"SEC {r['form']} ({r['accession']})", url, r["filing_date"], period=r.get("report_date"))
        eid = reg.add_evidence(sid, "filing_index", {"form": r["form"], "accession": r["accession"], "filing_date": r["filing_date"], "items": items})
        desc = ", ".join(f"{i} – {SEVERE_8K.get(i) or EVENT_8K.get(i)}" for i in sev + ev_)
        sec = "F" if sev or "3.02" in ev_ or "2.06" in ev_ else ("D" if set(ev_) <= {"5.02"} else "I")
        note = " Tai praeities įvykis (galimo katalizatoriaus kontekstas), ne būsimas katalizatorius." if sec == "I" else ""
        B.claim(sec, f"{r['filing_date']} pateiktas {r['form']} su punktais: {desc}. (Punktas rodo tik įvykio tipą, ne turinį.){note}", "VERIFIED_FACT", [eid],
                metric="8k_event", period=r["filing_date"])
    # ---------------- H: vertinimas
    valuation(B, reg, research_date, price)
    # ---------------- K: paneigimo sąlygos ir L: neatsakyti klausimai
    invalidation(B)
    unresolved(B, tenk, price)
    return B


def _pick(paras, pred, k, min_len=180, max_len=700):
    out = []
    for i, p in enumerate(paras):
        if min_len <= len(p) and pred(p):
            out.append((i, p[:max_len]))
            if len(out) >= k:
                break
    return out


def text_claims(B, reg, rd, tenk):
    row, items = tenk["row"], tenk["items"]
    sid = reg.add_source("sec_filing", f"SEC {row['form']} ({row['accession']}), periodas {row.get('report_date')}", tenk["url"], row["filing_date"],
                         period=row.get("report_date"), retrieved_at=tenk.get("retrieved_at"), content_sha=tenk.get("sha256"))
    if sid is None:
        return
    it1, it1a, it7, it8 = items.get("1", []), items.get("1a", []), items.get("7", []), items.get("8", [])
    am = tenk.get("later_amendment")
    if am:
        B.unresolved.append({"question": f"Po šio {row['form']} pateiktas pakeitimas {am['form']} ({am['accession']}, {am['filing_date']}); "
                                         "tekstas imtas iš originalo, pakeitimo turinys nepatikrintas.", "section": "L"})
    if not it1:
        B.unresolved.append({"question": "Nepavyko automatiškai atskirti 10-K 1 punkto (Business) – verslo aprašymas nepatikrintas.", "section": "A"})
    for i, p in _pick(it1, lambda p: True, 3, 200):
        eid = reg.add_evidence(sid, "text_excerpt", p, locator=f"Item 1, pastraipa {i + 1}")
        B.claim("A", f"Bendrovė (10-K) savo veiklą apibūdina taip: „{p[:420]}{'…' if len(p) > 420 else ''}“", "MANAGEMENT_CLAIM", [eid])
    for i, p in _pick(it1, lambda p: re.search(r"\b(competition|compete|highly competitive|competitive (landscape|position|environment|market))\b", p[:200], re.I), 2):
        eid = reg.add_evidence(sid, "text_excerpt", p, locator=f"Item 1, pastraipa {i + 1}")
        B.claim("C", f"Bendrovė (10-K) apie konkurenciją: „{p[:420]}{'…' if len(p) > 420 else ''}“", "MANAGEMENT_CLAIM", [eid])
    for i, p in _pick(it1, lambda p: re.search(r"\bregulat", p[:200], re.I) or len(re.findall(r"\bregulat", p, re.I)) >= 2, 1):
        eid = reg.add_evidence(sid, "text_excerpt", p, locator=f"Item 1, pastraipa {i + 1}")
        B.claim("B", f"Bendrovė (10-K) apie reguliavimą: „{p[:420]}{'…' if len(p) > 420 else ''}“", "MANAGEMENT_CLAIM", [eid])
    MKT = r"(addressable market|market opportunit|market size|size of the market|industry growth|market growth|growing market|markets? (is|are) (growing|expected)|total addressable)"
    for i, p in _pick(it1 + it7, lambda p: re.search(MKT, p, re.I) and not re.search(r"at[- ]the[- ]market|\bATM\b", p), 2):
        eid = reg.add_evidence(sid, "text_excerpt", p, locator="Item 1 / Item 7")
        B.claim("B", f"Bendrovės teiginys apie rinką (nepatikrintas nepriklausomai; TAM nėra skaičiuojamas): „{p[:420]}{'…' if len(p) > 420 else ''}“",
                "MANAGEMENT_CLAIM", [eid])
    FWD = r"\bwe (expect|plan|intend|anticipate|aim|will continue to|are investing|continue to invest)\b"
    GROW = r"(new (product|market|customer|offering)s?|launch|international|expan|growth|adoption|roadmap)"
    ACCT = r"non-GAAP|forward-looking statements|debt securities|\bATM\b|ASC \d|performance obligation|recogni[sz]e revenue|fair value|tax"
    for i, p in _pick(it1 + it7, lambda p: re.search(FWD, p, re.I) and re.search(GROW, p, re.I) and not re.search(ACCT, p, re.I), 2):
        eid = reg.add_evidence(sid, "text_excerpt", p, locator=f"Item 7, pastraipa {i + 1}")
        B.claim("G", f"Vadovybės ateities planai (prognozinis teiginys, nepatvirtintas): „{p[:420]}{'…' if len(p) > 420 else ''}“", "MANAGEMENT_CLAIM", [eid])
    heads = [(i, p) for i, p in enumerate(it1a) if 40 <= len(p) <= 300 and p[0].isupper() and p.rstrip().endswith(".")
             and re.search(r"\b(could|may|might|adversely|risk|fail|depend)", p, re.I)]
    for i, p in heads[:10]:
        eid = reg.add_evidence(sid, "text_excerpt", p, locator=f"Item 1A, pastraipa {i + 1}")
        B.claim("F", f"Bendrovės nurodyta rizika (10-K 1A): „{p}“", "MANAGEMENT_CLAIM", [eid])
    if not it1a:
        B.unresolved.append({"question": "Nepavyko automatiškai atskirti 10-K 1A punkto (Risk Factors).", "section": "F"})
    allp = [("8", p) for p in it8] + [("other", p) for k, v in items.items() if k != "8" for p in v]
    seen, found, groups = set(), 0, 0
    for where, p in allp:
        for sent in EV.SENT_RE.split(p):
            kind, pct_ = EV.classify_concentration(sent)
            if kind is None or kind == "not_customer":         # pvz., „debesijos infrastruktūros sąnaudos sudarė 71 %“ – ne klientai
                continue
            key = re.sub(r"\W+", " ", sent.lower()).strip()
            if key in seen or found + groups >= 4:
                continue
            seen.add(key)
            s_ = sent.strip()[:600]
            eid = reg.add_evidence(sid, "text_excerpt", s_, locator=f"Item {where}")
            cat = "VERIFIED_FACT" if where == "8" else "MANAGEMENT_CLAIM"
            src_ = "finansinių ataskaitų pastabos" if where == "8" else "tekstas"
            if kind == "group":                                # klientų grupė – ne vieno kliento dalis, raudonos vėliavos nėra
                groups += 1
                B.claim("E", f"Klientų grupės dalis (10-K {src_}; tai NE vieno kliento dalis): „{s_}“", cat, [eid], metric="customer_group_share")
                continue
            found += 1
            neg = kind == "negated"
            c = B.claim("E", f"Klientų koncentracija (10-K {src_}{'; atskleidžiama, kad koncentracijos virš ribos NĖRA' if neg else ''}): „{s_}“",
                        cat, [eid], metric="customer_concentration", negated=neg or None)
            if not neg and pct_ is not None and pct_ >= 10:
                B.rule("F", "customer_concentration", f"Raudona vėliava: vienas klientas sudaro {num(pct_, 0)} % pajamų ar gautinų sumų (pagal 10-K).",
                       [(None, c, eid)])
    if not found:
        B.missing.append({"metric": "customer_concentration", "section": "E",
                          "note": ("10-K rasta tik klientų grupės dalis – vieno kliento koncentracija nežinoma (≠ 0), raudona vėliava negeneruojama"
                                   if groups else
                                   "10-K tekste automatiškai nerasta klientų koncentracijos sakinio – tai NEreiškia, kad koncentracijos nėra")})
    for where, p in allp:
        if re.search(r"substantial doubt", p, re.I) and re.search(r"going concern", p, re.I):
            eid = reg.add_evidence(sid, "text_excerpt", p[:700], locator=f"Item {where}")
            c = B.claim("F", f"10-K minima abejonė dėl veiklos tęstinumo: „{p[:400]}“", "VERIFIED_FACT" if where == "8" else "MANAGEMENT_CLAIM", [eid])
            B.rule("F", "going_concern", "Raudona vėliava: ataskaitoje minima reikšminga abejonė dėl veiklos tęstinumo (gali būti ir pranešimas, kad abejonė pašalinta – reikia peržiūrėti).",
                   [(None, c, eid)])
            break


def valuation(B, reg, rd, price):
    V = B.values
    if not price or not V.get("shares"):
        B.missing.append({"metric": "valuation", "section": "H", "note": "nėra kainos arba akcijų skaičiaus iki tyrimo datos – vertinimo rodikliai neskaičiuojami"})
        return
    sid = reg.add_source("market_data", f"{price['source']} mėnesio uždarymo kaina", f"{price['source']}:{price['ticker']}:{price['month']}",
                         price["month_end"], period=price["month"], retrieved_at=price.get("retrieved_at"))
    eid = reg.add_evidence(sid, "market_price", {"ticker": price["ticker"], "month": price["month"], "close": price["close"]})
    pc = B.claim("H", f"Akcijos kaina ({price['month']} mėn. uždarymas, {price['source']}): {num(price['close'], 2)} $.", "VERIFIED_FACT", [eid],
                 metric="price", value=price["close"], period=price["month"])
    px = (price["close"], pc, eid, None)
    mcap = price["close"] * V["shares"][0]
    mc = B.derived("H", "market_cap", f"Rinkos kapitalizacija (kaina × akcijos): {fmt_usd(mcap)}.", mcap, [px, V["shares"]])
    M = (mcap, mc, eid, None)
    rev, ni = V.get("revenue"), V.get("net_income")
    if rev and rev[0] > 0:
        B.derived("H", "ps", f"P/S: {num(mcap / rev[0], 1)}.", mcap / rev[0], [M, rev, V["shares"]])
    if ni:
        if ni[0] > 0:
            B.derived("H", "pe", f"P/E: {num(mcap / ni[0], 1)}.", mcap / ni[0], [M, ni])
        else:
            B.claim("H", "P/E neprasmingas: paskutinių metų grynasis rezultatas neigiamas.", "ANALYST_INTERPRETATION", [ni[2]])
    if V.get("net_debt"):
        ev_ = mcap + V["net_debt"][0]
        e = B.derived("H", "ev", f"Įmonės vertė (EV = kapitalizacija + grynoji skola): {fmt_usd(ev_)}.", ev_, [M, V["net_debt"]])
        EVv = (ev_, e, V["net_debt"][2], None)
        if rev and rev[0] > 0:
            B.derived("H", "ev_sales", f"EV/Sales: {num(ev_ / rev[0], 1)}.", ev_ / rev[0], [EVv, rev])
        oi, da = V.get("operating_income"), V.get("da")
        if oi and da and oi[0] + da[0] > 0:
            B.derived("H", "ev_ebitda", f"EV/EBITDA: {num(ev_ / (oi[0] + da[0]), 1)}.", ev_ / (oi[0] + da[0]), [EVv, oi, da])
    else:
        B.missing.append({"metric": "ev", "section": "H", "note": "grynoji skola nežinoma – EV nėra skaičiuojama"})
    if V.get("fcf"):
        B.derived("H", "fcf_yield", f"FCF pajamingumas (FCF / kapitalizacija): {pct(V['fcf'][0] / mcap)}.", V["fcf"][0] / mcap, [V["fcf"], M])
    if V.get("revenue_growth") and V.get("ev_sales") and V["revenue_growth"][0] > 0:
        r = V["ev_sales"][0] / (V["revenue_growth"][0] * 100)
        B.claim("H", f"EV/Sales, padalinta iš pajamų augimo procentais: {num(r, 2)}. Tai tik orientyras: mažesnis skaičius reiškia „pigiau už augimo vienetą“, "
                     "bet neatsižvelgia į maržas ir augimo tvarumą.", "ANALYST_INTERPRETATION",
                [V["ev_sales"][2], V["revenue_growth"][2]], metric="ev_sales_to_growth", value=r)
    B.claim("H", "Konkreti akcijos vertė (kaina) nesudaroma: nėra skaidrios metodikos ir palyginamų įmonių duomenų šiame etape. Puiki įmonė gali būti bloga investicija, "
                 "jei vertinimas per didelis.", "ANALYST_INTERPRETATION", [eid])


def invalidation(B):
    """Išmatuojamos sąlygos, kurios paneigtų dabartinį įrodymais pagrįstą vaizdą (ne prognozės)."""
    V = B.values
    conds = []
    if V.get("revenue_growth"):
        g = V["revenue_growth"][0]
        conds.append(("revenue_growth", f"Kitų finansinių metų pajamų pokytis < {pct(max(g - 0.10, -0.05) if g > 0 else g - 0.05)} "
                                         f"(dabar {pct(g)}) – augimo prielaida paneigta.", [V["revenue_growth"]]))
    if V.get("operating_margin"):
        om = V["operating_margin"][0]
        conds.append(("operating_margin", f"Veiklos marža sumažėja daugiau nei 5 p. p. nuo {pct(om)} – pelningumo prielaida paneigta.", [V["operating_margin"]]))
    if V.get("fcf"):
        f = V["fcf"][0]
        conds.append(("fcf", "FCF tampa neigiamas du metus iš eilės." if f >= 0 else "FCF lieka neigiamas, o pinigų rezervas krenta žemiau 1 metų.", [V["fcf"]]))
    if V.get("net_debt_to_ebitda"):
        lv = V["net_debt_to_ebitda"][0]
        conds.append(("leverage", f"Grynoji skola / EBITDA viršija 3 (dabar {num(lv, 1)})." if lv <= 3 else
                      f"Grynoji skola / EBITDA (dabar {num(lv, 1)}) per 2 finansinius metus nesumažėja žemiau 3.", [V["net_debt_to_ebitda"]]))
    if V.get("dilution_1y"):
        dl = V["dilution_1y"][0]
        conds.append(("dilution", f"Akcijų skaičius per metus išauga > 5 % (dabar {pct(dl)})." if dl <= 0.05 else
                      f"Akcijų skaičiaus augimas (dabar {pct(dl)}) per metus nesulėtėja žemiau 5 %.", [V["dilution_1y"]]))
    if B.values.get("filings_index"):
        conds.append(("severe_8k", "Pateikiamas 8-K su punktu 1.03, 2.04, 3.01 arba 4.02 (bankrotas, įsipareigojimų pagreitinimas, biržos reikalavimų "
                                   "neatitikimas, ankstesnių ataskaitų nepatikimumas).", [B.values["filings_index"]]))
    for key, text, inputs in conds:
        B.claim("K", text, "ANALYST_INTERPRETATION", B._eids(inputs), rule="invalidation:" + key, observable=True)


def unresolved(B, tenk, price):
    Q = [("A", "Pajamų segmentai, klientų tipai ir geografinis pasiskirstymas (reikia dimensinių XBRL duomenų arba AI ištraukos iš 10-K pastabų)."),
         ("A", "Kokia pajamų dalis pasikartojanti (prenumeratos, sutartys) ir kokia – vienkartinė?"),
         ("B", "Nepriklausomi rinkos dydžio (TAM / SAM) įverčiai – šiame etape nenaudojami jokie išoriniai šaltiniai."),
         ("C", "Pagrindiniai konkurentai ir jų rodikliai (palyginamų įmonių duomenys nesurinkti)."),
         ("C", "Ar konkurenciniai pranašumai (perjungimo kaštai, tinklo efektai, prekės ženklas) patvirtinti duomenimis?"),
         ("D", "Vadovų patirtis, atlygis ir vidinių asmenų nuosavybė (DEF 14A ir Form 4 duomenys nesurinkti)."),
         ("I", "Būsimų įvykių datos (rezultatų paskelbimas, produktų paleidimai, reguliavimo sprendimai) – patvirtintų datų nėra."),
         ("J", "Bear / base / bull scenarijai negeneruoti – reikia AI žingsnio su įrodymų nuorodomis.")]
    for s, q in Q:
        B.unresolved.append({"question": q, "section": s})
    for m in B.missing:
        B.unresolved.append({"question": f"Trūksta duomenų: {m['metric']} – {m['note']}", "section": m["section"]})
    if not price:
        B.unresolved.append({"question": "Nėra kainos iki tyrimo datos – vertinimas negalimas.", "section": "H"})
