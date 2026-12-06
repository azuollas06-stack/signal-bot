"""4.4 etapas: išėjimų iš biržos aprašomoji klasifikacija (S2 etiketės semantikos auditas).

Originali S2 (distress36 = bankrupt ∪ delisted_other per 36 mėn.) NEKEIČIAMA. Čia – tik papildoma, versijuota aprašomoji
kategorija `exit_detail_v1`, nustatoma iš tų pačių SEC submissions įrašų (formos ir 8-K punktai), be spėjimų:

  bankruptcy            8-K 1.03 lange [pabaiga − 540 d.; pabaiga + 180 d.] (kaip V2)
  acquisition           8-K 5.01 arba susijungimo dokumentai (kaip V2)
  going_private         SC 13E3 (kaip V2)
  exchange_transfer     per ±90 d. nuo pabaigos – nauja 8-A12B registracija (tas pats emitentas lieka nacionalinėje biržoje).
                        v2: ir 8-A12B, pateikta iki 90 d. PRIEŠ pabaigą (perkėlimai dažnai registruojami prieš senosios biržos Form 25)
  distress_delisting    8-K 3.01 (pranešimas apie išbraukimą / listingo taisyklių neatitikimą) per 540 d. iki pabaigos
  voluntary_delisting   emitento Form 25 (ne 25-NSE) be 8-K 3.01
  exchange_removal      biržos Form 25-NSE be 8-K 3.01 ir be įsigijimo įrodymų (priežastis nežinoma)
  unknown               nė vieno iš aukščiau (įskaitant pabaigas be dokumento)
Papildomi požymiai (ne kategorija): otc_or_continued_reporting (periodinės ataskaitos teikiamos ≥ 180 d. po pabaigos),
deregistered (15-12B / 15-12G / 15-15D per 365 d. po pabaigos), later_bankruptcy (8-K 1.03 per 3 m. po lango).

Pirmumo tvarka – kaip išvardyta. Kategorijos – aprašomosios; 8-K 3.01 nereiškia, kad išbraukimas įvyko būtent dėl to.
"""
import datetime as dt

from v2 import universe as UV

VERSION = "exit_detail_v2"
CATEGORIES = ("bankruptcy", "acquisition", "going_private", "exchange_transfer", "distress_delisting", "voluntary_delisting",
              "exchange_removal", "unknown")
DISTRESS_V2 = ("bankruptcy", "distress_delisting")          # aprašomasis griežtesnis žlugimas (versija distress36_v2_desc)


def _items(it):
    return {x.strip() for x in str(it or "").split(",") if x.strip()}


def detail(fl, end, next_start=None):
    """fl – [(data, forma, punktai)] (UV._filings); end – intervalo pabaiga (date); next_start – kito listingo pradžia arba None.
    → (kategorija, požymiai)."""
    lo, hi = end - dt.timedelta(days=540), end + dt.timedelta(days=180)
    win = [(d, f, _items(it)) for d, f, it in fl if lo <= d <= hi]
    flags = {
        "8k_103": any(f.startswith("8-K") and "1.03" in it for d, f, it in win),
        "8k_501": any(f.startswith("8-K") and "5.01" in it for d, f, it in win),
        "merger_docs": any(f in UV.MERGER for d, f, it in win),
        "sc13e3": any(f in UV.GOPRIV for d, f, it in win),
        "8k_301": any(f.startswith("8-K") and "3.01" in it and d <= end + dt.timedelta(days=30) for d, f, it in win),
        "form25_issuer": any(f == "25" and abs((d - end).days) <= 60 for d, f, it in win),
        "form25_nse": any(f == "25-NSE" and abs((d - end).days) <= 60 for d, f, it in win),
        "new_8a12b_90d": bool(next_start and 0 <= (next_start - end).days <= 90)
                         or any(f == "8-A12B" and -90 <= (d - end).days <= 90 for d, f, it in fl),
        "relisted_later": any(f == "8-A12B" and (d - end).days > 90 for d, f, it in fl),
        "otc_or_continued_reporting": any(f in UV.PERIODIC and d >= end + dt.timedelta(days=180) for d, f, it in fl),
        "deregistered": any(f in UV.DEREG and end <= d <= end + dt.timedelta(days=365) for d, f, it in fl),
        "later_bankruptcy": any(f.startswith("8-K") and "1.03" in _items(it) and hi < d <= hi + dt.timedelta(days=1095) for d, f, it in fl),
    }
    # kilmė: pateikimai, kuriais pagrįsta kategorija (data, forma, punktai) – logika nekeičiama (4.4.1)
    ev = {"bankruptcy": [x for x in win if x[1].startswith("8-K") and "1.03" in x[2]],
          "going_private": [x for x in win if x[1] in UV.GOPRIV],
          "acquisition": [x for x in win if (x[1].startswith("8-K") and "5.01" in x[2]) or x[1] in UV.MERGER],
          "exchange_transfer": [(d, f, it) for d, f, it in ((d, f, _items(it)) for d, f, it in fl) if f == "8-A12B" and -90 <= (d - end).days <= 90],
          "distress_delisting": [x for x in win if x[1].startswith("8-K") and "3.01" in x[2] and x[0] <= end + dt.timedelta(days=30)],
          "voluntary_delisting": [x for x in win if x[1] == "25" and abs((x[0] - end).days) <= 60],
          "exchange_removal": [x for x in win if x[1] == "25-NSE" and abs((x[0] - end).days) <= 60]}
    if flags["8k_103"]:
        cat = "bankruptcy"
    elif flags["sc13e3"]:
        cat = "going_private"
    elif flags["8k_501"] or flags["merger_docs"]:
        cat = "acquisition"
    elif flags["new_8a12b_90d"]:
        cat = "exchange_transfer"
    elif flags["8k_301"]:
        cat = "distress_delisting"
    elif flags["form25_issuer"]:
        cat = "voluntary_delisting"
    elif flags["form25_nse"]:
        cat = "exchange_removal"
    else:
        cat = "unknown"
    flags["evidence"] = [f"{d.isoformat()}|{f}|{','.join(sorted(it))}" for d, f, it in ev.get(cat, [])][:5]
    return cat, flags


def for_company(main, extras, info):
    """+ požymis listed_today (įmonė šiandien listinguota nacionalinėje biržoje pagal SEC submissions)."""
    out = _for_company(main, extras, info)
    for k, (cat, fl) in out.items():
        fl["listed_today"] = bool(info.get("listed_now"))
    return out


def _for_company(main, extras, info):
    """{intervalo pabaiga (iso): (kategorija, požymiai)} visiems uždarytiems vienos įmonės listingo intervalams."""
    fl = UV._filings(main, extras)
    ivs = info.get("intervals") or []
    out = {}
    for k, iv in enumerate(ivs):
        if not iv.get("end"):
            continue
        nxt = dt.date.fromisoformat(ivs[k + 1]["start"]) if k + 1 < len(ivs) else None
        out[iv["end"]] = detail(fl, dt.date.fromisoformat(iv["end"]), nxt)
    return out
