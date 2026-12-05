"""InvestAI V5 – 1 etapas: duomenų pagrindas.

  python -m v5.run_stage1                    # auditas (SEC + EODHD, jei yra EODHD_API_KEY)
  EODHD_DOWNLOAD=1 python -m v5.run_stage1   # + pilnas EODHD atsisiuntimas, TIK jei aprėptis ≥ 90 % ir yra DATA_KEY

Nekeičia V2–V4 rezultatų, V3 produkcijos, Telegram. Licencijuoti EODHD duomenys niekada nesaugomi nešifruoti už darbo katalogo ribų.
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import traceback
import zipfile

import numpy as np
import pandas as pd
import requests

import config as C
from v2 import registry as RG2
from v2 import settings as S2
from v2 import sources as SRC
from v2 import universe as UV

from . import eodhd as EO
from . import events_8k as E8
from . import store as ST
from . import xbrl_coverage as XC

T0 = time.time()
WORK = os.getenv("V5_WORK", "work_v5")
OUT = os.getenv("V5_OUT", "out_v5")
YEARS = list(range(2012, 2026))
LOG = "INVESTAI_V5_EXPERIMENT_LOG.json"


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def _sec_get_to_file(url, path):
    try:
        with requests.get(url, headers={"User-Agent": C.SEC_USER_AGENT}, stream=True, timeout=900) as r:
            if r.status_code != 200:
                return None
            with open(path + ".part", "wb") as fh:
                for b in r.iter_content(1 << 20):
                    fh.write(b)
        os.replace(path + ".part", path)
        return path
    except Exception:
        return None


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    today = dt.date.today()
    env = RG2.environment()
    raw = ST.RawStore(os.path.join(WORK, "raw"))
    lin = ST.Lineage()
    res = {"stage": 1, "started": ST.now(), "code_commit": env.get("git_sha"), "status": "running", "guards": []}
    guard = lambda name, ok, detail=None: res["guards"].append({"name": name, "ok": bool(ok), "detail": detail})
    try:
        # ---------------- raw: SEC
        rid = {}
        for key, url, fn in (("companyfacts", S2.SEC_COMPANYFACTS, "companyfacts.zip"), ("submissions", S2.SEC_SUBMISSIONS, "submissions.zip"),
                             ("tickers", "https://www.sec.gov/files/company_tickers_exchange.json", "company_tickers_exchange.json")):
            m = SRC.download(url, os.path.join(WORK, fn))
            rid[key] = raw.register_file("sec_" + key, m["path"], url=url, published_at=m.get("last_modified"), retrieved_at=m["downloaded_at"],
                                         license="SEC EDGAR – vieši duomenys")["id"]
        res["raw_sec"] = {k: raw.man[v]["sha256"][:16] for k, v in rid.items()}
        res["data_version"] = "v5s1-" + hashlib.sha256(json.dumps(res["raw_sec"], sort_keys=True).encode()).hexdigest()[:16]
        log("SEC raw užregistruoti", res["raw_sec"])
        with zipfile.ZipFile(raw.man[rid["companyfacts"]]["path"]) as z:
            cf_ciks = [int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")]
        uni_all = UV.classify_all(raw.man[rid["submissions"]]["path"], cf_ciks, today, S2.NATIONAL_EXCHANGES, log)
        lo = dt.date(YEARS[0], 12, 31)
        uni = {c: i for c, i in uni_all.items() if i["ever_listed"] and any(iv["end"] is None or dt.date.fromisoformat(iv["end"]) > lo for iv in i["intervals"])}
        del uni_all
        log(f"visata: {len(uni)} CIK")
        listed = lambda cik, y: UV.listing_at(uni[cik], dt.date(y, 12, 31))[0]
        # ---------------- XBRL aprėptis + tinkamumas (viešoji dalis ≥ 30 mln. $ metų pabaigoje, PIT)
        cov = XC.scan_zip(raw.man[rid["companyfacts"]]["path"], sorted(uni), YEARS, listed, log=log)
        p_cov = os.path.join(WORK, "processed", "xbrl_coverage.csv.gz")
        os.makedirs(os.path.dirname(p_cov), exist_ok=True)
        ST.write_csv_gz(cov, p_cov, ("cik", "year"))
        lin.record("xbrl_coverage", p_cov, [rid["companyfacts"], rid["submissions"]], "v5.xbrl_coverage.scan_zip",
                   {"years": YEARS, "min_public_float": 30e6, "pf_max_age_days": 600, "deterministic_v1": True}, env.get("git_sha"), len(cov))
        res["xbrl_coverage"] = XC.summarize(cov)
        eligible = cov[["cik", "year", "pf"]]
        log(f"tinkamų įmonės-metų: {len(eligible)}, įmonių {eligible.cik.nunique()}")
        # ---------------- 8-K įvykiai
        ev = E8.parse_zip(raw.man[rid["submissions"]]["path"], sorted(set(eligible.cik)), log)
        p_ev = os.path.join(WORK, "processed", "events_8k.csv.gz")
        ST.write_csv_gz(ev.assign(items=ev["items"].map(",".join), cats=ev.cats.map(",".join)), p_ev, ("cik", "filing_date", "accession"))
        ev_rec = lin.record("events_8k", p_ev, [rid["submissions"]], "v5.events_8k.parse_zip", {"forms": "8-K, 8-K/A", "deterministic_v1": True}, env.get("git_sha"), len(ev))
        res["events_8k"] = E8.coverage(ev, eligible)
        res["events_8k"]["rows"] = int(len(ev))
        res["events_8k"]["processed_sha256"] = ev_rec["sha256"][:16]
        # PIT apsauga: požymiai, apskaičiuoti iš visų įvykių, turi sutapti su apskaičiuotais iš įvykių, nupjautų ties t
        smp = eligible.sample(min(300, len(eligible)), random_state=42).assign(t=lambda d: d.year.astype(str) + "-12-31")
        f_all = E8.features(ev, smp)
        f_cut = pd.concat([E8.features(ev[ev.filing_date <= pd.Timestamp(t)], smp.loc[[i]]) for i, t in zip(smp.index, smp.t)])
        diff = float(np.nanmax(np.abs(f_all.fillna(-1).values - f_cut.loc[f_all.index].fillna(-1).values)))
        guard("8-K požymiai nenaudoja vėliau pateiktų pranešimų (filing_date ≤ t)", diff == 0, {"max_diff": diff, "sample": len(smp)})
        res["events_8k"]["feature_example"] = {k: round(float(v), 3) for k, v in f_all.mean().items()}
        log("8-K – baigta")
        # ---------------- FSN (dimensiniai duomenys) – vienas naujausias rinkinys
        fsn_dir = os.path.join(WORK, "fsn")
        os.makedirs(fsn_dir, exist_ok=True)

        def fsn_get(url):
            path = _sec_get_to_file(url, os.path.join(fsn_dir, url.rsplit("/", 1)[-1]))
            if path:
                raw.register_file("sec_fsn", path, url=url, license="SEC EDGAR – vieši duomenys")
            return path
        res["fsn_dimensional"] = XC.fsn_audit(fsn_get, today, set(eligible[eligible.year == eligible.year.max()].cik), log)
        # ---------------- EODHD
        res["eodhd"] = eodhd_stage(eligible, uni, raw, guard)
        # ---------------- apsaugos
        guard("raw failai nepakeisti (SHA-256)", not raw.verify(), raw.verify())
        for pid in (list(lin.man)):
            raws, missing = lin.trace(pid, raw.man)
            if missing or not raws:
                guard(f"kilmė iki raw: {pid}", False, {"missing": missing})
        guard("visi processed rinkiniai atsekami iki raw", True, len(lin.man))
        # determinizmas: tos pačios įvestys + transformacija + parametrai (deterministinis rašymas) → ta pati SHA-256
        groups = {}
        for r in lin.man.values():
            if (r.get("params") or {}).get("deterministic_v1"):
                groups.setdefault((r["name"], tuple(r["inputs"]), r["transform"], json.dumps({k: v for k, v in r["params"].items()}, sort_keys=True)), set()).add(r["sha256"])
        nondet = [k[0] for k, v in groups.items() if len(v) > 1]
        guard("processed rinkiniai deterministiniai (tos pačios įvestys → ta pati SHA-256)", not nondet, nondet)
        man_text = open(raw.man_path).read() + open(lin.path).read()
        tok = os.getenv("EODHD_API_KEY") or ""
        guard("manifestuose nėra API raktų", (not tok or tok not in man_text) and "api_token=" not in man_text.replace("api_token=***", ""))
        bad_lic = [r["id"] for r in raw.man.values() if (r.get("license") or "").startswith("EODHD") and not r.get("encrypted")]
        guard("licencijuoti EODHD duomenys saugomi tik užšifruoti", not bad_lic, bad_lic[:5])
        res["status"] = "ok" if all(g["ok"] for g in res["guards"]) else "guard_failed"
    except Exception as e:
        res["status"] = "error"
        res["error"] = f"{type(e).__name__}: {e}"
        res["traceback"] = traceback.format_exc()[-3000:]
        log("KLAIDA:", res["error"])
        print(res["traceback"])
    res["finished"] = ST.now()
    with open(os.path.join(OUT, "stage1_results.json"), "w") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    save_log(res)
    from . import report_stage1
    report_stage1.write(res)
    log("baigta:", res["status"])
    return 0 if res["status"] == "ok" else 1


def eodhd_stage(eligible, uni, raw, guard):
    token = os.getenv("EODHD_API_KEY")
    if not token:
        return {"status": "laukiama EODHD_API_KEY (GitHub secret) – auditas nevykdytas"}
    out = {"status": "running"}
    c = EO.Client(token, max_calls=int(os.getenv("EODHD_MAX_CALLS", "60000")))
    active, delisted = EO.symbol_lists(c)
    out["symbol_lists"] = {"active_common": int(len(active)), "delisted_common": int(len(delisted)),
                           "delisted_with_isin": int(delisted.Isin.notna().sum()) if "Isin" in delisted else None}
    idmap = EO.id_mapping(c)
    out["id_mapping"] = {"records": int(len(idmap)), "with_cik": int(idmap.cik_i.notna().sum()) if len(idmap) else 0}
    log(f"EODHD: aktyvių {len(active)}, išbrauktų {len(delisted)}, ID mapping {len(idmap)}")
    need_all = EO.needed_table(eligible, uni, UV.listing_at)
    need_del = need_all[need_all.exited]
    m_del = EO.match(need_del, idmap, active, delisted)
    pc_del, bars = EO.check_prices(c, m_del, log=log)
    out["delisted_before_stitch"] = EO.summarize(m_del, pc_del, "išbrauktos (be sujungimo)")
    st_del, bars_amb = EO.resolve_ambiguous(c, m_del, log=log)
    out["stitch"] = {"rule": "v5/eodhd_stitch_rule.json", "ambiguous": int(len(st_del)), "resolved": int(st_del.stitch_ok.sum()) if len(st_del) else 0,
                     "reasons": st_del[~st_del.stitch_ok].stitch_reason.map(_reason_kind).value_counts().to_dict() if len(st_del) else {}}
    bars.update(bars_amb)
    m_del, pc_del = EO.apply_stitch(m_del, pc_del, st_del)
    out["delisted"] = EO.summarize(m_del, pc_del, "išbrauktos tinkamos įmonės (2012–2025)")
    m_all = EO.match(need_all, idmap, active, delisted)
    out["all_mapping"] = {"companies": int(len(m_all)), "status_counts": m_all.status.value_counts().to_dict()}
    act = m_all[(~m_all.exited) & (m_all.status == "confirmed_cik")]
    smp = act.sample(min(150, len(act)), random_state=42)
    pc_act, bars_act = EO.check_prices(c, smp, log=log)
    out["active_sample"] = EO.summarize(smp, pc_act, "aktyvios (imtis 150)")
    out["yahoo_crosscheck"] = yahoo_crosscheck(smp, bars_act)
    conf_syms = sorted(m_del[m_del.status == "confirmed_cik"].symbol.dropna())
    out["corporate_actions_sample"] = EO.sample_corporate_actions(c, conf_syms)
    # licencijuoti audito duomenys – tik užšifruoti
    key = os.getenv("DATA_KEY")
    if key:
        blob = ST.encrypt_bytes(json.dumps({**bars, **bars_act}).encode(), key)
        raw.put_bytes("eodhd_audit", "monthly_audit.bin", blob, encrypted=True, license="EODHD – asmeniniam naudojimui", url=EO.BASE)
    m_del.drop(columns=["years"]).assign(candidates=m_del.candidates.map(lambda x: ",".join(x))).merge(pc_del, on="cik", how="left") \
        .to_csv(os.path.join(OUT, "eodhd_delisted_matching.csv"), index=False)
    guard("dviprasmiški atitikmenys nelaikomi patvirtintais",
          not ((m_del.status == "confirmed_cik") & (m_del.candidates.map(len) != 1)).any())
    dec = out["delisted"]["decision"]
    out["decision"] = dec
    if dec == "tęsti" and os.getenv("EODHD_DOWNLOAD") == "1":
        if not key:
            out["download"] = {"status": "sustabdyta – nėra DATA_KEY"}
        else:
            ok_del = m_del.merge(pc_del, on="cik")
            chain_syms = {x.split(":")[0] for ch in ok_del[ok_del.status == "confirmed_cik_stitched"].symbol.dropna() for x in ch.split(";")}
            syms = sorted(set(ok_del[(ok_del.status == "confirmed_cik") & (ok_del.ok == True)].symbol) | chain_syms |  # noqa: E712
                          set(m_all[(~m_all.exited) & (m_all.status == "confirmed_cik")].symbol.dropna()))
            parts = []
            pdir = os.path.join(WORK, "eodhd_parts")
            os.makedirs(pdir, exist_ok=True)
            for part, blob, inner in EO.full_download(c, syms, key, log=log):
                rec = raw.put_bytes("eodhd_daily", f"part_{part:03d}.bin", blob, encrypted=True, license="EODHD – asmeniniam naudojimui",
                                    url=EO.BASE, note=f"{inner['files']} failų; plain sha {inner['plain_sha256'][:16]}")
                with open(os.path.join(pdir, f"part_{part:03d}.bin"), "wb") as fh:
                    fh.write(blob)
                parts.append({"part": part, "raw_id": rec["id"], "sha256_encrypted": rec["sha256"], "sha256_plain": inner["plain_sha256"],
                              "files": inner["files"], "symbols": len(inner["symbols"])})
            out["download"] = {"status": "atsisiųsta", "symbols": len(syms), "parts": parts}
    elif dec == "tęsti":
        out["download"] = {"status": "aprėptis pakankama; atsisiuntimas laukia paleidimo su EODHD_DOWNLOAD=1"}
    else:
        out["download"] = {"status": f"neatsisiųsta – sprendimas: {dec}"}
    out["calls_used"] = c.calls
    out["errors"] = c.errors[:20]
    out["status"] = "ok"
    return out


def _reason_kind(r):
    r = str(r or "")
    for k in ("persidengia", "tarpas", "kainos šuolis", "lange nėra kainų", "trūksta metų pabaigos kainų", "istorija baigiasi"):
        if r.startswith(k):
            return k
    return r or "nežinoma"


def yahoo_crosscheck(smp, bars):
    """Aktyvių įmonių imtis: EODHD ir Yahoo mėnesinės grąžos (koreguotos) 2015–2024 – ar sutampa."""
    from v2 import prices as PR
    try:
        y = PR.download_monthly(sorted(smp.symbol.dropna()), log=lambda *a: None)
    except Exception as e:
        return {"status": f"Yahoo nepasiekiamas: {type(e).__name__}"}
    diffs, corrs = [], []
    for s in smp.symbol.dropna():
        b, py = bars.get(s), y.get(s)
        if not b or py is None:
            continue
        e = pd.Series({pd.Timestamp(x["date"]).to_period("M"): x.get("adjusted_close") for x in b}).dropna().astype(float)
        yy = py["adjclose"].copy()
        yy.index = yy.index.to_period("M")
        j = pd.concat([e.pct_change(), yy.pct_change()], axis=1, keys=["e", "y"]).dropna()
        j = j[(j.index >= pd.Period("2015-01", "M")) & (j.index <= pd.Period("2024-12", "M"))]
        if len(j) >= 24:
            diffs.append(float((j.e - j.y).abs().median()))
            corrs.append(float(j.e.corr(j.y)))
    if not diffs:
        return {"status": "nepakanka duomenų"}
    return {"status": "ok", "symbols": len(diffs), "median_abs_monthly_return_diff": round(float(np.median(diffs)), 5),
            "share_corr_ge_0_99": round(float(np.mean([c >= 0.99 for c in corrs])), 4), "min_corr": round(float(np.min(corrs)), 4)}


def save_log(res):
    try:
        L = json.load(open(LOG))
    except FileNotFoundError:
        L = []
    L.append({"run_id": os.getenv("GITHUB_RUN_ID", "local"), "stage": 1, "status": res.get("status"), "data_version": res.get("data_version"),
              "code_commit": res.get("code_commit"), "started": res.get("started"), "finished": res.get("finished"),
              "raw_sec": res.get("raw_sec"), "eodhd_decision": (res.get("eodhd") or {}).get("decision"),
              "eodhd_coverage": ((res.get("eodhd") or {}).get("delisted") or {}).get("coverage"),
              "eodhd_calls": (res.get("eodhd") or {}).get("calls_used"), "guards_failed": [g["name"] for g in res.get("guards", []) if not g["ok"]],
              "error": res.get("error")})
    with open(LOG, "w") as fh:
        json.dump(L, fh, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    sys.exit(main())
