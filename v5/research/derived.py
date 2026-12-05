"""Deterministiniai išvestiniai rodikliai (DERIVED_METRIC).

Baigtinis, iš anksto apibrėžtas sąrašas skaičiavimų iš ataskaitoje jau esančių XBRL faktų. AI gali naudoti TIK šiuos skaičius
(cituodamas jų ID), o validatorius kiekvieną kartą skaičiavimą pakartoja ir palygina. Išvestinis rodiklis NĖRA tiesioginis SEC faktas.

Rodiklių sąrašas (kiekvienam laikotarpiui, jei įvestys yra):
  fcf                      CFO − capex
  shareholder_returns      dividendai + akcijų supirkimai
  fcf_minus_sbc            FCF − akcijomis atlyginta (analitinis, ne ataskaitinis FCF)
  gross_margin             bendrasis pelnas / pajamos
  operating_margin         veiklos pelnas / pajamos
  net_margin               grynasis pelnas / pajamos
  fcf_margin               FCF / pajamos
  returns_to_net_income    (dividendai + supirkimai) / grynasis pelnas
  returns_to_fcf           (dividendai + supirkimai) / FCF
Tarp dviejų metinių laikotarpių:
  chg_abs_<m>              dabartinė − ankstesnė reikšmė
  chg_pct_<m>              (dabartinė − ankstesnė) / ankstesnė

Ribiniai atvejai (rodiklis pažymimas `unavailable` su priežastimi, pakaitalas nekuriamas):
  trūksta įvesties; vardiklis = 0; vardiklis < 0; ženklo pokytis (procentinis pokytis); neigiama bazė (procentinis pokytis);
  skirtingi laikotarpiai; ne metinis laikotarpis; valiutos / vieneto neatitikimas.
"""
import datetime as dt

TYPE = "DERIVED_METRIC"
CURRENCY = "USD"
DURATION = ("revenue", "gross_profit", "cogs", "operating_income", "net_income", "cfo", "capex", "sbc", "da", "buybacks", "dividends",
            "acquisitions")
INSTANT = ("cash", "lt_debt", "cur_debt", "assets_cur", "liab_cur", "equity")
NAMES = {"revenue": "pajamos", "gross_profit": "bendrasis pelnas", "cogs": "pardavimų savikaina", "operating_income": "veiklos pelnas",
         "net_income": "grynasis pelnas", "cfo": "pinigų srautai iš veiklos", "capex": "kapitalo investicijos", "sbc": "akcijomis atlyginta",
         "da": "nusidėvėjimas ir amortizacija", "buybacks": "akcijų supirkimai", "dividends": "dividendai", "acquisitions": "įsigijimai",
         "cash": "pinigai", "lt_debt": "ilgalaikė skola", "cur_debt": "trumpalaikė skola", "assets_cur": "trumpalaikis turtas",
         "liab_cur": "trumpalaikiai įsipareigojimai", "equity": "nuosavas kapitalas", "fcf": "laisvasis pinigų srautas (CFO − capex)",
         "shareholder_returns": "akcininkams grąžinta (dividendai + supirkimai)",
         "fcf_minus_sbc": "koreguotas FCF (FCF − akcijomis atlyginta; analitinis, ne ataskaitinis FCF)"}
CHANGE = DURATION + INSTANT + ("fcf", "shareholder_returns", "fcf_minus_sbc")
ANNUAL_DAYS = (330, 400)                 # metinis laikotarpis / metų skirtumas tarp palyginamų datų


def _num(x, d):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def display(value, kind):
    if value is None:
        return None
    if kind in ("ratio", "pct_change"):
        return f"{_num(value * 100, 1)} %"
    a = abs(value)
    return f"{_num(value / 1e9, 2)} mlrd. $" if a >= 1e9 else f"{_num(value / 1e6, 1)} mln. $" if a >= 1e6 else f"{_num(value, 0)} $"


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


# ------------------------------------------------------------------ įvestys iš ataskaitos (tik deterministiniai XBRL teiginiai)
def inputs(report):
    """{metrika: {"cur": įrašas, "prev": įrašas}}; įrašas – reikšmė, teiginio ID, įrodymai, laikotarpis, vienetas (iš XBRL įrodymo)."""
    ev = {e["evidence_id"]: e for e in report["evidence"]}
    out = {}
    for c in report["claims"]:
        if c.get("origin") != "deterministic" or c.get("value") is None or "derivation" in c:
            continue
        m = c.get("metric") or ""
        base, slot = (m[:-5], "prev") if m.endswith("_prev") else (m, "cur")
        if base not in DURATION + INSTANT:
            continue
        data = next((ev[e]["excerpt_or_data"] for e in c["evidence_ids"] if e in ev and isinstance(ev[e]["excerpt_or_data"], dict)), {})
        out.setdefault(base, {})[slot] = {"metric": base, "claim_id": c["claim_id"], "dm_id": None, "value": float(c["value"]),
                                          "evidence_ids": list(c["evidence_ids"]), "unit": data.get("unit"),
                                          "start": data.get("start") if base in DURATION else None, "end": data.get("end") or c.get("period")}
    return out


def _check_period(rec):
    """Problema arba None: metinis trukmės faktas turi turėti pradžią ir trukti ~1 m.; momento faktas – turėti datą."""
    if not rec.get("end"):
        return "nežinoma laikotarpio pabaiga"
    if rec["metric"] in DURATION or rec.get("start") is not None:
        if not rec.get("start"):
            return f"{rec['metric']}: nežinoma laikotarpio pradžia"
        n = _days(rec["start"], rec["end"])
        if not ANNUAL_DAYS[0] <= n + 1 <= ANNUAL_DAYS[1]:
            return f"{rec['metric']}: ne metinis laikotarpis ({rec['start']}–{rec['end']})"
    return None


def _same_period(recs):
    ends = {r["end"] for r in recs}
    starts = {r.get("start") for r in recs if r.get("start")}
    if len(ends) > 1 or len(starts) > 1:
        return "skirtingi įvesčių laikotarpiai (" + ", ".join(f"{r['metric']} {r.get('start') or ''}–{r['end']}" for r in recs) + ")"
    return None


def _units(recs):
    us = {r.get("unit") for r in recs}
    if us != {CURRENCY}:
        return f"valiutos / vieneto neatitikimas ({', '.join(sorted(str(u) for u in us))}; laukiama {CURRENCY})"
    return None


def _dm(metric_id, name, formula, kind, recs, value, reason, periods, as_of):
    ok = reason is None
    return {"metric_id": metric_id, "type": TYPE, "name": name, "formula": formula, "kind": kind,
            "inputs": [{k: r.get(k) for k in ("metric", "claim_id", "dm_id", "value", "start", "end", "unit")} for r in recs],
            "input_evidence_ids": sorted({e for r in recs for e in r.get("evidence_ids", [])}),
            "periods": periods, "currency": CURRENCY if kind == "usd" else None, "scale": 1 if kind == "usd" else None,
            "value": value if ok else None, "display": display(value, kind) if ok else None,
            "status": "ok" if ok else "unavailable", "reason": reason, "as_of": as_of}


def _as_input(d, metric):
    """Išvestinis rodiklis kaip kito skaičiavimo įvestis (pvz., FCF → FCF marža)."""
    p = d["periods"]
    return {"metric": metric, "claim_id": None, "dm_id": d["metric_id"], "value": d["value"], "evidence_ids": d["input_evidence_ids"],
            "unit": CURRENCY if d["status"] == "ok" else None, "start": p.get("start"), "end": p.get("end")}


def compute(report):
    """Visi išvestiniai rodikliai (ir neprieinami – su priežastimi). Deterministiška: tie patys įvesties duomenys → tas pats rezultatas."""
    rd = report["meta"]["research_date"]
    X = inputs(report)
    out = {}

    def add(d):
        out[d["metric_id"]] = d
        return d

    def combine(key, a_key, b_key, op, formula, slot):
        a, b = X.get(a_key, {}).get(slot), X.get(b_key, {}).get(slot)
        ref = a or b
        if ref is None:
            return None
        end = ref["end"]
        mid = f"DM-{key}-{end}"
        recs = [r for r in (a, b) if r]
        reason = None
        if a is None or b is None:
            reason = f"trūksta įvesties: {a_key if a is None else b_key} (trūkstama reikšmė nelaikoma nuliu)"
        reason = reason or _units(recs) or next((p for p in map(_check_period, recs) if p), None) or _same_period(recs)
        val = op(a["value"], b["value"]) if reason is None else None
        return add(_dm(mid, NAMES[key], formula, "usd", recs, val, reason, {"start": ref.get("start"), "end": end}, rd))

    def ratio(key, name, num, den, formula, den_label, num_label):
        if num is None and den is None:
            return None
        recs = [r for r in (num, den) if r]
        ref = den or num
        mid = f"DM-{key}-{ref['end']}"
        if num is None or den is None:
            return add(_dm(mid, name, formula, "ratio", recs, None,
                           f"trūksta įvesties: {num_label if num is None else den_label} (trūkstama reikšmė nelaikoma nuliu)",
                           {"start": ref.get("start"), "end": ref["end"]}, rd))
        reason = None
        if num.get("dm_id") and num["value"] is None:
            reason = "skaitiklis neprieinamas"
        if den.get("dm_id") and den["value"] is None:
            reason = reason or "vardiklis neprieinamas"
        reason = reason or _units(recs) or next((p for p in map(_check_period, recs) if p), None) or _same_period(recs)
        if reason is None and den["value"] == 0:
            reason = f"{den_label} lygus 0 – santykis neapibrėžtas"
        if reason is None and den["value"] < 0:
            reason = f"{den_label} neigiamas – santykis neprasmingas (būtų klaidinantis procentas)"
        val = num["value"] / den["value"] if reason is None else None
        return add(_dm(mid, name, formula, "ratio", recs, val, reason, {"start": den.get("start"), "end": den["end"]}, rd))

    for slot in ("cur", "prev"):
        f = combine("fcf", "cfo", "capex", lambda a, b: a - b, "cfo − capex", slot)
        s = combine("shareholder_returns", "dividends", "buybacks", lambda a, b: a + b, "dividends + buybacks", slot)
        if f is not None:
            X.setdefault("fcf", {})[slot] = _as_input(f, "fcf")
        if s is not None:
            X.setdefault("shareholder_returns", {})[slot] = _as_input(s, "shareholder_returns")
        fx, sbc = X.get("fcf", {}).get(slot), X.get("sbc", {}).get(slot)
        if fx is not None:
            recs = [fx] + ([sbc] if sbc else [])
            reason = ("FCF neprieinamas" if fx["value"] is None else
                      "trūksta įvesties: sbc (trūkstama reikšmė nelaikoma nuliu)" if sbc is None else
                      _units(recs) or _check_period(sbc) or _same_period(recs))
            d = add(_dm(f"DM-fcf_minus_sbc-{fx['end']}", NAMES["fcf_minus_sbc"], "(cfo − capex) − sbc", "usd", recs,
                        fx["value"] - sbc["value"] if reason is None else None, reason, {"start": fx.get("start"), "end": fx["end"]}, rd))
            X.setdefault("fcf_minus_sbc", {})[slot] = _as_input(d, "fcf_minus_sbc")
        rev = X.get("revenue", {}).get(slot)
        for key, m, name in (("gross_margin", "gross_profit", "Bendroji marža"), ("operating_margin", "operating_income", "Veiklos marža"),
                             ("net_margin", "net_income", "Grynoji marža"), ("fcf_margin", "fcf", "FCF marža")):
            ratio(key, name, X.get(m, {}).get(slot), rev, f"{m} / revenue", "pajamos", NAMES[m])
        sr = X.get("shareholder_returns", {}).get(slot)
        ratio("returns_to_net_income", "Akcininkams grąžinta / grynasis pelnas", sr, X.get("net_income", {}).get(slot),
              "(dividends + buybacks) / net_income", "grynasis pelnas", "dividendai + supirkimai")
        ratio("returns_to_fcf", "Akcininkams grąžinta / FCF", sr, X.get("fcf", {}).get(slot), "(dividends + buybacks) / (cfo − capex)", "FCF",
              "dividendai + supirkimai")

    for m in CHANGE:
        cur, prev = X.get(m, {}).get("cur"), X.get(m, {}).get("prev")
        if cur is None or prev is None:
            continue
        recs = [prev, cur]
        tag = f"{prev['end']}_{cur['end']}"
        periods = {"from": {"start": prev.get("start"), "end": prev["end"]}, "to": {"start": cur.get("start"), "end": cur["end"]}}
        reason = None
        if cur["value"] is None or prev["value"] is None:
            reason = "įvestis neprieinama"
        reason = reason or _units(recs) or next((p for p in map(_check_period, recs) if p), None)
        if reason is None:
            gap = _days(prev["end"], cur["end"])
            if not ANNUAL_DAYS[0] <= gap <= ANNUAL_DAYS[1]:
                reason = f"laikotarpiai nepalyginami (tarp pabaigų {gap} d., laukiama ~1 m.)"
        diff = cur["value"] - prev["value"] if reason is None else None
        d = add(_dm(f"DM-chg_abs_{m}-{tag}", f"{NAMES[m].capitalize()}: absoliutus pokytis", f"{m}[{cur['end']}] − {m}[{prev['end']}]", "usd",
                    recs, diff, reason, periods, rd))
        if reason is None and prev["value"] * cur["value"] < 0:
            d["sign_change"] = "positive_to_negative" if prev["value"] > 0 else "negative_to_positive"
        pr = reason
        if pr is None and prev["value"] == 0:
            pr = "ankstesnė reikšmė lygi 0 – procentinis pokytis neapibrėžtas (žr. absoliutų pokytį)"
        if pr is None and prev["value"] * cur["value"] < 0:
            pr = "ženklo pokytis (" + ("teigiama → neigiama" if prev["value"] > 0 else "neigiama → teigiama") + \
                 ") – procentinis pokytis neprasmingas (žr. absoliutų pokytį)"
        if pr is None and prev["value"] < 0:
            pr = "neigiama bazė – procentinis pokytis būtų klaidinantis (žr. absoliutų pokytį)"
        add(_dm(f"DM-chg_pct_{m}-{tag}", f"{NAMES[m].capitalize()}: pokytis %", f"({m}[{cur['end']}] − {m}[{prev['end']}]) / {m}[{prev['end']}]",
                "pct_change", recs, (cur["value"] - prev["value"]) / prev["value"] if pr is None else None, pr, periods, rd))
    return [out[k] for k in sorted(out)]


def verify(report):
    """Pakartoja skaičiavimą ir palygina su ataskaitoje esančiu paketu. Grąžina {metric_id: problema} netinkamiems rodikliams."""
    ev = {e["evidence_id"] for e in report["evidence"]}
    fresh = {d["metric_id"]: d for d in compute(report)}
    bad = {}
    for d in report.get("derived_metrics") or []:
        mid = d.get("metric_id")
        f = fresh.get(mid)
        if f is None:
            bad[mid] = "rodiklio nėra pakartotiniame skaičiavime"
        elif f["status"] != d.get("status"):
            bad[mid] = "pakartotinio skaičiavimo būsena kita"
        elif f["status"] == "ok" and (d.get("value") is None or abs(f["value"] - d["value"]) > 1e-9 * max(1.0, abs(f["value"]))):
            bad[mid] = "reikšmė neatitinka pakartotinio skaičiavimo"
        elif [e for e in d.get("input_evidence_ids") or [] if e not in ev]:
            bad[mid] = "įvesties įrodymų nėra ataskaitoje"
    return bad


def pack(report):
    """Glausta forma AI įrodymų paketui (prieinami ir neprieinami – su priežastimi)."""
    return [{"id": d["metric_id"], "name": d["name"], "formula": d["formula"], "value": d["display"], "periods": d["periods"],
             "status": d["status"], **({"reason": d["reason"]} if d["reason"] else {}), **({"sign_change": d["sign_change"]} if d.get("sign_change") else {})}
            for d in report.get("derived_metrics") or []]
