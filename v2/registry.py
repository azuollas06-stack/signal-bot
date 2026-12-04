"""Eksperimentų registras: kiekvienas paleidimas – vienas JSON įrašas INVESTAI_V2_EXPERIMENT_LOG.json faile."""
import datetime as dt
import hashlib
import json
import os
import platform
import subprocess

from . import settings as S


def _git(*args):
    try:
        return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def environment():
    try:
        freeze = subprocess.check_output(["pip", "freeze"], stderr=subprocess.DEVNULL).decode().split()
    except Exception:
        freeze = []
    keep = ("numpy", "pandas", "scikit-learn", "scipy", "yfinance", "orjson", "requests", "matplotlib", "joblib", "threadpoolctl")
    return {"python": platform.python_version(), "platform": platform.platform(),
            "packages": {p.split("==")[0]: p.split("==")[1] for p in freeze if "==" in p and p.split("==")[0].lower() in keep},
            "git_sha": os.getenv("GITHUB_SHA") or _git("rev-parse", "HEAD"), "git_branch": os.getenv("GITHUB_REF_NAME") or _git("rev-parse", "--abbrev-ref", "HEAD"),
            "run_id": os.getenv("GITHUB_RUN_ID")}


def model_params():
    import mb_model as MM
    out = {}
    for k, mk in MM._models().items():
        m = mk()
        out[k] = {kk: v for kk, v in sorted(m.get_params().items()) if isinstance(v, (int, float, str, bool, type(None)))}
    return out


def config():
    import mb_model as MM
    c = {"seed": S.SEED, "embargo_years": S.EMBARGO_YEARS, "horizon_months": S.HORIZON_MONTHS, "target_mult": S.TARGET_MULT,
         "snapshot_years": S.SNAPSHOT_YEARS, "cal_only_years": S.CAL_ONLY_YEARS, "wf_test_years": S.WF_TEST_YEARS,
         "holdout_year": S.HOLDOUT_YEAR, "holdout_train_max": S.HOLDOUT_TRAIN_MAX, "holdout_strict_train_max": S.HOLDOUT_STRICT_TRAIN_MAX,
         "min_mcap": S.MIN_MCAP, "min_price": S.MIN_PRICE, "features": MM.FEATS, "clip": MM.CLIP,
         "na_flags": ["fcf_yield", "bm", "rs12", "g0", "rnd_int", "ebitda_g"], "models": model_params(), "calibration": S.CAL_METHOD}
    return c


def config_hash(c=None):
    c = c or config()
    return hashlib.sha256(json.dumps(c, sort_keys=True, default=str).encode()).hexdigest()[:16]


def load_log(path=S.EXPERIMENT_LOG):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return []


def append(entry, path=S.EXPERIMENT_LOG):
    log = load_log(path)
    log.append(entry)
    with open(path, "w") as fh:
        json.dump(log, fh, ensure_ascii=False, indent=1, default=str)
    return len(log)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
