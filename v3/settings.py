"""V3 nustatymai – užfiksuoti iš anksto (prieš skaičiuojant rezultatus)."""
import os

from v2 import settings as S2

SEED = 42
TARGET_EMBARGO = {"y3x36": 3, "y5x36": 3, "y10x60": 5}      # embargo = tikslo horizontas metais
EVAL_YEARS = list(range(2012, 2022))                          # kohortos su vertinamais tikslais (2022 – V2 holdout, NENAUDOJAMA)
WF_TEST = {"y3x36": [2017, 2018, 2019, 2020, 2021], "y5x36": [2017, 2018, 2019, 2020, 2021], "y10x60": [2017, 2018, 2019, 2020]}
HOLDOUT_YEAR_V2 = 2022                                        # apsaugota: jokio V3 mokymo / vertinimo / pasirinkimo
FUTURE_COHORTS = {"2023-12-31": 2020, "2024-12-31": 2021, "2025-12-31": 2022}   # snapshot → mokymo kohortos ≤
MIN_MCAP, MIN_PRICE = S2.MIN_MCAP, S2.MIN_PRICE
MIN_TRAIN_POS = 20
TOP_K = (10, 30)
BOOT = 500
RANDOM_DRAWS = 1000
PRODUCTION_MODEL = "hgb"          # iš anksto: tęstinumas su V2; keičiamas TIK jei kitas modelis atitinka iš anksto užregistruotą taisyklę
# Iš anksto užregistruota „pranašumo“ taisyklė (prieš skaičiavimą):
ADVANTAGE_RULE = ("Modelis turi pranašumą prieš baseline, jei VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; "
                  "(2) P@30 skirtumo bootstrap 95 % PI apatinė riba > 0; (3) P@30 didesnis bent 4 iš 5 testo metų (10x60: 3 iš 4).")
# Sandorių kaštai (prielaida, round-trip) pagal dydį
COSTS = [(0, 300e6, 0.02), (300e6, 2e9, 0.01), (2e9, 1e16, 0.003)]
LIQ_MIN_DOLLAR_VOL = 1e6          # likvidumo filtro variantas: vid. dienos apyvarta ≥ 1 mln. $
WORK = os.getenv("V3_WORK", "v3_work")
OUT = os.getenv("V3_OUT", "v3_out")
LOG = "INVESTAI_V3_EXPERIMENT_LOG.json"
SNAP_DIR = "prediction_snapshots"
ETFS = ["SPY", "IWM", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]


def sector_of_sic(sic):
    return S2.sic_division(sic)


def etf_of_sic(sic):
    """SIC → SPDR sektoriaus ETF (apytikslis susiejimas, dokumentuotas)."""
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return None
    d2 = s // 100
    if 2830 <= s <= 2836 or 3841 <= s <= 3851 or 8000 <= s <= 8099:
        return "XLV"
    if d2 in (35, 36, 38) or 7370 <= s <= 7379:
        return "XLK"
    if d2 == 48:
        return "XLC"
    if d2 == 49:
        return "XLU"
    if d2 in (13, 29) or s == 1311:
        return "XLE"
    if d2 in (10, 12, 14, 26, 28, 32, 33, 34):
        return "XLB"
    if s == 6798:
        return "XLRE"
    if 60 <= d2 <= 67:
        return "XLF"
    if d2 in (20, 21, 54):
        return "XLP"
    if s in (3711, 3714) or 52 <= d2 <= 59 or d2 in (70, 72, 78, 79, 22, 23, 25, 31, 39):
        return "XLY"
    return "XLI"
