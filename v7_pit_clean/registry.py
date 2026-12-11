"""C4 požymių registras (`feature_registry.json`) visiems 115 modelio požymių.

Priklausomybės nuo SEC serijų nustatomos DINAMIŠKAI: sintetinei „pilnai“ įmonei pašalinama po vieną seriją (sąvokų grupę) ir
žiūrima, kurie požymiai pasikeičia. Taip registras atspindi faktinį kodą, o ne rankinį aprašą.
Aprašai (apibrėžimas, formulė, grupė) – iš užšaldyto V6.2 registro (`out_v6/stage2/feature_registry_v6.json`).

  python -m v7_pit_clean.registry      # → v7_pit_clean/feature_registry.json
"""
import copy
import json
import math

from . import asof as A
from . import build as B
from . import semantics_b as SB
from . import strict as ST

OUT = "v7_pit_clean/feature_registry.json"
V62_REG = "out_v6/stage2/feature_registry_v6.json"
FEATURE_LISTS = "out_v6/h1_models/feature_lists.json"
T = "2023-12-31"

IMPUTATION = {   # paveldėti „trūksta → 0“ / ribos (ne ateities informacija) – reikia savininko sprendimo
    "fcf_margin": "capex trūksta → 0 (`v4/features_v4.py` 94)",
    "fcf_margin_chg": "capex trūksta → 0 (`v4/features_v4.py` 94–95)",
    "burn_to_cash": "capex trūksta → 0 (94); FCF ≥ 0 → 0,0 (deginimo nėra – ekonomiškai apibrėžta); grynieji ≤ 0 → 10 (riba) (124)",
    "quick_ratio": "atsargos trūksta → 0 (`v4/features_v4.py` 107)",
    "debt_equity": "skola = pateiktų dalių suma, trūkstamos dalys → 0 (`v3/features.py` 168–169; `v4/features_v4.py` 113–117)",
    "no_debt": "skola = pateiktų dalių suma, trūkstamos dalys → 0 (`v3/features.py` 168–169)",
    "debt_due12_to_cash": "grynieji: trump. investicijos trūksta → 0 (`v3/features.py` 166); grynieji ≤ 0 → 50 (riba)",
    "cash_runway_y": "FCF: capex → 0; grynieji: trump. investicijos → 0; FCF ≥ 0 → 10 (riba) (`v3/features.py` 138, 166, 176)",
    "fcf_conv": "FCF: capex → 0; EBITDA: D&A → 0 (`v3/features.py` 138, 145)",
    "netdebt_ebitda": "skola / grynieji trūksta → 0; EBITDA: D&A → 0 (`v3/features.py` 145, 177)",
    "ebitda_g": "D&A trūksta → 0 (`v3/features.py` 145, 148)",
    "ebitda_margin_chg": "D&A trūksta → 0 (`v3/features.py` 145, 148)",
    "roic": "investuotas kapitalas: nuosavybė / skola / grynieji trūksta → 0 (`v3/features.py` 195)",
    "growth_x_profitable": "paveldi `fcf_margin` (capex → 0)",
    "burn_x_low_runway": "paveldi `burn_to_cash` (capex → 0); `runway_burn_y`: trump. investicijos kitos datos → 0 (`v6/features_v6.py` 175); FCF ≥ 0 → 0",
    "conc_disclosed": "FS&Notes `no_data` → 0 (V6.2). C4 variantas `conc_disclosed__nan_nodata` – NaN",
}
MASKED = {"accel": "NaN, jei trūksta g0 arba g1 (V6.2 maskavimas; V3 0 neperduodamas)",
          "gm_up": "NaN, jei trūksta gm_stab (V6.2 maskavimas)"}
OVERRIDE = {"eq_issue_assets": "C4 pakeitimas: laikotarpio faktas ≤ t → reikšmė (tikras 0 lieka 0); kitaip NaN. Jautrumas – `eq_issue_assets__prior0`",
            "n_quarters_hist": "Užšaldyta formulė su PIT faktais ir be tuščių serijų → NaN, jei iki t nėra ketvirtinių pajamų (0 neįmanomas)"}
GROUPS_SRC = {"k8": "SEC submissions (8-K)", "nt": "SEC submissions (NT 10-K / NT 10-Q)", "fsn": "SEC FS&Notes", "inter": "išvestinis"}


def rich_company():
    """Sintetinė įmonė su visomis serijomis (2016–2023): ketvirčiai, YTD, metiniai, momentinės reikšmės, dei."""
    B.ensure_extensions()
    from v3 import xbrl as XB
    g, dei = {}, {}

    def add(tag, f, unit="USD", node=None):
        (node if node is not None else g).setdefault(tag, {"units": {}})["units"].setdefault(unit, []).append(f)

    for k, tags in XB.DURATION.items():
        base = {"rev": 1000.0, "cogs": 600.0, "gp": 400.0, "opinc": 150.0, "ni": 100.0, "cfo": 160.0, "capex": 40.0, "da": 30.0}.get(k, 20.0)
        for y in range(2016, 2024):
            gr = 1.12 ** (y - 2016)
            for qi, (s, e, fl) in enumerate((("01-01", "03-31", "05-10"), ("04-01", "06-30", "08-10"), ("07-01", "09-30", "11-10"))):
                v = base / 4 * gr * (1 + 0.02 * qi)
                add(tags[0], {"start": f"{y}-{s}", "end": f"{y}-{e}", "val": v, "filed": f"{y}-{fl}", "accn": f"q{y}{qi}", "form": "10-Q"})
                if qi:
                    add(tags[0], {"start": f"{y}-01-01", "end": f"{y}-{e}", "val": v * (qi + 1), "filed": f"{y}-{fl}", "accn": f"q{y}{qi}", "form": "10-Q"})
            if y < 2023:
                add(tags[0], {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": base * gr, "filed": f"{y + 1}-02-20", "accn": f"k{y}", "form": "10-K"})
    inst = {"equity": 500.0, "assets": 2000.0, "cash": 200.0, "debt": 300.0, "debt_cur": 50.0, "st_borrow": 10.0, "sti": 40.0, "assets_cur": 700.0,
            "liab_cur": 400.0, "lease_liab": 60.0, "debt_due_12m": 45.0, "receivables": 150.0, "deferred_rev": 30.0, "rpo": 90.0, "inventory": 120.0,
            "liab": 1500.0}
    for k, tags in XB.INSTANT.items():
        for y in range(2016, 2024):
            for e, fl in (("03-31", "05-10"), ("06-30", "08-10"), ("09-30", "11-10")) + ((("12-31", f"{y + 1}-02-20"),) if y < 2023 else ()):
                add(tags[0], {"end": f"{y}-{e}", "val": inst.get(k, 100.0) * 1.05 ** (y - 2016), "filed": fl if "-" in fl and len(fl) > 5 else f"{y}-{fl}",
                              "accn": f"i{y}{e}", "form": "10-Q"})
    for y in range(2016, 2024):
        add("EntityCommonStockSharesOutstanding", {"end": f"{y}-10-31", "val": 1e6 * (1 + 0.01 * (y - 2016)), "filed": f"{y}-11-10", "accn": f"s{y}",
                                                   "form": "10-Q"}, "shares", dei)
        add("EntityPublicFloat", {"end": f"{y}-06-30", "val": 5e8, "filed": f"{y + 1}-02-20" if y < 2023 else f"{y}-11-10", "accn": f"p{y}", "form": "10-K"},
            "USD", dei)
        add("EntityNumberOfEmployees", {"end": f"{y}-12-31" if y < 2023 else f"{y}-09-30", "val": 1000 + 10 * y, "filed": f"{y + 1}-02-20" if y < 2023 else f"{y}-11-10",
                                        "accn": f"e{y}", "form": "10-K"}, "pure", dei)
    return {"facts": {"us-gaap": g, "dei": dei}}


def _feat(cf):
    cfa, _ = A.asof_cf(cf, T)
    return B.fact_features(B.series_t(cfa), T, evidence=SB.evidence_a(cf, T))


def _eq(a, b):
    an = a is None or (isinstance(a, float) and math.isnan(a))
    bn = b is None or (isinstance(b, float) and math.isnan(b))
    return (an and bn) or (not an and not bn and a == b)


def burning(cf):
    """Variantas su neigiamu CFO (deginimo požymiams, kurie teigiamo FCF įmonei – NaN)."""
    from v3 import xbrl as XB
    c = copy.deepcopy(cf)
    for tg in XB.DURATION["cfo"][:1]:
        for arr in c["facts"]["us-gaap"].get(tg, {"units": {}})["units"].values():
            for f in arr:
                f["val"] = -abs(f["val"])
    return c


def dependencies():
    """{požymis: [serijų raktai]} – pašalinus seriją pasikeičia požymis (dvi sintetinės įmonės: pelninga ir deginanti)."""
    deps, base, concepts = {}, None, None
    for cf in (rich_company(), burning(rich_company())):
        d, b, concepts = _dependencies(cf)
        base = b if base is None else {**b, **{k: v for k, v in base.items() if not (v is None or (isinstance(v, float) and math.isnan(v)))}}
        for k, v in d.items():
            deps[k] = sorted(set(deps.get(k, [])) | set(v))
    return deps, base, concepts


def _dependencies(cf):
    from v3 import xbrl as XB
    base = _feat(cf)
    deps = {}
    groups = {**{k: ("us-gaap", v) for k, v in XB.DURATION.items()}, **{k: ("us-gaap", v) for k, v in XB.INSTANT.items()},
              "shares": ("dei", ["EntityCommonStockSharesOutstanding"]), "public_float": ("dei", ["EntityPublicFloat"]),
              "employees": ("dei", ["EntityNumberOfEmployees"])}
    for key, (tax, tags) in groups.items():
        c = copy.deepcopy(cf)
        for tg in tags:
            c["facts"][tax].pop(tg, None)
        f = _feat(c)
        for k in set(base) | set(f):
            if not k.startswith("__") and not _eq(base.get(k), f.get(k)):
                deps.setdefault(k, []).append(key)
    return deps, base, {k: list(v[1]) for k, v in groups.items()}


def module_of(f):
    from v3 import features as FT3
    from v4 import features_v4 as F4M
    from v5 import quarterly as QF
    from v6 import features_v6 as FV
    from v6 import nt_filings as NT
    if f.startswith("k8_"):
        return "k8", "v5.event_features.compute + v7_pit_clean.build.k8_clean"
    if f in NT.FEATURES:
        return "nt", "v6.nt_filings.features (nt_clean)"
    if f.startswith("conc_"):
        return "fsn", "v5.fsn_concentration.features (fsn_clean)"
    if f in ("growth_x_profitable", "accruals_x_growth", "burn_x_low_runway"):
        return "inter", "v6.features_v6.interactions"
    if f in FV.FUND_NEW:
        return "v6_fund", "v6.features_v6.fund_features"
    if f in getattr(QF, "FEATURES", []):
        return "v5_q", "v5.quarterly.features"
    if f in {"ni_g", "cash_conv", "op_consistency", "lease_to_assets", "debt_due12_to_cash", "no_debt"}:
        return "v5_extra5", "v5.features_v5.extra5"
    if f in FT3.ALL:
        return "v3", "v3.features.features_fin"
    if f in F4M.ALL:
        return "v4", "v4.features_v4.extra"
    return "?", "?"


def build():
    v62 = json.load(open(V62_REG))["features"]
    fl = json.load(open(FEATURE_LISTS))
    M = sorted({f for v in fl.values() for f in v["features"]})
    deps, base, concepts = dependencies()
    reg = {}
    for f in M:
        grp, mod = module_of(f)
        r62 = v62.get(f, {})
        dep = sorted(deps.get(f, []))
        if f in ("growth_x_profitable", "accruals_x_growth", "burn_x_low_runway"):
            dep = {"growth_x_profitable": ["rev_g", "fcf_margin"], "accruals_x_growth": ["accruals", "rev_g"],
                   "burn_x_low_runway": ["burn_to_cash", "runway_burn_y", "fcf_positive"]}[f]
        fact_based = grp not in ("k8", "nt", "fsn", "inter")
        status = "IMPLEMENTED"                       # S2–S5 (2026-12-11): visi anksčiau DECISION_REQUIRED – nuspręsti
        strict_f = f in ST.REQUIRED_INPUTS
        if fact_based and not dep and f not in ("accel",):
            status = "BLOCKED" if not fact_based else status
        reg[f] = {
            "group": r62.get("group"), "definition": r62.get("definition"), "formula": r62.get("formula"), "source": GROUPS_SRC.get(grp, "SEC companyfacts"),
            "module": mod,
            "xbrl_concepts": sorted({c for d in dep for c in concepts.get(d, [])}) if fact_based else (["8-K items (submissions)"] if grp == "k8" else
                             ["NT 10-K", "NT 10-Q"] if grp == "nt" else ["FS&Notes num/txt (koncentracija)"] if grp == "fsn" else []),
            "unit": "USD / shares (us-gaap), USD / shares / pure (dei) – kiti atmetami" if fact_based else ("skaičius / dienos" if grp in ("k8", "nt") else "dalis"),
            "period": "TTM (metinis / YTD / 4 ketv.), ketvirtiniai arba momentiniai – pagal užšaldytą serijų kūrėją" if fact_based else
                      ("90 / 365 d. langai, 3 m., dienos nuo įvykio" if grp in ("k8", "nt") else ("≤ 550 d. senumo ataskaitos" if grp == "fsn" else "kaip įvesčių")),
            "filing_rule": "filed ≤ t (`v7_pit_clean.asof`)" if fact_based else ("filing_date ≤ t" if grp in ("k8", "nt") else ("filed ≤ t" if grp == "fsn" else "paveldi")),
            "period_end_rule": "end ≤ t" if fact_based else "–",
            "restatement": "latest ≤ t (savininko sprendimas)" if fact_based else "–",
            "missing": (f"S2-B (pagrindinė): privalomi {SB.RULES[f]['mandatory']} – trūksta → NaN; neprivalomi {SB.RULES[f]['optional']} – "
                        "reported_value / explicit_zero; never_reported_zero tik be jokio registruoto ar alternatyvaus fakto ≤ t ir su balanso "
                        "inkaru; anksčiau pateiktas / dviprasmis → NaN" if f in SB.FEATURES else None) or
                       (f"S2: trūksta bet kurios įvesties → NaN (būtinos: {', '.join(ST.REQUIRED_INPUTS[f])})" if strict_f else None) or
                       MASKED.get(f) or OVERRIDE.get(f) or ("C4: CIK nėra šaltinyje → NaN" if grp == "k8" else
                       "nematyta įmonė → NaN" if grp == "nt" else "no_data → NaN" if grp == "fsn" else "bet kuri įvestis NaN → NaN" if grp == "inter"
                       else "trūksta įvesties → NaN (užšaldyta DM taisyklė)"),
            "zero": ("explicit_zero lieka 0; never_reported_zero – išvestas 0 su įrodymų įrašu (`__b_evidence`); A – `__strictA`, V6.2 – `__v62sem`"
                     if f in SB.FEATURES else
                     f"užšaldyta imputacija ({IMPUTATION.get(f, 'no_data → 0')}) – tik jautrumo variante `{f}__v62sem`" if strict_f else
                     "tikras pateiktas 0 lieka 0" if f == "eq_issue_assets" else "0 = šaltinyje yra, įvykių nėra" if grp in ("k8", "nt") else
                     IMPUTATION.get(f, "0 tik iš apskaičiuotų reikšmių")),
            "not_applicable": "vardiklis ≤ 0 arba neprasmingas (pvz., neigiama bazė) → NaN",
            "dependencies": dep,
            "provenance": "cf_t SHA (`asof.digest`), atmetimo priežastys; pilna kilmė – `asof.asof_cf(..., lineage=[])`" if fact_based else
                          "šaltinio failo SHA; FS&Notes – adsh; 8-K / NT – accession",
            "tests": ["tests/test_c4_pipeline.py"] + (["tests/test_v7_pit_clean.py"] if f in ("eq_issue_assets", "n_quarters_hist") else []) +
                     (["tests/test_c4_strict.py"] if strict_f else []) + (["tests/test_c4_semantics_b.py"] if f in SB.FEATURES else []),
            "status": status,
            "decision_required": None,
            "formula_b": SB.RULES[f]["formula"] if f in SB.FEATURES else None,
            "semantics": ({"primary": "S2-B", "sensitivity": [f + SB.STRICT_A, f + ST.SUFFIX]} if f in SB.FEATURES else
                          {"primary": "S2-A", "sensitivity": [f + ST.SUFFIX]} if strict_f else
                          {"primary": "S4", "sensitivity": ["eq_issue_assets__prior0"]} if f == "eq_issue_assets" else
                          {"primary": "frozen-pit", "sensitivity": []}),
            "owner_decision": ("S2 variantas B (pagrindinė, 2026-12-11); A – `__strictA`, V6.2 – `__v62sem` (jautrumo)" if f in SB.FEATURES else
                               "S2: griežta semantika pagrindinė; užšaldyta – `__v62sem` (jautrumo)" if strict_f else
                               "S3: bulk submissions priimtas; 0,54 % neatitikimų 2013–2021 dokumentuota; 2012 – UNVERIFIABLE; "
                               "jautrumo analizė be 8-K požymių" if grp == "k8" else
                               "S4: NaN pagrindinė; `__prior0` – tik jautrumo" if f == "eq_issue_assets" else None),
            "sensitivity_variant": ([f + SB.STRICT_A, f + ST.SUFFIX] if f in SB.FEATURES else (f + ST.SUFFIX) if strict_f else
                                    ("eq_issue_assets__prior0" if f == "eq_issue_assets" else None)),
            "synthetic_value_present": (not (base.get(f) is None or (isinstance(base.get(f), float) and math.isnan(base.get(f))))) if fact_based else None,
        }
    out = {"feature_version": B.FEATURE_VERSION, "n_features": len(reg), "features": reg,
           "owner_decisions": "INVESTAI_C4_OWNER_DECISIONS.md (S1–S13, 2026-12-11)",
           "variants": {"eq_issue_assets__prior0": "S4 jautrumas: 0, jei sąvoka pateikta ankstesniame laikotarpyje ir faktas ≤ t",
                        "conc_disclosed__nan_nodata": "v1 pavadinimas; = pagrindinis `conc_disclosed` (S2)",
                        **{k + ST.SUFFIX: "S2 jautrumas: užšaldyta V6.2 semantika (trūkstama įvestis → 0 / riba)"
                           for k in ST.FACT_STRICT + ST.AUX_STRICT + ST.INTER_STRICT + ST.FSN_STRICT},
                        **{k + SB.STRICT_A: "S2 jautrumas: griežta semantika A (bet kuri trūkstama įvestis → NaN; v2 pagrindinė)"
                           for k in SB.FEATURES}},
           "s2_variant_b": {"features": list(SB.FEATURES), "optional_components": SB.OPTIONAL, "debt_evidence_nonzero": SB.DEBT_EVIDENCE,
                            "statuses": list(SB.STATUSES), "rules": SB.RULES,
                            "status_columns": ["__b_comp_<sti|debt|debt_cur|st_borrow>", "__b_reason_<...>", "__b_status_<požymis>",
                                               "__b_evidence"],
                            "doc": "INVESTAI_C4_S2B_SEMANTICS.md"},
           "non_model_corrected": {"eq_issue_mcap": "NaN (reikia rinkos kapitalizacijos – C4 neskaičiuojama)",
                                   "acq_int": "laikotarpio faktas ≤ t → reikšmė; kitaip NaN"}}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1, sort_keys=True)
    return out


if __name__ == "__main__":
    r = build()
    from collections import Counter
    print(Counter(v["status"] for v in r["features"].values()))
    print("be priklausomybių:", [k for k, v in r["features"].items() if not v["dependencies"]])
    print("sintetinėje įmonėje NaN:", [k for k, v in r["features"].items() if v["synthetic_value_present"] is False])
