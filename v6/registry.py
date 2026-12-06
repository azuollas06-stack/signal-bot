"""Pilnas V6 požymių registras: esami V5 požymiai (107), 4.3 ketvirtiniai (21) ir V6 nauji.

Kiekvienam: kilmė, grupė, tipas, apibrėžimas, formulė, ekonominis pagrindas, šaltinis ir jo registro ID, PIT taisyklė,
trūkumo politika, istorinis prieinamumas, apribojimai, šaltinio statusas. Aprėptis, PSI, zondai ir statusas pridedami paleidime.
"""
from v5 import features_v5 as F5
from v5 import quarterly as QF

from . import features_v6 as FV
from . import form4 as F4
from . import fred as FR
from . import nt_filings as NT

PIT_FIN = F5.PIT_FIN
PIT_PX = "Yahoo mėnesinės kainos (adjclose / close / volume) tik mėnesiams ≤ t; kapitalizacija – t kaina × iki t pateiktas akcijų skaičius"
PIT_F4 = "SEC Form 3/4/5: tik pranešimai su FILING_DATE ≤ t (ne sandorio data)"
PIT_NT = "SEC submissions: tik NT 10-K / NT 10-Q su pateikimo data ≤ t"
PIT_FRED = "ALFRED: reikšmė, kurios vintažas galiojo t (realtime_start ≤ t ≤ realtime_end), stebėjimo data ≤ t − skelbimo vėlavimas"
PIT_XS = "Skerspjūvio procentilis tos pačios datos t ir istorinio sektoriaus (10-K antraštės SIC ≤ t) viduje; tik kainuotos eilutės"
MISS = "Trūksta → NaN (niekada 0)"

RATIONALE = {
    "augimas": "Pajamų ir pelno augimo dinamika – pagrindinis Hidden Gems signalas (A šeima).",
    "kokybė": "Pelningumas, pinigų konversija ir pastovumas – verslo kokybė (B šeima).",
    "sveikata": "Likvidumas ir skola – finansavimo poreikio ir praskiedimo rizika.",
    "praskiedimas": "Akcininko dalies mažėjimas; augimas, finansuotas akcijomis, mažiau vertingas.",
    "koncentracija": "Priklausomybė nuo kelių klientų – pajamų trapumas.",
    "rinka": "Kainos, vertinimas, momentum ir rizika – tik grąžos ir rizikos tikslams (C šeima).",
    "8-K": "Reikšmingi įvykiai (sutartys, bankrotas, išbraukimas, auditoriaus keitimas, pataisymai).",
    "ketvirtiniai": "Naujausio ketvirčio duomenys – greitesnis augimo ir maržų pokyčių signalas.",
    "insider": "Vadovų ir direktorių atviros rinkos sandoriai – vidinės informacijos signalas (Lakonishok & Lee 2001; Cohen, Malloy, Pomorski 2012).",
    "makro": "Rinkos režimas (palūkanos, kreivės nuolydis, nedarbas) – tik sąveikoms C šeimoje.",
}

NEW = {
    # požymis: (grupė, tipas, apibrėžimas, formulė, pagrindas, šaltinis, prieinamumas, apribojimai)
    "gp_assets": ("kokybė", "fund", "Bendrasis pelningumas", "TTM GP / vid.(turtas_t, turtas_t−1)", "Novy-Marx (2013) bendrojo pelningumo premija",
                  "companyfacts GrossProfit (arba pajamos − savikaina), Assets", "2009+", "Daug paslaugų įmonių nežymi GP"),
    "accruals": ("kokybė", "fund", "Kaupimai", "(TTM NI − TTM CFO) / vid. turtas", "Sloan (1996): dideli kaupimai – silpnesnė pelno kokybė",
                 "companyfacts NetIncomeLoss, NetCashProvidedByUsedInOperatingActivities, Assets", "2009+", "Įsigijimai iškreipia"),
    "roic_proxy": ("kokybė", "fund", "ROIC proxy (prieš mokesčius)", "veiklos pelnas / vid.(IC_t, IC_t−1); IC = kapitalas + ilgalaikė skola + "
                   "trumpalaikė skola − pinigai (DM formulė, v6.formulas)", "Kapitalo grąža – kokybės branduolys",
                   "companyfacts OperatingIncomeLoss, StockholdersEquity, LongTermDebt(Noncurrent), LongTermDebtCurrent/DebtCurrent, Cash",
                   "2009+", "Prieš mokesčius; IC ≤ 0 → NaN; LongTermDebt gali jau apimti einamąją dalį (dvigubas skaičiavimas); bankams netaikoma"),
    "roe": ("kokybė", "fund", "Nuosavo kapitalo grąža", "TTM NI / vid. kapitalas (abu > 0)", "Klasikinis pelningumas", "companyfacts", "2009+",
            "Neigiamas kapitalas → NaN"),
    "op_margin": ("kokybė", "fund", "Veiklos marža (DM formulė)", "TTM veiklos pelnas / TTM pajamos", "Pelningumo lygis", "companyfacts", "2009+",
                  "Vardiklis ≤ 0 → NaN"),
    "margin_stab_5y": ("kokybė", "fund", "Veiklos maržos pastovumas 5 m.", "SD(5 metinių veiklos maržų)", "Pastovumas – konkurencinio pranašumo ženklas",
                       "companyfacts", "Reikia 5 m. istorijos (2014+)", "Jaunos įmonės – NaN (koduoja istorijos ilgį)"),
    "incremental_margin": ("kokybė", "fund", "Prieauginė marža", "Δ veiklos pelnas / Δ pajamos (tik kai pajamų augimas > 5 %)",
                           "Veiklos svertas, mastelio ekonomija", "companyfacts", "2009+", "Nestabilus esant mažam Δ"),
    "capex_to_dep": ("kokybė", "fund", "Investicijos / nusidėvėjimas", "TTM capex / TTM D&A (D&A > 0)", "Reinvestavimas prieš palaikymą",
                     "companyfacts", "2009+", "D&A žymos skiriasi"),
    "fcf_minus_sbc_margin": ("kokybė", "fund", "(FCF − SBC) / pajamos", "((CFO − capex) − SBC) / pajamos (DM formulės)", "SBC – tikra išlaida",
                             "companyfacts", "2009+", "SBC žymų aprėptis"),
    "dso_chg": ("kokybė", "fund", "Gautinų sumų dienų pokytis", "(AR/pajamos − AR_1/pajamos_1) × 365", "Ankstyvas pajamų kokybės įspėjimas",
                "companyfacts AccountsReceivableNetCurrent", "2009+", "Ne visos įmonės žymi"),
    "dio_chg": ("kokybė", "fund", "Atsargų dienų pokytis", "(atsargos/savikaina − atsargos_1/savikaina_1) × 365", "Atsargų kaupimas – paklausos silpnėjimas",
                "companyfacts InventoryNet, CostOfRevenue", "2009+", "Paslaugų įmonės neturi atsargų"),
    "deferred_rev_g": ("augimas", "fund", "Atidėtųjų pajamų augimas", "atidėtosios pajamos_t / _t−1 − 1", "Ateities pajamų rodiklis (prenumeratos)",
                       "companyfacts ContractWithCustomerLiability / DeferredRevenue(Current)", "2009+; ASC 606 pakeitė žymas 2018", "Struktūrinis lūžis 2018"),
    "rpo_to_rev": ("augimas", "fund", "Likę įsipareigojimai / pajamos", "RPO / TTM pajamos", "Užsakymų portfelis",
                   "companyfacts RevenueRemainingPerformanceObligation", "Tik nuo 2018 (ASC 606)", "Neprieinama 2012–2017"),
    "rev_per_share_g": ("augimas", "fund", "Pajamų vienai akcijai augimas", "(pajamos/akcijos) / (pajamos_1/akcijos_1) − 1",
                        "Augimas be praskiedimo", "companyfacts + dei EntityCommonStockSharesOutstanding", "2009+",
                        "Akcijų skaičiaus data – viršelio, ne laikotarpio"),
    "gp_per_share_g": ("augimas", "fund", "GP vienai akcijai augimas", "(GP/akcijos) / (GP_1/akcijos_1) − 1", "Kokybiškas augimas be praskiedimo",
                       "companyfacts", "2009+", "GP aprėptis"),
    "rule_of_40": ("augimas", "fund", "Augimas + FCF marža", "rev_g + fcf_margin (DM formulė)", "Augimo ir pelningumo kompromisas",
                   "companyfacts", "2009+", "Netinka cikliniams sektoriams"),
    "organic_g_proxy": ("augimas", "fund", "Organinio augimo proxy", "rev_g − TTM įsigijimai / pajamos_1", "Atskirti pirktą augimą",
                        "companyfacts PaymentsToAcquireBusinesses…", "2009+", "Grubus; įsigijimai akcijomis neįtraukti; be žymos → NaN (ne 0)"),
    "rev_cagr5": ("augimas", "fund", "Pajamų CAGR 5 m.", "(TTM / TTM prieš 5 m.)^(1/5) − 1", "Ilgalaikis augimas", "companyfacts",
                  "Reikia 5 m. (2014+)", "Koduoja istorijos ilgį"),
    "fcf_positive": ("sveikata", "fund", "FCF ≥ 0", "1, jei TTM CFO − capex ≥ 0; 0, jei < 0", "Atskiria „nedegina“ nuo „degina“ (V3 cash_runway_y = 10 jas maišė)",
                     "companyfacts", "2009+", "–"),
    "runway_burn_y": ("sveikata", "fund", "Pinigų rezervas (tik deginančioms)", "(pinigai + tos pačios datos trump. investicijos) / −FCF; tik kai FCF < 0",
                      "Finansavimo poreikis → praskiedimas", "companyfacts", "2009+", "NaN reiškia „netaikoma“, kai fcf_positive = 1"),
    "log_public_float": ("dydis", "fund", "Viešoji akcijų dalis (log)", "ln(EntityPublicFloat, žinoma ≤ t, ≤ 600 d.)",
                         "Vienodas dydžio matas įmonėms su kainomis ir be (4.4: mišrus matas koduoja grupę)", "dei EntityPublicFloat", "2009+",
                         "Matuojama II ketv. pabaigai; iki 600 d. senumo"),
    "n_quarters_hist": ("istorija", "fund", "Matomų ketvirčių skaičius", "ketvirtinių pajamų laikotarpių, pateiktų ≤ t, skaičius",
                        "Istorijos ilgio kontrolė (4.4: istorijos ilgis koduoja išlikimą)", "companyfacts", "2009+", "Tiesiogiai koduoja istorijos ilgį – tik kontrolei"),
    "ev_ebit": ("rinka", "market", "EV / EBIT", "(kapit. + skola + trump. skola − pinigai) / TTM veiklos pelnas (> 0)", "Vertinimas be kapitalo struktūros iškraipymo",
                "Yahoo + companyfacts", "Su kainomis", "Licencija: kainos tik vidiniams tyrimams (D2)"),
    "fcf_yield_3y": ("rinka", "market", "Normalizuotas FCF pajamingumas", "vid.(3 metų FCF) / kapitalizacija (visi 3)", "Mažiau vienų metų triukšmo",
                     "Yahoo + companyfacts", "Su kainomis, 2012+", "Koduoja istorijos ilgį"),
    "sh_return_yield": ("rinka", "market", "Akcininkams grąžinta / kapit.", "(dividendai + supirkimai) / kapitalizacija (DM shareholder_returns)",
                        "Kapitalo grąžinimas", "companyfacts PaymentsOfDividends…, PaymentsForRepurchaseOfCommonStock", "Su kainomis",
                        "Reikia abiejų žymų – kitaip NaN"),
    "ps_own_hist20": ("rinka", "market", "P/S procentilis savo 20 ketv. istorijoje", "dalis praeities ketv. P/S < dabartinis (≥ 6 taškai)",
                      "Pigumas savo istorijos atžvilgiu", "Yahoo + companyfacts", "Su kainomis", "Koduoja istorijos ilgį"),
    "idio_vol36": ("rinka", "market", "Idiosinkratinis volatilumas 36 mėn.", "SD(r − β·r_SPY) × √12, ≥ 24 mėn.", "IVOL anomalija; nuostolio rizika",
                   "Yahoo", "Su kainomis", "Reikia 24+ mėn."),
    "beta36": ("rinka", "market", "Beta 36 mėn.", "cov(r, r_SPY) / var(r_SPY)", "Sisteminė rizika", "Yahoo", "Su kainomis", "Triukšminga mažoms"),
    "downside_beta36": ("rinka", "market", "Neigiama beta", "beta tik mėnesiais su r_SPY < 0 (≥ 8)", "Nuostolio rizika krentant rinkai", "Yahoo",
                        "Su kainomis", "Mažai stebėjimų"),
    "mdd36": ("rinka", "market", "Maks. nuosmukis 36 mėn.", "min(kaina / maks. − 1) per 36 mėn.", "Rizikos istorija", "Yahoo", "Su kainomis", "–"),
    "mom_12_1": ("rinka", "market", "Momentum 12–1", "adj_{t−1} / adj_{t−12} − 1", "Standartinis momentum be trumpalaikio atšokimo", "Yahoo",
                 "Su kainomis", "Pakeistų ret12 (dubliuojasi)"),
    "mom_6_12": ("rinka", "market", "Momentum 6–12", "adj_{t−6} / adj_{t−12} − 1", "Nepersidengiantis langas", "Yahoo", "Su kainomis", "–"),
    "mom_3_6": ("rinka", "market", "Momentum 3–6", "adj_{t−3} / adj_{t−6} − 1", "Nepersidengiantis langas", "Yahoo", "Su kainomis", "–"),
    "amihud12": ("rinka", "market", "Amihud nelikvidumas (mėn. apytikslis)", "vid.(|r_m| / (close_m × volume_m)) × 10⁶ per 12 mėn.",
                 "Nelikvidumo premija ir kaštai", "Yahoo mėnesinė apyvarta", "Su kainomis", "Mėnesinis, ne dienos – apytikslis"),
    "ev_ebit_sector_pct": ("rinka", "market", "EV/EBIT sektoriaus procentilis", "rang(ev_ebit) / n datos ir istorinio sektoriaus viduje",
                           "Santykinis pigumas", "Skerspjūvis", "Su kainomis", "Sektorius – 10-K antraštės SIC"),
    "fcf_yield_sector_pct": ("rinka", "market", "FCF pajamingumo sektoriaus procentilis", "rang(fcf_yield_3y) sektoriuje", "Santykinis pigumas",
                             "Skerspjūvis", "Su kainomis", "–"),
    "growth_x_profitable": ("sąveika", "fund", "Augimas × pelningumas", "rev_g × 1(fcf_margin > 0)", "Pelningas augimas tvaresnis",
                            "Iš esamų", "2009+", "Medžiai sąveikas randa patys – tik logit"),
    "ev_sales_growth_adj": ("sąveika", "market", "EV/S pakoreguotas augimui", "ev_sales / (1 + rev_g), rev_g > −0,9", "Brangumas augimo atžvilgiu",
                            "Iš esamų", "Su kainomis", "–"),
    "burn_x_low_runway": ("sąveika", "fund", "Deginimas × trumpas rezervas", "burn_to_cash × 1(runway_burn_y < 1,5); 0, kai fcf_positive = 1",
                          "Finansavimo poreikis → praskiedimas", "Iš esamų", "2009+", "–"),
    "accruals_x_growth": ("sąveika", "fund", "Kaupimai × augimas", "accruals × rev_g", "Agresyvi apskaita augančiose įmonėse", "Iš esamų", "2009+", "–"),
    "nt_10k_365d": ("8-K", "event", "NT 10-K per 365 d.", "NT 10-K pranešimų skaičius (t−365, t]", "Apskaitos ar finansavimo problemos",
                    "SEC submissions", "2001+", "NaN, jei įmonės nėra submissions; 0 – tikras nulis"),
    "nt_any_365d": ("8-K", "event", "NT 10-K/10-Q per 365 d.", "NT 10-* pranešimų skaičius", "Kaip aukščiau", "SEC submissions", "2001+", "–"),
}
F4_DEFS = {
    "f4_buyers_12m": ("Skirtingų pirkusių vadovų / direktorių sk. per 12 mėn.", "nunique(owner | P)"),
    "f4_sellers_12m": ("Skirtingų pardavusių sk.", "nunique(owner | S)"),
    "f4_buy_n_12m": ("Pirkimo sandorių sk.", "count(P)"),
    "f4_sell_n_12m": ("Pardavimo sandorių sk.", "count(S)"),
    "f4_net_n_12m": ("Grynasis sandorių sk.", "count(P) − count(S)"),
    "f4_net_value_pf_12m": ("Grynoji vertė / public float", "(Σ P $ − Σ S $) / EntityPublicFloat"),
    "f4_any_buy_6m": ("Bent vienas pirkimas per 6 mėn.", "1/0"),
    "f4_filings_12m": ("Form 3/4/5 pranešimų sk. per 12 mėn.", "count(pranešimai)"),
}
FRED_DEFS = {
    "macro_rate10": ("10 m. iždo pajamingumas", "DGS10 (H.15), PIT pagal ALFRED", "DGS10"),
    "macro_rate3m": ("3 mėn. iždo pajamingumas", "DGS3MO (H.15)", "DGS3MO"),
    "macro_term_spread": ("Kreivės nuolydis", "DGS10 − DGS3MO", "DGS10,DGS3MO"),
    "macro_unrate": ("Nedarbo lygis", "UNRATE (BLS), vintažas ≤ t", "UNRATE"),
    "macro_unrate_chg12": ("Nedarbo pokytis per 12 mėn.", "UNRATE_t − UNRATE_{t−12} (tas pats vintažas)", "UNRATE"),
}


def build():
    reg = {}
    used = set(F5.SETS["all"])
    for n, r in F5.REG.items():
        kind = {"fund": "fund", "market": "market", "event": "event", "info": "fund"}[r["kind"]]
        prior = None
        if n == "acq_int":
            prior = "V4 pildė 0 – V5 modeliuose nenaudota"
        elif n.startswith("k8_") and n not in used:
            prior = "V5: ne EVENT_MODEL (suvestinė / dubliuojanti)"
        reg[n] = {"origin": "v5", "group": r["group"], "kind": kind, "definition": r["definition"], "formula": r["formula"],
                  "rationale": RATIONALE.get(r["group"], ""), "source": r["source"],
                  "source_id": "yahoo_prices+sec_companyfacts" if kind == "market" else "sec_submissions" if kind == "event" else
                  "sec_fsn" if r["group"] == "koncentracija" else "sec_companyfacts",
                  "pit_rule": r["availability"], "missing_policy": r["missing_policy"], "history": "2012–2021 kūrimo kohortos",
                  "limitations": "", "source_status": "approved_internal", "prior_exclusion": prior}
    for n in QF.FEATURES:
        d, f = QF.DEFS[n]
        reg[n] = {"origin": "v5_stage43_quarterly", "group": "ketvirtiniai", "kind": "quarterly", "definition": d, "formula": f,
                  "rationale": RATIONALE["ketvirtiniai"], "source": "companyfacts (ketvirčiai)", "source_id": "sec_companyfacts",
                  "pit_rule": "filed ≤ t ir pabaiga ≤ t; naujausias ketvirtis ≤ 200 d.", "missing_policy": MISS, "history": "2010+",
                  "limitations": "Absoliučios USD reikšmės (q_rev, ttm_*) koduoja dydį", "source_status": "approved_internal", "prior_exclusion": None}
    for n, (grp, kind, d, f, why, src, hist, lim) in NEW.items():
        sid = ("yahoo_prices+sec_companyfacts" if kind == "market" else "sec_submissions" if n.startswith("nt_") else "sec_companyfacts")
        reg[n] = {"origin": "v6", "group": grp, "kind": kind, "definition": d, "formula": f, "rationale": why, "source": src, "source_id": sid,
                  "pit_rule": PIT_XS if n.endswith("_sector_pct") else PIT_PX if kind == "market" else PIT_NT if n.startswith("nt_") else PIT_FIN,
                  "missing_policy": MISS, "history": hist, "limitations": lim, "source_status": "approved_internal", "prior_exclusion": None}
    for n, (d, f) in F4_DEFS.items():
        reg[n] = {"origin": "v6", "group": "insider", "kind": "insider", "definition": d, "formula": f, "rationale": RATIONALE["insider"],
                  "source": "SEC Insider Transactions Data Sets (Form 3/4/5)", "source_id": "sec_insider_form345", "pit_rule": PIT_F4,
                  "missing_policy": "Iki t nėra nė vieno Form 3/4/5 (nuo 2010 Q1) → NaN; kitaip 0 – tikras nulis", "history": "2010+ (rinkinys nuo 2006)",
                  "limitations": "Tik direktoriai / vadovai, P/S; pataisymų sandoriai neįtraukti", "source_status": "profiling_only",
                  "prior_exclusion": None}
    for n, (d, f, sids) in FRED_DEFS.items():
        reg[n] = {"origin": "v6", "group": "makro", "kind": "macro", "definition": d, "formula": f, "rationale": RATIONALE["makro"],
                  "source": f"FRED/ALFRED {sids}", "source_id": "fred_" + sids.replace(",", "+"), "pit_rule": PIT_FRED,
                  "missing_policy": "Serija be patikrintų teisių arba vintažo ≤ t → NaN", "history": "pagal ALFRED vintažus",
                  "limitations": "Vienodas visoms įmonėms kohortoje (skerspjūvyje konstanta)", "source_status": "profiling_only",
                  "prior_exclusion": None, "cross_sectional_constant": True}
    return reg


ALL_NEW_COMPUTED = FV.FUND_NEW + FV.MARKET_NEW + FV.CROSS_NEW + FV.INTERACTIONS + NT.FEATURES + F4.FEATURES + FR.FEATURES
