"""v2 nustatymai. Visi skaičiai čia – užfiksuoti iš anksto (ne derinti pagal testo rezultatus)."""
import os

SEED = 42
EMBARGO_YEARS = 3                  # tikslas – 3 m. grąža; mokymui tik kohortos, kurių 3 m. langas pasibaigęs
HORIZON_MONTHS = 36
TARGET_MULT = 3.0                  # y = 1, jei bendra grąža (su dividendais) po 36 mėn. ≥ 3×
SNAPSHOT_YEARS = list(range(2012, 2023))     # gruodžio 31 d. pjūviai 2012–2022
CAL_ONLY_YEARS = [2015, 2016]      # OOS prognozės tik kalibracijai (pirmi metai, kuriems įmanomas embargo modelis)
WF_TEST_YEARS = [2017, 2018, 2019, 2020, 2021]   # walk-forward testas (kaip senojoje versijoje)
HOLDOUT_YEAR = 2022                # nepriklausomas galutinis testas (niekur kitur nenaudojamas)
HOLDOUT_TRAIN_MAX = 2019           # pagrindinis variantas: kohortos ≤ 2019 (3 m. rezultatas žinomas 2022-12-31)
HOLDOUT_STRICT_TRAIN_MAX = 2016    # griežtas variantas: kohortos, kurių rezultatas žinomas iki 2019 m. pabaigos
HOLDOUT_ENABLED = os.getenv("V2_HOLDOUT", "0") == "1"

MIN_MCAP = 30e6
MIN_PRICE = 1.0
MIN_TRAIN_POSITIVES = 20
CAL_METHOD = "platt"               # Platt (logistinė) kalibracija – stabilesnė su mažai teigiamų atvejų
BSS_SHOW_PROB = 0.0                # tikimybės rodomos tik jei Brier skill score > 0 visuose testo režimuose
TOP_K = (10, 30)
RANDOM_DRAWS = 2000
BOOTSTRAP = 1000

# Nacionalinės biržos (SEC submissions „exchanges“ reikšmės). OTC – ne biržos listingas.
NATIONAL_EXCHANGES = {"Nasdaq", "NYSE", "NYSE American", "NYSE MKT", "NYSE Arca", "CBOE", "BATS", "Cboe BZX"}

# Ryšys su senąja sistema (palyginimui)
OLD_SPLITS = [([2012, 2013, 2014, 2015, 2016], [2017, 2018]), ([2012, 2013, 2014, 2015, 2016, 2017, 2018], [2019, 2020, 2021])]

WORK = os.getenv("V2_WORK", "v2_work")
OUT = os.getenv("V2_OUT", "v2_out")
SEC_COMPANYFACTS = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
SEC_SUBMISSIONS = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
EXPERIMENT_LOG = "INVESTAI_V2_EXPERIMENT_LOG.json"
HOLDOUT_PROTOCOL = "v2/holdout_protocol.json"

SIC_DIVISIONS = [  # (nuo, iki, pavadinimas)
    (100, 999, "Žemės ūkis"), (1000, 1499, "Kasyba ir energetika"), (1500, 1799, "Statyba"),
    (2000, 3999, "Gamyba"), (4000, 4999, "Transportas, ryšiai, komunalinės"), (5000, 5199, "Didmeninė prekyba"),
    (5200, 5999, "Mažmeninė prekyba"), (6000, 6799, "Finansai ir nekilnojamas turtas"), (7000, 8999, "Paslaugos"),
    (9100, 9999, "Viešasis sektorius / kita"),
]


def sic_division(sic):
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return "Nežinoma"
    if s == 6770:
        return "SPAC / tuščios bendrovės"
    for lo, hi, name in SIC_DIVISIONS:
        if lo <= s <= hi:
            return name
    return "Nežinoma"
