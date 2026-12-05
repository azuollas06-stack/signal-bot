"""V5 požymių biblioteka: registras (apibrėžimas, formulė, šaltinis, prieinamumo taisyklė, trūkumo politika) ir nauji XBRL požymiai.

Esami V3/V4 požymiai naudojami tokie, kokie yra (v3.features, v4.features_v4) – jų kodas nekeičiamas.
Nauji V5 požymiai: nuomos įsipareigojimai, skolų grąžinimai per 12 mėn., pelno augimas, pinigų konversija,
veiklos pelningumo pastovumas. Visi – iš SEC companyfacts, tik ataskaitos, pateiktos ≤ t (v3.features.known / at_end).
"""
import numpy as np

from v3 import features as FT
from v3 import xbrl as XB

V5_INSTANT = {"lease_liab": ["OperatingLeaseLiability"],
              "debt_due_12m": ["LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"]}


def extend_xbrl():
    XB.INSTANT.update(V5_INSTANT)


def extra5(s, t, row):
    """Nauji požymiai vienai (įmonė, data). row – V3/V4 eilutė (debt, cash, assets nėra – imami iš faktų)."""
    T, Q, I = s["ttm"], s["q"], s["inst"]
    out = {"ni_g": np.nan, "cash_conv": np.nan, "op_consistency": np.nan, "lease_to_assets": np.nan, "debt_due12_to_cash": np.nan,
           "no_debt": np.nan}
    rev = FT.known(T.get("rev"), t)
    assets = FT.known(I.get("assets"), t)
    if rev:
        re = rev[0]
        ni, ni1 = FT.at_end(T.get("ni"), re, t, 5), FT.at_end(T.get("ni"), FT._yago(re), t)
        if ni is not None and ni1 is not None and ni > 0 and ni1 > 0:
            out["ni_g"] = ni / ni1 - 1                      # tik kai abu teigiami – kitaip neprasminga
        cfo = FT.at_end(T.get("cfo"), re, t, 5)
        if cfo is not None and ni is not None and ni > 0:
            out["cash_conv"] = cfo / ni
    ts = FT._iso(t)
    qs = sorted(x for x in (Q.get("opinc") or []) if x[2] <= ts and x[0] <= ts)[-8:]
    if len(qs) >= 4:
        out["op_consistency"] = float(np.mean([x[1] > 0 for x in qs]))
    lease = FT.known(I.get("lease_liab"), t, 500)
    if lease and assets and assets[1] > 0:
        out["lease_to_assets"] = lease[1] / assets[1]
    due = FT.known(I.get("debt_due_12m"), t, 500)
    cash = row.get("cash")
    debt = row.get("debt")
    if debt is not None and debt == debt:
        out["no_debt"] = float(debt <= 0)
    if due and cash is not None and cash == cash:
        out["debt_due12_to_cash"] = min(50.0, due[1] / cash) if cash > 0 else 50.0
    return out


CLIP5 = {"ni_g": (-1, 5), "cash_conv": (-5, 5), "op_consistency": (0, 1), "lease_to_assets": (0, 2), "debt_due12_to_cash": (0, 50)}

PIT_FIN = "SEC companyfacts: tik reikšmės su filed ≤ t ir laikotarpio pabaiga ≤ t (anksčiausiai pateikta versija; vėlesni pataisymai nenaudojami)"
PIT_PX = "Yahoo mėnesinės kainos iki t mėnesio pabaigos; kapitalizacija = t kaina × iki t pateiktas akcijų skaičius"
PIT_8K = "EDGAR 8-K: tik pranešimai su pateikimo data ≤ t (ne įvykio data)"
PIT_FSN = "SEC FS&Notes: ataskaitos, pateiktos ≤ t ir ne seniau kaip 550 d."
MISS = "Trūksta → NaN (+ trūkumo žymė). HGB – NaN natūraliai; logit – mokymo aibės mediana + žymė. Niekada 0."

REG = {}


def reg(name, group, definition, formula, source, avail, missing=MISS, kind="fund"):
    REG[name] = {"group": group, "definition": definition, "formula": formula, "source": source, "availability": avail,
                 "missing_policy": missing, "kind": kind}


# --- augimas
reg("rev_g", "augimas", "Pajamų augimas per metus", "TTM pajamos / TTM pajamos prieš 4 ketv. − 1", "companyfacts (Revenues ir kt.)", PIT_FIN)
reg("g0", "augimas", "Paskutinio ketvirčio metinis augimas", "Q pajamos / tas pats ketv. pernai − 1", "companyfacts", PIT_FIN)
reg("g1", "augimas", "Ankstesnio ketvirčio metinis augimas", "Q−1 pajamos / pernai − 1", "companyfacts", PIT_FIN)
reg("accel", "augimas", "Augimo akceleracija", "kiek ketvirčių iš eilės metinis augimas didėjo > 1 p. p.", "companyfacts", PIT_FIN,
    "V3 skaičiuoja 0, kai trūksta duomenų; V5 tokiu atveju (nėra g0 ar g1) nustato NaN")
reg("rev_cagr2", "augimas", "Pajamų CAGR 2 m.", "(TTM / TTM prieš 2 m.)^(1/2) − 1", "companyfacts", PIT_FIN)
reg("rev_cagr3", "augimas", "Pajamų CAGR 3 m.", "(TTM / TTM prieš 3 m.)^(1/3) − 1", "companyfacts", PIT_FIN)
reg("gp_g", "augimas", "Bendrojo pelno augimas", "TTM GP / pernai − 1", "companyfacts", PIT_FIN)
reg("ebitda_g", "augimas", "EBITDA augimas", "TTM EBITDA pokytis / |pernai|", "companyfacts", PIT_FIN)
reg("ni_g", "augimas", "Grynojo pelno augimas (tik kai abu teigiami)", "TTM NI / pernai − 1, jei abu > 0", "companyfacts", PIT_FIN)
reg("fcf_margin_chg", "augimas", "FCF maržos pokytis", "FCF/pajamos − pernai", "companyfacts", PIT_FIN)
reg("rev_consistency", "augimas", "Augimo pastovumas", "dalis iš ≤ 8 ketv. su teigiamu metiniu augimu", "companyfacts", PIT_FIN)
reg("asset_g", "augimas", "Turto augimas", "turtas / pernai − 1", "companyfacts", PIT_FIN)
reg("rnd_g", "augimas", "R&D išlaidų augimas", "TTM R&D / pernai − 1", "companyfacts", PIT_FIN)
# --- kokybė
reg("gm_up", "kokybė", "Marža didėja 3 ketv. iš eilės", "1/0", "companyfacts", PIT_FIN,
    "V3 skaičiuoja 0, kai trūksta duomenų; V5 nustato NaN, kai < 4 ketv. maržų (gm_stab NaN)")
for n, d, f in (("gm", "Bendroji marža", "TTM GP / TTM pajamos"),
                ("gm_stab", "Maržos svyravimas", "ketvirtinių maržų std."), ("opmargin_chg", "Veiklos maržos pokytis", "op. marža − pernai"),
                ("ebitda_margin_chg", "EBITDA maržos pokytis", "EBITDA marža − pernai"), ("roa", "ROA", "TTM NI / turtas"),
                ("roic", "ROIC (kai apskaičiuojamas)", "TTM veiklos pelnas po mok. / investuotas kapitalas"),
                ("asset_turn", "Turto apyvarta", "TTM pajamos / turtas"), ("cfo_pos_share", "Teigiamo CFO dalis", "dalis iš ≤ 8 ketv. su CFO > 0"),
                ("fcf_margin", "FCF marža", "(TTM CFO − capex) / TTM pajamos"), ("fcf_conv", "FCF konversija", "FCF / EBITDA"),
                ("cash_conv", "Pinigų konversija", "TTM CFO / TTM NI (tik NI > 0)"),
                ("op_consistency", "Veiklos pelningumo pastovumas", "dalis iš ≤ 8 ketv. su veiklos pelnu > 0"),
                ("rnd_int", "R&D intensyvumas", "TTM R&D / pajamos")):
    reg(n, "kokybė", d, f, "companyfacts", PIT_FIN)
# --- finansinė sveikata
for n, d, f in (("cash_runway_y", "Pinigų atsarga (m.)", "(grynieji + trump. investicijos) / metinis deginimas; 10, jei FCF ≥ 0"),
                ("current_ratio", "Einamasis koeficientas", "trump. turtas / trump. įsipareigojimai"),
                ("quick_ratio", "Greitasis koeficientas", "(trump. turtas − atsargos) / trump. įsipareigojimai"),
                ("current_ratio_chg", "Einamojo koef. pokytis", "dabar − pernai"), ("netdebt_ebitda", "Grynoji skola / EBITDA", "(skola − grynieji) / TTM EBITDA"),
                ("debt_equity", "Skola / nuosavas kapitalas (kai > 0)", "skola / nuosavas kapitalas"), ("neg_equity", "Neigiamas kapitalas", "1, jei ≤ 0"),
                ("liab_assets", "Įsipareigojimai / turtas", "Liabilities / Assets"), ("int_cov", "Palūkanų padengimas", "TTM veiklos pelnas / palūkanos"),
                ("debt_g", "Skolos augimas", "skola / pernai − 1"), ("burn_to_cash", "Deginimas / grynieji", "−FCF / grynieji (0, jei FCF ≥ 0)"),
                ("debt_due12_to_cash", "Skolų grąžinimai per 12 mėn. / grynieji", "LongTermDebtMaturities…NextTwelveMonths / grynieji"),
                ("no_debt", "Nėra skolos", "1, jei žinoma skola ≤ 0 (paaiškina, kodėl nėra grąžinimo grafiko)"),
                ("lease_to_assets", "Nuomos įsipareigojimai / turtas", "OperatingLeaseLiability / turtas (nuo 2019 m. ASC 842)")):
    reg(n, "sveikata", d, f, "companyfacts", PIT_FIN)
# --- praskiedimas
for n, d, f in (("dilution", "Akcijų skaičiaus augimas", "akcijos / pernai − 1"), ("sbc_rev", "Akcijų kompensacijos / pajamos", "TTM SBC / pajamos"),
                ("eq_issue_assets", "Akcijų išleidimas / turtas", "TTM įplaukos iš akcijų / turtas")):
    reg(n, "praskiedimas", d, f, "companyfacts", PIT_FIN)
reg("acq_int", "praskiedimas", "Įsigijimų intensyvumas (organinio augimo atskyrimui)", "TTM įsigijimų išlaidos / pajamos", "companyfacts", PIT_FIN,
    "V4 nustato 0, kai žyma buvo, bet laikotarpio reikšmės nėra – todėl V5 modeliuose NENAUDOJAMA (tik aprašymui)", kind="info")
# --- koncentracija
for n, d, f in (("conc_rev_top1", "Didžiausio kliento dalis pajamose", "max(kliento %), pajamų etalonas, klientų tipas"),
                ("conc_rev_n10", "Klientų ≥ 10 % pajamų skaičius", "kiek įvardintų klientų ≥ 10 %"),
                ("conc_rev_named_sum", "Įvardintų klientų suma", "Σ įvardintų klientų %, ≤ 100 %"),
                ("conc_rev_unnamed", "Neįvardinta (suminė) koncentracija", "max(% be kliento nario)"),
                ("conc_ar_top1", "Didžiausia gautinų sumų koncentracija", "max(%), gautinų sumų etalonas – atskirai nuo pajamų"),
                ("conc_disclosed", "Koncentracija atskleista", "1, jei būsena disclosed"),
                ("conc_no_disclosure", "Ataskaita yra, koncentracijos neatskleista", "1, jei filed_no_disclosure (≠ 0 %)")):
    reg(n, "koncentracija", d, f, "SEC FS&Notes (dimensijos)", PIT_FSN,
        "no_data / filed_no_disclosure → reikšmės NaN, būsena atskiroje žymėje. Niekada 0." if not n.startswith("conc_d") and not n.startswith("conc_no") else "būsenos žymė")
# --- rinka
for n, d, f in (("log_mcap", "Kapitalizacija (log)", "ln(kaina × akcijos)"), ("liq", "Likvidumas", "log10(vid. dienos $ apyvarta per 3 mėn.)"),
                ("ret12", "Grąža 12 mėn.", "adjclose t / t−12 − 1"), ("mom3", "Momentum 3 mėn.", "t / t−3 − 1"), ("mom6", "Momentum 6 mėn.", "t / t−6 − 1"),
                ("rs12", "Santykinė grąža prieš SPY", "ret12 − SPY ret12"), ("rs_sector12", "Santykinė grąža prieš sektoriaus ETF", "ret12 − ETF ret12"),
                ("vol12", "Volatilumas", "mėn. log-grąžų (su dividendais) std × √12"), ("mdd12", "Nuosmukis 12 mėn.", "min(kaina / maks.) − 1"),
                ("dist_low", "Atstumas nuo 12 mėn. žemumos", "kaina / min − 1"), ("ps", "P/S", "kapitalizacija / TTM pajamos"),
                ("ev_sales", "EV / pajamos", "(kapit. + skola − grynieji) / pajamos"), ("ebitda_ev", "EBITDA / EV", "TTM EBITDA / EV"),
                ("fcf_yield", "FCF pajamingumas", "FCF / kapitalizacija"), ("bm", "Buhalterinė / rinkos vertė", "kapitalas / kapitalizacija"),
                ("earn_yield", "Pelno pajamingumas", "TTM NI / kapitalizacija (P/E tik informacijai)"),
                ("ps_hist_pct", "P/S istorinis procentilis", "dabartinis P/S tarp 12 praeities ketv. P/S"), ("eq_issue_mcap", "Akcijų išleidimas / kapit.", "TTM / kapitalizacija")):
    reg(n, "rinka", d, f, "Yahoo + companyfacts", PIT_PX, kind="market")
# --- 8-K
from . import event_features as EF  # noqa: E402

for i, nm in EF.KEY_ITEMS.items():
    reg(f"k8_{nm}_365d", "8-K", f"8-K {i} pranešimų per 365 d.", "pranešimų skaičius (t−365, t]", "EDGAR submissions (items)", PIT_8K,
        "0 – tikras nulis (registrantai privalo teikti 8-K); k8_any_3y atskiria duomenų nebuvimą", kind="event")
for tone in EF.TONE:
    for w in EF.WINDOWS:
        reg(f"k8_{tone}_{w}d", "8-K", f"Tipo euristika „{tone}“ per {w} d.", f"Σ punktų {', '.join(EF.TONE[tone])}", "EDGAR", PIT_8K, "0 – tikras nulis", kind="event")
for i in EF.RECENCY:
    reg(f"k8_days_since_{EF.KEY_ITEMS[i]}", "8-K", f"Dienos nuo paskutinio {i}", "t − paskutinė pateikimo data", "EDGAR", PIT_8K,
        "NaN, jei niekada nebuvo (≠ 0)", kind="event")
reg("k8_agreement_abnormal", "8-K", "Sutarčių (1.01) dažnis prieš savo istoriją", "n(12 mėn.) / (n(ankstesni 36 mėn.)/3 + 1)", "EDGAR", PIT_8K, "0 – tikras nulis", kind="event")
reg("k8_any_3y", "8-K", "Ar buvo bent vienas 8-K per 3 m.", "1/0", "EDGAR", PIT_8K, "–", kind="event")
reg("k8_total_365d", "8-K", "Visi 8-K per 365 d.", "skaičius", "EDGAR", PIT_8K, "0 – tikras nulis", kind="event")

EVENT_MODEL = ([f"k8_{t}_{w}d" for t in EF.TONE for w in EF.WINDOWS] +
               [f"k8_{EF.KEY_ITEMS[i]}_365d" for i in ("1.01", "1.03", "2.04", "3.01", "3.02", "4.01", "4.02", "5.02")] +
               [f"k8_days_since_{EF.KEY_ITEMS[i]}" for i in EF.RECENCY] + ["k8_agreement_abnormal", "k8_total_365d", "k8_any_3y"])
FUND = [n for n, r in REG.items() if r["kind"] == "fund" and not n.startswith("k8_")]
MARKET = [n for n, r in REG.items() if r["kind"] == "market"]
SETS = {
    "fund": FUND + EVENT_MODEL,                 # be kainų ir kapitalizacijos – tinka ir įmonėms be kainų
    "all": FUND + EVENT_MODEL + MARKET,
}


def dictionary_md():
    L = ["# InvestAI V5 – požymių žodynas", "", "Kiekvienam požymiui: apibrėžimas, formulė, šaltinis, prieinamumo (PIT) taisyklė, trūkumo politika. "
         "Modeliuose naudojami rinkiniai: `fund` (be kainų, ir įmonėms be kainų) ir `all` (+ rinkos). 8-K punktai rodo tik įvykio tipą, ne turinį.", ""]
    for g in dict.fromkeys(r["group"] for r in REG.values()):
        L += [f"## {g}", "", "| Požymis | Apibrėžimas | Formulė | Šaltinis | Prieinamumas | Trūkstami duomenys |", "|---|---|---|---|---|---|"]
        for n, r in REG.items():
            if r["group"] == g:
                L.append(f"| `{n}` | {r['definition']} | {r['formula']} | {r['source']} | {r['availability']} | {r['missing_policy']} |")
        L.append("")
    return "\n".join(L)
