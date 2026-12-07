"""V6.4 validacijos pagrindas: embargo = horizontas + 1 m. (savininko sprendimas 2026-12-07), etikečių žinojimo datos,
langų persidengimas, grupavimas bootstrap'ui. Modelių NEMOKO – tik sudaro ir tikrina mokymo / testo aibes.

Konfigūracija: v6/embargo_v64.json (versijuota). V6.3 tikslų failas nekeičiamas – skaitomas tik su SHA patikra.
"""
import hashlib
import json
import os

import numpy as np
import pandas as pd

CONFIG = os.path.join(os.path.dirname(__file__), "embargo_v64.json")
TARGETS_V63 = "out_v6/stage3/targets_v6.csv.gz"
TARGETS_V63_SHA = "c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd"
FEATURE_SET_SHA = "b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c"


class EmbargoViolation(AssertionError):
    pass


def load_config(path=CONFIG):
    c = json.load(open(path))
    for tid, v in c["targets"].items():
        if v["kind"] == "business" and v["embargo_years"] < v["horizon_months"] // 12 + 1:
            raise EmbargoViolation(f"{tid}: embargo {v['embargo_years']} < horizontas + 1")
    return c


def embargo_years(tid, cfg=None):
    return (cfg or load_config())["targets"][tid]["embargo_years"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_targets(path=TARGETS_V63, expected=TARGETS_V63_SHA):
    s = sha256(path)
    if s != expected:
        raise ValueError(f"V6.3 tikslų failo SHA-256 {s} ≠ užšaldyto {expected}")
    return pd.read_csv(path, low_memory=False)


def split(df, tid, test_year, cfg=None):
    """Walk-forward padalijimas vienam testo metui. → (train, test) DataFrame'ai (tik `complete` etiketės).
    Mokymas: kohortos ≤ testo metai − embargo; papildomai pašalinamos (purge) eilutės, kurių etiketė žinoma po testo datos
    arba langas baigiasi po jos. Testas: tik testo metų kohorta."""
    E = embargo_years(tid, cfg)
    test_date = pd.Timestamp(f"{test_year}-12-31")
    lab = df[df[f"{tid}__status"] == "complete"].copy()
    lab = lab[lab[tid].notna()]
    train = lab[lab.year <= test_year - E].copy()
    av = pd.to_datetime(train[f"{tid}__available"], errors="coerce")
    we = pd.to_datetime(train[f"{tid}__window_end"], errors="coerce")
    keep = av.notna() & (av <= test_date) & we.notna() & (we <= test_date)
    purged = int((~keep).sum())
    train = train[keep]
    test = lab[lab.year == test_year].copy()
    train.attrs.update(embargo_years=E, purged=purged, test_date=str(test_date.date()))
    return train, test


def validate_split(train, test, tid):
    """Nepriklausoma patikra: mokymo etiketės žinomos ir langai pasibaigę iki testo datos; testas – vieni metai; jokių NaN etikečių."""
    if not len(test):
        return
    ty = int(test.year.iloc[0])
    if test.year.nunique() != 1:
        raise EmbargoViolation("testo aibė apima kelis metus")
    td = pd.Timestamp(f"{ty}-12-31")
    if len(train):
        if pd.to_datetime(train[f"{tid}__available"]).max() > td:
            raise EmbargoViolation("mokymo etiketė žinoma po testo datos")
        if pd.to_datetime(train[f"{tid}__window_end"]).max() > td:
            raise EmbargoViolation("mokymo etiketės langas persidengia su testo data")
        if int(train.year.max()) > ty - embargo_years(tid):
            raise EmbargoViolation("embargo pažeistas")
    for x in (train, test):
        if x[tid].isna().any() or (x[f"{tid}__status"] != "complete").any():
            raise EmbargoViolation("nepilnos etiketės mokyme / teste")


def walk_forward(df, tid, years=range(2014, 2022), min_pos=20, min_cohorts=2, cfg=None):
    """Visų testo metų padalijimų santrauka (be modelių). Metai be pakankamo mokymo – praleidžiami ir registruojami."""
    out = {}
    for y in years:
        tr, te = split(df, tid, y, cfg)
        validate_split(tr, te, tid)
        ok = len(te) > 0 and (tr[tid] == 1).sum() >= min_pos and tr.year.nunique() >= min_cohorts
        out[int(y)] = {"train_rows": int(len(tr)), "train_pos": int((tr[tid] == 1).sum()), "train_cohorts": sorted(map(int, tr.year.unique())),
                       "purged": tr.attrs["purged"], "test_rows": int(len(te)), "test_pos": int((te[tid] == 1).sum()),
                       "usable": bool(ok), "reason": None if ok else ("nėra testo etikečių" if not len(te) else "per mažai mokymo duomenų")}
    return out


def group_bootstrap(keys, n=2000, seed=0):
    """Klasterinis bootstrap: imami ištisi grupių (pvz., įmonė arba kohortos metai) blokai su grąžinimu.
    keys – grupės raktas kiekvienai eilutei. Grąžina eilučių indeksų masyvų generatorių."""
    keys = pd.Series(keys).reset_index(drop=True)
    groups = {k: np.flatnonzero(keys.values == k) for k in pd.unique(keys)}
    names = list(groups)
    rng = np.random.default_rng(seed)
    for _ in range(n):
        pick = rng.choice(len(names), size=len(names), replace=True)
        yield np.concatenate([groups[names[i]] for i in pick])


def company_overlap(train, test):
    """Informacija: kiek testo įmonių yra ir mokyme (leidžiama walk-forward, nes langai nepersidengia; bootstrap grupuojamas pagal įmonę)."""
    return int(len(set(train.cik) & set(test.cik)))
