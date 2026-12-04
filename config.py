"""Boto nustatymai. Keisk drąsiai."""
import os

# --- Telegram ---------------------------------------------------------------
# Geriausia nustatyti per aplinkos kintamuosius, bet gali įrašyti ir čia tarp kabučių.
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN") or ""
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or ""

# --- Ką sekti ---------------------------------------------------------------
STOCK_WATCHLIST = [
    # Didžiosios technologijos
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AMD", "AVGO", "NFLX",
    # Augančios / populiarios
    "GRAB", "PLTR", "SOFI", "HOOD", "COIN", "MSTR", "RKLB", "NU", "SHOP", "UBER",
    "SNOW", "CRWD", "NET", "DDOG", "ARM", "SMCI", "MU", "INTC", "TSM", "ASML",
    "SE", "MELI", "BABA", "PDD", "JD", "RIVN", "LCID", "NIO", "IONQ", "RGTI",
    "SOUN", "AFRM", "UPST", "ROKU", "DKNG", "ABNB", "DASH", "SPOT", "PYPL", "XYZ",
    "OKLO", "SMR", "ASTS", "HIMS", "CELH", "ENPH", "MARA", "RIOT", "CLSK", "APP",
]
SCAN_SP500 = True           # skenuoti visą S&P 500 + Nasdaq 100 (~550 akcijų)
UNIVERSE_CACHE_FILE = os.getenv("UNIVERSE_CACHE_FILE", "universe_cache.json")
ADD_TRENDING_STOCKS = 30   # papildomai paimti tiek labiausiai Reddit aptarinėjamų akcijų
CRYPTO_TOP_N = 60          # tiek didžiausios apyvartos USDT porų Binance biržoje
CRYPTO_EXTRA = []          # pvz. ["PEPEUSDT"] – visada sekti

# --- Filtrai nuo šiukšlių ---------------------------------------------------
MIN_PRICE_STOCK = 2.0                  # be centinių akcijų
MIN_DOLLAR_VOLUME_STOCK = 5_000_000    # vidutinė dienos apyvarta $
MIN_QUOTE_VOLUME_CRYPTO = 10_000_000   # 24 h apyvarta USDT

# --- Signalų slenksčiai -----------------------------------------------------
REL_VOLUME = 2.5        # apimtis bent ×2.5 nuo 20 d. vidurkio
RET_3D = 0.05           # +5 % per 3 dienas
MENTIONS_RATIO = 3.0    # Reddit paminėjimų ×3 per parą
MIN_MENTIONS = 20       # bent tiek paminėjimų
MIN_SCORE = 5           # minimalus balas signalui (max 10)
RS_MIN = 0.05           # bent +5 % geriau už rinką (SPY/BTC) per 20 d.
CLV_MIN = 0.7           # kaina viršutiniame 30 % dienos intervalo
REGIME_PENALTY = 2      # minus taškai, kai bendra rinka žemiau 50 d. vidurkio
EARNINGS_WARN_DAYS = 7  # įspėti, jei įmonės ataskaita greitai

# --- Rizikos valdymas -------------------------------------------------------
STOP_ATR = 3.0          # stop-loss = kaina − 3 × ATR (patikrinta istoriškai: geriau nei 2)
TARGET_ATR = 6.0        # tikslas  = kaina + 6 × ATR (patikrinta istoriškai: geriau nei 3)
MAX_HOLD_DAYS = 20      # jei per tiek dienų nei tikslas, nei stop – parduodam
RISK_PER_TRADE = 50     # kiek $ sutinki prarasti vienu sandoriu (pozicijos dydžiui)

# --- Įmonių pranešimai (news.py) --------------------------------------------
MY_PORTFOLIO = []                    # tavo turimos akcijos, pvz. ["GRAB", "NVDA"] – apie jas pranešama dažniau
NEWS_MIN_IMPORTANCE_ALL = 3          # visoms įmonėms: tik svarbiausi (3) įvykiai
NEWS_MIN_IMPORTANCE_WATCHLIST = 2    # stebimoms ir tavo akcijoms: ir vidutinės svarbos (2)
NEWS_MIN_MARKET_CAP = 300_000_000    # nepranešti apie mažesnes nei 300 mln. $ įmones (jei ne sąraše)
NEWS_RSS_FEEDS = [
    # GlobeNewswire blokuoja GitHub serverius (403); savame kompiuteryje galima grąžinti
    "https://www.prnewswire.com/rss/news-releases-list.rss",
]
# SEC reikalauja nurodyti savo vardą ir el. paštą, kitaip neatsakys:
SEC_USER_AGENT = os.getenv("SEC_USER_AGENT") or "SignalBot tavo@pastas.lt"
NEWS_STATE_FILE = os.getenv("NEWS_STATE_FILE", "news_state.json")

# Neprivaloma: Claude perskaito pranešimą ir parašo santrauką lietuviškai (console.anthropic.com)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY") or ""
AI_MODEL = "claude-haiku-5-5"
# AI analizės kandidatams per tavo InvestAI AI serverį (be atskiro rakto; 5 stipriausiems kartą per dieną)
AI_THESIS = True
AI_WORKER_URL = "https://investai-ai.azuollas06.workers.dev"

# --- Insiderių pirkimai (insider.py) -------------------------------------------
INSIDER_MIN_VALUE = 100_000          # pranešti apie pirkimus nuo 100 tūkst. $
INSIDER_STATE_FILE = os.getenv("INSIDER_STATE_FILE", "insider_state.json")

# --- Kilimas po ataskaitos (earnings.py) ---------------------------------------
EARN_MIN_SURPRISE = 10               # pelnas viršijo prognozę bent 10 %
EARN_MIN_REACTION = 0.05             # kaina po ataskaitos bent +5 %
EARN_MIN_VOL = 2.0                   # apimtis reakcijos dieną bent ×2
EARN_LOOKBACK_DAYS = 5               # ataskaita ne senesnė nei 5 d.
EARNINGS_CACHE_FILE = os.getenv("EARNINGS_CACHE_FILE", "earnings_cache.json")

# --- Bendra atmintis: naujienos + insideriai stiprina kainų signalus --------------
CATALYST_FILE = os.getenv("CATALYST_FILE", "catalysts.json")
NEWS_BOOST_DAYS = 3                  # gera naujiena per 3 d. → +2 balo (bloga → −2)
INSIDER_BOOST_DAYS = 30              # insiderių pirkimai per 30 d. → +2 (keli insideriai → +3)
RUN_STATE_FILE = os.getenv("RUN_STATE_FILE", "run_state.json")

# --- Aktyvistai ir kriptos listingai ------------------------------------------
ACTIVIST_STATE_FILE = os.getenv("ACTIVIST_STATE_FILE", "activist_state.json")
LISTINGS_STATE_FILE = os.getenv("LISTINGS_STATE_FILE", "listings_state.json")

# --- Treniruočių sąskaita (paper.py) – botas pats „prekiauja“ netikrais pinigais ---
PAPER_ENABLED = True
PAPER_START_CASH = 10_000            # pradiniai virtualūs $
PAPER_MIN_SCORE = 7                  # pirkti tik signalus nuo šio balo (ataskaitos signalai – visada)
RISK_PCT = 0.01                      # rizika vienam sandoriui: 1 % sąskaitos (iki stop-loss)
MAX_POSITION_PCT = 0.20              # viena pozicija ≤ 20 % sąskaitos
MAX_POSITIONS = 6                    # daugiausia atvirų pozicijų
MAX_PER_SECTOR = 2                   # daugiausia pozicijų viename sektoriuje
MAX_CRYPTO_POSITIONS = 3             # daugiausia kriptos pozicijų
DAILY_LOSS_LIMIT = 0.03              # jei per dieną −3 %, naujų sandorių nebeatidaro iki rytojaus
PAPER_STATE_FILE = os.getenv("PAPER_STATE_FILE", "paper_state.json")
SECTOR_CACHE_FILE = os.getenv("SECTOR_CACHE_FILE", "sectors.json")
# Neprivaloma: Alpaca treniruočių sąskaita (alpaca.markets) – akcijų sandoriai siunčiami ir ten
ALPACA_KEY = os.getenv("ALPACA_KEY") or ""
ALPACA_SECRET = os.getenv("ALPACA_SECRET") or ""

# --- Svetainė (investai → Signalai) -----------------------------------------
# Slaptažodis, kuriuo užšifruojami svetainės duomenys. Nustatyk GitHub Secrets kaip SITE_PASSWORD.
SITE_PASSWORD = os.getenv("SITE_PASSWORD") or ""
EXPORT_FILE = "public/signals.enc.json"
EXPORT_STATE_FILE = os.getenv("EXPORT_STATE_FILE", "export_state.json")
FUND_CACHE_FILE = os.getenv("FUND_CACHE_FILE", "fund_cache.json")

# --- Nuolatinis režimas (python run.py --daemon) -----------------------------
NEWS_EVERY_MIN = 5
SCAN_EVERY_MIN = 60

# --- Kita ---------------------------------------------------------------------
ALERT_COOLDOWN_HOURS = 24   # to paties simbolio nekartoti dažniau
STATE_FILE = os.getenv("STATE_FILE", "state.json")
LOG_FILE = os.getenv("LOG_FILE", "signals_log.csv")

# Memecoin radaro įspėjimai (radaras veikia InvestAI serveryje; čia – tik persiuntimas į Telegram)
MEMES_ENABLED = os.getenv("MEMES_ENABLED", "1") == "1"
