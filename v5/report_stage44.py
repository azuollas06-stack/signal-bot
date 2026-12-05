"""4.4 etapo ataskaitų lentelės iš out_v5/stage44/*.json (tik atvaizdavimas; išvados rašomos dokumentuose ranka)."""
import gzip
import json
import os
from collections import Counter

D = "out_v5/stage44"


def load(name, default=None):
    p = os.path.join(D, name)
    return json.load(open(p)) if os.path.exists(p) else default


def n(x, d=3):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


def pc(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f} %".replace(".", ",")


def ci(m):
    c = (m or {}).get("auc_ci95")
    return f"[{n(c[0])}; {n(c[1])}]" if c else "–"


REL = {"ok": "pakankama", "limited": "ribota", "too_small": "per maža"}


def mrow(name, m):
    if not m:
        return f"| {name} | – | – | – | – | – | – | – | – | – | – |"
    c = m.get("confusion") or {}
    return (f"| {name} | {m.get('n')} | {m.get('pos')} | {pc(m.get('prevalence'))} | {n(m.get('auc'))} {ci(m)} | {n(m.get('pr_auc'))} | "
            f"{pc(m.get('precision'))} | {pc(m.get('recall'))} | {n(m.get('f1'))} | {c.get('tp', '–')}/{c.get('fp', '–')}/{c.get('fn', '–')}/{c.get('tn', '–')} | "
            f"{REL.get(m.get('reliability'), m.get('reliability'))} |")


HDR = ["| Grupė | n | Teig. | Dažnis | AUC [95 % PI] | PR-AUC | Tikslumas | Atgaminimas | F1 | TP/FP/FN/TN | Imtis |",
       "|---|---|---|---|---|---|---|---|---|---|---|"]


def metrics_table(d, keys=None, label=lambda k: k):
    L = list(HDR)
    for k, m in d.items():
        if keys is None or k in keys:
            L.append(mrow(label(k), m))
    return L


def parser_summary(pa):
    if not pa:
        return {}
    docs = [d for d in pa["documents"] if "error" not in d]
    return {it: dict(Counter(d[it]["status"] for d in docs)) for it in ("1", "1a", "7", "8")}, docs


def sic_hist_summary(sh, allu_ciks=None):
    comp = (sh or {}).get("companies") or {}
    changed, same, nohdr, cur_diff, fin_flip = 0, 0, 0, 0, []
    from . import fin_class as FC
    for cik, v in comp.items():
        hist = [s for d, s in v.get("history") or [] if s]
        if not hist:
            nohdr += 1
            continue
        if len(set(hist)) > 1:
            changed += 1
        else:
            same += 1
        cur = str(v.get("current_sic") or "")
        if cur and hist[0] != cur:
            cur_diff += 1
        cls = {FC.classify(s)["class"] for s in hist + ([cur] if cur else [])}
        if len(cls) > 1 and cls & {"bank", "insurer"}:
            fin_flip.append({"cik": cik, "history": v.get("history"), "current": cur, "classes": sorted(cls)})
    return {"companies": len(comp), "stable": same, "changed": changed, "no_header_sic": nohdr, "first_differs_from_current": cur_diff,
            "bank_insurer_class_changes": fin_flip}
