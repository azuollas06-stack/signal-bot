"""Istorinių kainų sistema (v2).

Kiekvienai akcijai atskirai saugoma (mėnesinės, mėnesio paskutinės prekybos dienos uždarymas):
  close     – kaina, pakoreguota TIK akcijų skaidymams (Yahoo „Close“, auto_adjust=False);
  adjclose  – kaina su skaidymais IR dividendais (Yahoo „Adj Close“) – naudojama TIK investicinei grąžai (tikslui);
  div       – dividendai per mėnesį; split – skaidymo koeficientas tą mėnesį; volume – apyvarta.
Faktinė (tuo metu buvusi) kaina = close × visų VĖLESNIŲ skaidymų koeficientų sandauga (mb_score.price_at).
Taip ateities dividendai nebekeičia istorinės kapitalizacijos (senos versijos klaida D3).
Nebaigtas einamasis mėnuo pašalinamas.
"""
import datetime as dt
import hashlib

import pandas as pd


def current_month_start(today=None):
    today = today or dt.date.today()
    return pd.Timestamp(today.year, today.month, 1)


def norm_ticker(t):
    return str(t).upper().replace(".", "-").strip()


def pick_ticker(info, national):
    """Pagrindinis tickeris CIK'ui iš SEC submissions (pirmenybė – nacionalinei biržai). (ticker, kitų klasių sk.)"""
    tk, ex = info.get("tickers") or [], info.get("exchanges") or []
    pairs = [(norm_ticker(t), ex[i] if i < len(ex) else None) for i, t in enumerate(tk) if t]
    nat = [p for p in pairs if p[1] in national]
    pool = nat or [p for p in pairs if p[1] == "OTC"] or pairs
    if not pool:
        return None, 0
    return pool[0][0], max(0, len(nat) - 1)


def download_monthly(tickers, chunk=200, today=None, log=print):
    import yfinance as yf
    cut = current_month_start(today)
    out = {}
    for i in range(0, len(tickers), chunk):
        part = tickers[i:i + chunk]
        try:
            raw = yf.download(part, period="max", interval="1mo", actions=True, auto_adjust=False,
                              group_by="ticker", threads=True, progress=False)
        except Exception as e:
            log("  kainų klaida:", e)
            continue
        for t in part:
            try:
                df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
            except KeyError:
                continue
            if "Close" not in df:
                continue
            df = df.dropna(subset=["Close"])
            df = df[df.index < cut]
            if len(df) < 13:
                continue
            out[t] = pd.DataFrame({
                "close": df["Close"].astype(float),
                "adjclose": (df["Adj Close"] if "Adj Close" in df else pd.Series(float("nan"), index=df.index)).astype(float),
                "div": (df["Dividends"] if "Dividends" in df else pd.Series(0.0, index=df.index)).fillna(0).astype(float),
                "split": (df["Stock Splits"] if "Stock Splits" in df else pd.Series(0.0, index=df.index)).fillna(0).astype(float),
                "volume": (df["Volume"] if "Volume" in df else pd.Series(float("nan"), index=df.index)).astype(float),
            })
        log(f"  kainos: {min(i + chunk, len(tickers))}/{len(tickers)}")
    return out


def as_traded(px, t):
    """Faktinė kaina data t (close × vėlesni skaidymai) – kaip mb_score.price_at."""
    idx = px.index.searchsorted(pd.Timestamp(t), side="right") - 1
    if idx < 0:
        return None
    f = 1.0
    for s in px["split"].iloc[idx + 1:]:
        if s > 0:
            f *= s
    return float(px["close"].iloc[idx]) * f


def panel_hash(prices):
    h = hashlib.sha256()
    for t in sorted(prices):
        df = prices[t]
        h.update(t.encode())
        h.update(df[["close", "adjclose", "div", "split"]].round(6).to_csv().encode())
    return h.hexdigest()[:16]


def forward(px, t, months, col="adjclose"):
    """(grąža po N mėn., maks. grąža per laikotarpį, pabaigos mėnuo) – iš adjclose (su dividendais). None, jei langas nepilnas."""
    i = px.index.searchsorted(pd.Timestamp(t), side="right") - 1
    if i < 0:
        return None, None, None
    end_target = (pd.Timestamp(t) + pd.DateOffset(months=months)).to_period("M").to_timestamp()
    if px.index[-1] < end_target:
        return None, None, None
    j = px.index.searchsorted(end_target, side="left")
    if j >= len(px) or px.index[j] != end_target:
        return None, None, None                      # trūksta mėnesio (tarpas istorijoje)
    s = px[col]
    p0 = float(s.iloc[i])
    if not p0 or p0 != p0:
        return None, None, None
    win = s.iloc[i + 1:j + 1]
    return float(win.iloc[-1]) / p0, float(win.max()) / p0, end_target
