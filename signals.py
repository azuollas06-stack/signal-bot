"""Signalų logika. Ta pati naudojama ir realiu laiku, ir istoriniame teste."""
import numpy as np
import pandas as pd

import config as C

MAX_SCORE = 15


def compute_features(df, bench=None):
    """df: high, low, close, volume. bench: rinkos etalonas (SPY akcijoms, BTC kriptai)."""
    c, v, h, lo = df["close"], df["volume"], df["high"], df["low"]
    f = pd.DataFrame(index=df.index)
    f["close"] = c
    f["ret_1d"] = c.pct_change()
    f["ret_3d"] = c.pct_change(3)
    f["ret20"] = c.pct_change(20)
    f["rel_vol"] = v / v.shift(1).rolling(20).mean()
    f["high20"] = c.shift(1).rolling(20).max()
    f["ma50"] = c.rolling(50).mean()
    f["ma200"] = c.rolling(200).mean()
    f["clv"] = ((c - lo) / (h - lo)).where(h > lo)
    tr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
    f["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    d = c.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    f["rsi"] = 100 - 100 / (1 + gain / loss)
    if bench is not None:
        b = bench["close"].reindex(df.index, method="ffill")
        bma = b.rolling(50).mean()
        f["rs20"] = f["ret20"] - b.pct_change(20)
        f["regime_up"] = (b > bma).astype(float).where(bma.notna())
    else:
        f["rs20"] = np.nan
        f["regime_up"] = np.nan
    return f


def _ok(x):
    return x is not None and pd.notna(x)


def score_row(r, social=None, cats=None):
    """Grąžina (ar_signalas, balas, priežastys, įspėjimai). Maks. balas 15.
    cats: catalysts.recent() – naujienos ir insiderių pirkimai."""
    score, reasons, warns, trigger = 0, [], [], False

    if _ok(r.rel_vol) and r.rel_vol >= C.REL_VOLUME:
        score += 3 if r.rel_vol >= 2 * C.REL_VOLUME else 2
        trigger = True
        reasons.append(f"📊 Apimtis ×{r.rel_vol:.1f} nuo 20 d. vidurkio")
    if _ok(r.ret_3d) and r.ret_3d >= C.RET_3D:
        score += 1
        reasons.append(f"🔼 +{r.ret_3d * 100:.1f} % per 3 d.")
    if _ok(r.high20) and r.close > r.high20:
        score += 1
        reasons.append("📈 Pramušė 20 d. aukštumą")
    if _ok(r.ma200) and r.close > r.ma50 > r.ma200:
        score += 1
        reasons.append("📈 Kylanti tendencija (virš 50 ir 200 d. vidurkių)")
    if _ok(r.rs20) and r.rs20 >= C.RS_MIN:
        score += 1
        reasons.append(f"💪 Stipresnė už rinką: {r.rs20 * 100:+.0f} % per 20 d.")
    if _ok(r.clv) and r.clv >= C.CLV_MIN:
        score += 1
        reasons.append("🟢 Kaina prie dienos maksimumo (pirkėjai kontroliuoja)")
    if social:
        m, prev = social["mentions"], social["prev"]
        ratio = m / max(prev, 1)
        if m >= C.MIN_MENTIONS and ratio >= C.MENTIONS_RATIO:
            score += 2
            trigger = True
            reasons.append(f"💬 Reddit paminėjimai ×{ratio:.1f} ({m} per 24 h)")

    if cats:
        good = [x for x in cats.get("news", []) if x["dir"] > 0]
        bad = [x for x in cats.get("news", []) if x["dir"] < 0]
        if good:
            score += 2
            reasons.append("🔔 Neseniai: " + ", ".join(dict.fromkeys(x["label"] for x in good)))
        if bad:
            score -= 2
            warns.append("⚠️ Neseniai: " + ", ".join(dict.fromkeys(x["label"] for x in bad)))
        buys = cats.get("insider", [])
        opp = [x for x in buys if not x.get("routine")]
        if opp:
            owners = {x["owner"] for x in opp}
            total = sum(x["value"] or 0 for x in opp)
            score += 3 if len(owners) >= 2 else 2
            reasons.append(f"👤 Insideriai pirko per {C.INSIDER_BOOST_DAYS} d.: {len(owners)} asm., ${total / 1e6:.2f} mln.")
        elif buys:
            score += 1
            reasons.append(f"👤 Rutininiai insiderių pirkimai per {C.INSIDER_BOOST_DAYS} d. (silpnesnis signalas)")

    if _ok(r.regime_up) and r.regime_up == 0:
        score -= C.REGIME_PENALTY
        warns.append("⚠️ Bendra rinka krenta (žemiau 50 d. vidurkio)")
    if _ok(r.rsi) and r.rsi >= 80:
        warns.append(f"⚠️ RSI {r.rsi:.0f}: gali būti perkaitusi")
    if _ok(r.ret_3d) and r.ret_3d >= 0.30:
        warns.append("⚠️ Jau +30 % per 3 d.: rizika įlipti per vėlai")

    rising = _ok(r.ret_1d) and r.ret_1d > 0   # didelė apimtis kritimo metu = pardavimai
    return trigger and rising and score >= C.MIN_SCORE, score, reasons, warns


def trade_levels(price, atr):
    stop = price - C.STOP_ATR * atr
    target = price + C.TARGET_ATR * atr
    return stop, target


def simulate(high, low, close, entry, stop, target, max_days=None):
    """Seka dienas po įėjimo. Jei tą pačią dieną paliečia abu, laikom, kad pirma stop (atsargiai).
    Grąžina (rezultatas, grąža, dienos): 'target' | 'stop' | 'timeout' | 'open'."""
    max_days = max_days or C.MAX_HOLD_DAYS
    n = min(len(close), max_days)
    for i in range(n):
        if low[i] <= stop:
            return "stop", stop / entry - 1, i + 1
        if high[i] >= target:
            return "target", target / entry - 1, i + 1
    if n == 0:
        return "open", 0.0, 0
    status = "timeout" if n >= max_days else "open"
    return status, close[n - 1] / entry - 1, n
