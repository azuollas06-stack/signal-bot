"""InvestAI V4 nustatymai. Viskas, kas lemia rezultatą, yra čia arba preregistration.json (užfiksuota prieš paleidimą)."""
import json
import os

import numpy as np

from v3 import settings as S3

SEED = S3.SEED
WORK = os.getenv("V4_WORK", "work_v4")
OUT = os.getenv("V4_OUT", "out_v4")
PREREG = os.path.join(os.path.dirname(__file__), "preregistration.json")
LOG = "INVESTAI_V4_EXPERIMENT_LOG.json"
SNAP_DIR = os.path.join("prediction_snapshots", "v4")

TARGETS = ("y3x36", "y5x36", "y10x60")
PRIMARY_TARGET = "y3x36"
EMBARGO = dict(S3.TARGET_EMBARGO)
WF_TEST = dict(S3.WF_TEST)
HOLDOUT_YEAR_V2 = S3.HOLDOUT_YEAR_V2
CONFIRM_DATE = "2023-12-31"
CONFIRM_EVAL_AFTER = "2027-01-05"

N_Q = 5
ABS_BINS = [0, 1e8, 3e8, 1e9, 2e9, 1e10, np.inf]
MAX_PLAUSIBLE_MCAP = 6e12   # > 6 trln. $ – akivaizdi duomenų klaida (akcijų skaičiaus vienetai)
ABS_LABELS = ["< 100 mln.", "100–300 mln.", "0,3–1 mlrd.", "1–2 mlrd.", "2–10 mlrd.", "> 10 mlrd."]
WG_PER_Q = 6            # WG_P30: 6 iš kiekvieno kvintilio
TOP_K = (10, 30, 50)
BOOT = 2000
SEVERE_LOSS = 0.2       # r36 ≤ 0,2× – „sunkus nuostolis“
BIZ_GROWTH = 1.25       # verslo tikslas: TTM pajamos po 4 ketv. ≥ 1,25×
LAMBDAS = (0.0, 0.25, 0.5, 1.0)

COSTS = S3.COSTS
LIQ_MIN = S3.LIQ_MIN_DOLLAR_VOL
PRIMARY_MODEL = "hgb"
PRIMARY_LABEL = "sn_hgb_B"
MODELS = ("logit", "rf", "xgb", "lgbm", "cat", "hgb")
SIZE_FEATS = ("log_mcap", "liq")


def prereg():
    with open(PREREG) as fh:
        return json.load(fh)
