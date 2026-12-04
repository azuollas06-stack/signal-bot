"""XBRL žymų validavimas: kiek V2 pasirinkimų buvo vėliau pateiktos (pataisytos / perklasifikuotos) reikšmės (klaida D5)
ir kiek tai paveikė; bendrų ir veiklos pajamų žymų konfliktai."""
import numpy as np


def summarize(cmp, extra):
    out = {}
    for concept in ("rev", "ni", "cfo", "gp", "opinc"):
        tot = sum(c.get(concept, {}).get("periods", 0) for c in cmp.values())
        later = sum(c.get(concept, {}).get("v2_later_filed", 0) for c in cmp.values())
        vd = sum(c.get(concept, {}).get("v2_later_and_value_differs", 0) for c in cmp.values())
        comp = sum(1 for c in cmp.values() if c.get(concept, {}).get("v2_later_filed", 0) > 0)
        years = {}
        for c in cmp.values():
            for y, k in (c.get(concept, {}).get("by_period_year") or {}).items():
                years[int(y)] = years.get(int(y), 0) + k
        out[concept] = {"periods": tot, "v2_used_later_filing": later, "share": round(later / tot, 4) if tot else None,
                        "value_also_differs": vd, "companies_affected": comp, "by_period_year": dict(sorted(years.items()))}
    out["revenue_tags"] = {"periods_with_both_Revenues_and_ASC606": extra.get("rev_tag_both"),
                           "of_which_value_differs_gt_1pct": extra.get("rev_tag_diff")}
    return out
