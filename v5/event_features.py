"""8-K įvykių požymiai (PIT pagal pateikimo datą). Remiasi v5.events_8k klasifikavimu.

SVARBU: 8-K punktas rodo tik įvykio TIPĄ, ne turinį ir ne reikšmę. Todėl:
  - svarbiausi punktai skaičiuojami atskirai (ne vienoje kategorijoje su lygiu svoriu);
  - „teigiami / neigiami / neutralūs“ – tik tipo lygio euristika, aprašyta žemiau, ne vertinimas;
  - vadovų pasikeitimas (5.02) laikomas neutraliu – nei geru, nei blogu.
Pataisymai (8-K/A) neskaičiuojami. Įvykių nebuvimas EDGAR'e – tikras 0 (registrantai privalo teikti 8-K), bet
papildomai žymima, ar įmonė apskritai turėjo 8-K per 3 metus (k8_any_3y), kad atskirti „nieko nevyko“ nuo „nėra duomenų“.
"""
import numpy as np
import pandas as pd

KEY_ITEMS = {"1.01": "agreement", "1.02": "agreement_termination", "1.03": "bankruptcy", "1.05": "cyber",
             "2.01": "acquisition_completed", "2.03": "debt_obligation", "2.04": "obligation_accelerated", "2.05": "exit_costs",
             "2.06": "impairment", "3.01": "listing_deficiency", "3.02": "unregistered_equity", "4.01": "auditor_change",
             "4.02": "non_reliance", "5.01": "control_change", "5.02": "officer_change", "7.01": "reg_fd", "8.01": "other_event"}
TONE = {  # tipo lygio euristika – NE turinio vertinimas
    "negative_severe": ("1.03", "2.04", "3.01", "4.02"),
    "negative_moderate": ("1.02", "1.05", "2.05", "2.06", "4.01"),
    "dilutive": ("3.02",),
    "positive_leaning": ("1.01", "2.01"),
    "neutral": ("2.03", "5.01", "5.02", "5.03", "5.07", "7.01", "8.01"),
}
RECENCY = ("1.03", "2.04", "3.01", "4.01", "4.02", "3.02", "1.01")
WINDOWS = (90, 365)


def compute(ev, keys):
    """ev: v5.events_8k.frame rezultatas. keys: DataFrame(cik, t). Grąžina požymius tuo pačiu indeksu."""
    e = ev[~ev.amendment] if "amendment" in ev else ev
    per = {}
    for cik, g in e.groupby("cik"):
        d = g.filing_date.values.astype("datetime64[D]")
        items = {}
        for dd, its in zip(d, g["items"]):
            for it in its:
                items.setdefault(it, []).append(dd)
        per[int(cik)] = (np.sort(d), {k: np.sort(np.array(v)) for k, v in items.items()})
    names = []
    for w in WINDOWS:
        names += [f"k8_{KEY_ITEMS[i]}_{w}d" for i in KEY_ITEMS] + [f"k8_{t}_{w}d" for t in TONE] + [f"k8_total_{w}d"]
    names += [f"k8_days_since_{KEY_ITEMS[i]}" for i in RECENCY] + ["k8_agreement_abnormal", "k8_any_3y"]
    out = np.full((len(keys), len(names)), np.nan)
    col = {n: j for j, n in enumerate(names)}

    def cnt(arr, lo, hi):            # (lo, hi]
        return int(np.searchsorted(arr, hi, side="right") - np.searchsorted(arr, lo, side="right"))

    for r, (cik, t) in enumerate(zip(keys.cik, keys.t)):
        T = np.datetime64(pd.Timestamp(t).date(), "D")
        alld, items = per.get(int(cik), (np.array([], dtype="datetime64[D]"), {}))
        empty = np.array([], dtype="datetime64[D]")
        for w in WINDOWS:
            lo = T - np.timedelta64(w, "D")
            for i, nm in KEY_ITEMS.items():
                out[r, col[f"k8_{nm}_{w}d"]] = cnt(items.get(i, empty), lo, T)
            for tone, its in TONE.items():
                out[r, col[f"k8_{tone}_{w}d"]] = sum(cnt(items.get(i, empty), lo, T) for i in its)
            out[r, col[f"k8_total_{w}d"]] = cnt(alld, lo, T)
        for i in RECENCY:
            a = items.get(i, empty)
            k = np.searchsorted(a, T, side="right")
            out[r, col[f"k8_days_since_{KEY_ITEMS[i]}"]] = float((T - a[k - 1]).astype(int)) if k > 0 else np.nan
        a = items.get("1.01", empty)
        last12 = cnt(a, T - np.timedelta64(365, "D"), T)
        prior36 = cnt(a, T - np.timedelta64(4 * 365, "D"), T - np.timedelta64(365, "D"))
        out[r, col["k8_agreement_abnormal"]] = last12 / (prior36 / 3 + 1)
        out[r, col["k8_any_3y"]] = float(cnt(alld, T - np.timedelta64(3 * 365, "D"), T) > 0)
    return pd.DataFrame(out, columns=names, index=keys.index)
