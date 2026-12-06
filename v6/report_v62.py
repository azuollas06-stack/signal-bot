"""V6.2 ataskaitų lentelės iš out_v6/stage2/results.json (skaičiai – tik iš rezultatų failo).

  python -m v6.report_v62     # → out_v6/stage2/tables/*.md (ataskaitos pasakojimas rašomas atskirai)
"""
import json
import os
import sys

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage2")


def pct(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f}".replace(".", ",")


def num(x, d=3):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


def load():
    res = json.load(open(os.path.join(OUT, "results.json")))
    reg = json.load(open(os.path.join(OUT, "feature_registry_v6.json")))["features"]
    return res, reg


def coverage_tables(res, reg):
    C = res["coverage"]
    L = ["| Požymis | Kilmė | Grupė | Tipas | Visos | Su kainomis | Be kainų | Ne finansinės | Statusas |", "|---|---|---|---|---|---|---|---|---|"]
    bp = C["by_priced"]
    for f, r in reg.items():
        L.append(f"| `{f}` | {r['origin']} | {r['group']} | {r['kind']} | {pct(C['overall'][f])} | {pct(bp['1']['coverage'][f])} | "
                 f"{pct(bp['0']['coverage'][f])} | {pct(C['non_financial'][f])} | {r['status']} |")
    years = sorted(C["by_year"], key=int)
    Y = ["| Požymis | " + " | ".join(years) + " |", "|---|" + "---|" * len(years)]
    for f in reg:
        Y.append(f"| `{f}` | " + " | ".join(pct(C["by_year"][y]["coverage"][f], 0) for y in years) + " |")
    qs = [q for q in sorted(C["by_public_float_quintile"]) if q != "nan"]
    S = ["| Požymis | " + " | ".join(f"PF Q{int(float(q)) + 1}" for q in qs) + " | PF nėra | " +
         " | ".join(f"Mišrus Q{int(float(q)) + 1}" for q in sorted(C["by_size_quintile_mixed"])) + " |",
         "|---|" + "---|" * (len(qs) + 1 + len(C["by_size_quintile_mixed"]))]
    for f in reg:
        S.append(f"| `{f}` | " + " | ".join(pct(C["by_public_float_quintile"][q]["coverage"][f], 0) for q in qs) + " | " +
                 pct((C["by_public_float_quintile"].get("nan") or {}).get("coverage", {}).get(f), 0) + " | " +
                 " | ".join(pct(C["by_size_quintile_mixed"][q]["coverage"][f], 0) for q in sorted(C["by_size_quintile_mixed"])) + " |")
    secs = sorted(C["by_sector_hist"], key=lambda s: -C["by_sector_hist"][s]["n"])
    T = ["| Požymis | " + " | ".join(f"{s} (n={C['by_sector_hist'][s]['n']})" for s in secs) + " |", "|---|" + "---|" * len(secs)]
    for f in reg:
        T.append(f"| `{f}` | " + " | ".join(pct(C["by_sector_hist"][s]["coverage"][f], 0) for s in secs) + " |")
    return "\n".join(L), "\n".join(Y), "\n".join(S), "\n".join(T)


def psi_table(res, reg):
    P = res["psi"]["features"]
    L = ["| Požymis | Maks. gretimų metų PSI | Metai | Maks. PSI (tik reikšmės) | Metai | Dreifas | Aprėpties šuoliai (p. p.) | Tik po lūžio | Žinomi lūžiai |",
         "|---|---|---|---|---|---|---|---|---|"]
    for f in reg:
        p = P.get(f)
        if not p:
            continue
        L.append(f"| `{f}` | {num(p['max_adjacent_psi'])} | {p['max_adjacent_year'] or '–'} | {num(p['max_adjacent_psi_values'])} | "
                 f"{p['max_adjacent_values_year'] or '–'} | {p['drift']} | {', '.join(f'{y}: {v:+.0f}' for y, v in p['coverage_jumps_pp']) or '–'} | "
                 f"{'taip' if p['post_break_only'] else '–'} | {'; '.join(p['known_break_years_hit']) or '–'} |")
    return "\n".join(L)


def cluster_table(res):
    C = res["correlation"]["primary_priced_all_features"]
    L = ["| Atstovas | Nariai | Dublikatai (|ρ| > 0,99) | Poros (ρ) |", "|---|---|---|---|"]
    for c in C["clusters"]:
        L.append(f"| `{c['representative']}` | {', '.join('`' + m + '`' for m in c['members'])} | "
                 f"{', '.join('`' + m + '`' for m in c['duplicates_of_representative']) or '–'} | "
                 f"{'; '.join(f'{a}–{b}: {num(r, 3)}' for a, b, r in c['pairs'][:8])} |")
    U = res["correlation"]["unpriced_non_market"]
    L2 = ["| Atstovas | Nariai |", "|---|---|"] + [f"| `{c['representative']}` | {', '.join(c['members'])} |" for c in U["clusters"]]
    return "\n".join(L), "\n".join(L2), C.get("not_tested_too_few_obs") or []


def probe_table(res, reg, only_flagged=False):
    S = res["selection"]["features"]
    L = ["| Požymis | Kainų buvimas: reikšmė | trūkumas | Listingas šiandien (visos): reikšmė | trūkumas | Listingas šiandien (su kainomis): reikšmė | trūkumas | Žymos |",
         "|---|---|---|---|---|---|---|---|"]
    for f in reg:
        s = S.get(f)
        if not s or (only_flagged and not s["flags"]):
            continue
        p = s["probes"]
        g = lambda n, k: num((p.get(n) or {}).get(k))
        L.append(f"| `{f}` | {g('priced_vs_unpriced', 'value')} | {g('priced_vs_unpriced', 'missing')} | {g('listed_now_all', 'value')} | "
                 f"{g('listed_now_all', 'missing')} | {g('listed_now_priced', 'value')} | {g('listed_now_priced', 'missing')} | "
                 f"{', '.join(s['flags']) or '–'} |")
    return "\n".join(L)


def main():
    res, reg = load()
    os.makedirs(os.path.join(OUT, "tables"), exist_ok=True)
    a, b, c, d = coverage_tables(res, reg)
    cl, cl_u, nt = cluster_table(res)
    files = {"coverage_overall.md": a, "coverage_by_year.md": b, "coverage_by_size.md": c, "coverage_by_sector.md": d,
             "psi.md": psi_table(res, reg), "clusters.md": cl + "\n\nBe kainų (ne rinkos požymiai):\n\n" + cl_u +
             "\n\nNetikrinta (per mažai stebėjimų): " + ", ".join(nt),
             "probes_all.md": probe_table(res, reg), "probes_flagged.md": probe_table(res, reg, True)}
    for n, t in files.items():
        open(os.path.join(OUT, "tables", n), "w").write(t + "\n")
    print("lentelės:", list(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
