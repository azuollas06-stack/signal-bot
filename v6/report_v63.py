"""V6.3 ataskaitų lentelės iš out_v6/stage3/results.json (skaičiai – tik iš rezultatų failo).

  python -m v6.report_v63     # → out_v6/stage3/tables/*.md
"""
import json
import os
import sys

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage3")
STATES = ["complete", "incomplete_window", "exit_in_window", "data_missing", "data_missing_base", "base_stale", "base_too_small",
          "excluded_financial", "size_unknown", "below_size_threshold"]


def pct(x):
    return "–" if x is None else f"{x * 100:.1f}".replace(".", ",")


def main():
    r = json.load(open(os.path.join(OUT, "results.json")))
    C = {k: v for k, v in r["coverage"].items() if not k.startswith("_")}
    os.makedirs(os.path.join(OUT, "tables"), exist_ok=True)
    t = {}
    L = ["| Tikslas | Teigiamų | Neigiamų | Teig. dalis | " + " | ".join(STATES) + " |", "|---|---|---|---|" + "---|" * len(STATES)]
    for tid, c in C.items():
        sc = c["status_counts"]
        L.append(f"| `{tid}` | {c['positives']} | {c['negatives']} | {pct(c['positive_rate'])} | " + " | ".join(str(sc.get(s, 0)) for s in STATES) + " |")
    t["summary.md"] = "\n".join(L)
    for key, title in (("by_year", "Metai"), ("by_priced", "Kainos (1 = yra)"), ("by_size_mixed", "Mišrus dydžio kvintilis (V4)"),
                       ("by_public_float_quintile", "Public float kvintilis"), ("by_sector_hist", "Sektorius (istorinis SIC)"),
                       ("by_listed_now", "Listinguota šiandien")):
        L = []
        for tid, c in C.items():
            g = c[key]
            ks = sorted(g, key=lambda k: (k == "nan", k))
            L += [f"**`{tid}`**", "", f"| {title} | n | Su etikete | Teig. | Neig. | Etiketės dalis | Teig. dalis |", "|---|---|---|---|---|---|---|"]
            L += [f"| {k} | {g[k]['n']} | {g[k]['complete']} | {g[k]['pos']} | {g[k]['neg']} | {pct(g[k]['labeled_share'])} | {pct(g[k]['positive_rate'])} |" for k in ks]
            L.append("")
        t[f"{key}.md"] = "\n".join(L)
    L = ["| Tikslas | Įmonių iš viso | Su etikete | Su teigiama | Etikečių / įmonę (med.) | Maks. | 10 įmonių dalis teigiamų |", "|---|---|---|---|---|---|---|"]
    for tid, c in C.items():
        b = c["by_company"]
        L.append(f"| `{tid}` | {b['companies_total']} | {b['companies_labeled']} | {b['companies_with_positive']} | {b['labels_per_company_median']} | "
                 f"{b['labels_per_company_max']} | {pct(b['top10_company_share_of_positives'])} |")
    t["by_company.md"] = "\n".join(L)
    E = {k: v for k, v in r["embargo"].items() if not k.startswith("_")}
    L = ["| Tikslas | Horizontas | Protokolo min. embargo (m.) | Reikalingas pagal duomenis (m.) | Etiketė žinoma po t (d.): mediana / p95 / maks. |",
         "|---|---|---|---|---|"]
    for tid, e in E.items():
        a = e["label_availability_lag_days"]
        L.append(f"| `{tid}` | {e['horizon_months']} | {e['protocol_min_embargo_years']} | {e['required_embargo_years_observed']} | "
                 f"{a['median']} / {a['p95']} / {a['max']} |")
    L += ["", "| Tikslas | E | Etiketė žinoma po testo datos | Langas persidengia su testo data |", "|---|---|---|---|"]
    for tid, e in E.items():
        for k, v in e["by_embargo"].items():
            if int(k) <= 7:
                L.append(f"| `{tid}` | {k} | {v['label_known_after_test_date']} | {v['window_overlaps_test_date']} |")
    t["embargo.md"] = "\n".join(L)
    G = r["c_family"]["d1_gate"]
    L = ["| Horizontas | Išėjimų lange | Su kainomis iki išėjimo | Aprėptis | Bankrotų | Su kainomis | Aprėptis | Vartai |", "|---|---|---|---|---|---|---|---|"]
    for m, g in G.items():
        L.append(f"| {m} mėn. | {g['exits_in_window']} | {g['exits_with_price_through_exit']} | {pct(g['coverage'])} | {g['bankrupt_exits']} | "
                 f"{g['bankrupt_with_price']} | {pct(g['bankrupt_coverage'])} | {'PRAEINA' if g['gate_pass'] else 'NEPRAEINA'} |")
    L += ["", "| Horizontas | Išėjimo tipas | n | Su kainomis |", "|---|---|---|---|"]
    for m, g in G.items():
        L += [f"| {m} | {k} | {v['n']} | {v['with_price']} |" for k, v in g["by_exit_type"].items()]
    L += ["", "| Horizontas | Kainų būsenos (be grąžų) |", "|---|---|"]
    L += [f"| {m} | {', '.join(f'{k}: {v}' for k, v in g['price_states'].items())} |" for m, g in G.items()]
    t["c_gate.md"] = "\n".join(L)
    for n, x in t.items():
        open(os.path.join(OUT, "tables", n), "w").write(x + "\n")
    print("lentelės:", list(t))
    return 0


if __name__ == "__main__":
    sys.exit(main())
