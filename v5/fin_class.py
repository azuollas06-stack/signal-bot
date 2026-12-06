"""Finansų institucijų klasifikacija pagal SIC (R5, sprendimas D5).

Bankai ir draudikai lieka duomenyse, bet (1) neįtraukiami į keturias pagrindines strategijas, (2) jiems neskaičiuojami bendri
rodikliai, kurie jiems neprasmingi (bendroji / veiklos marža, FCF šeima, ROIC proxy, pinigų konversija). Atskiras finansų
institucijų tyrimų kelias – ateityje (CET1, NPL, grynoji palūkanų marža, ROTCE, draudikų mokumas).

SIC (1987) intervalai:
  bank            6000–6036 (centriniai, komerciniai, taupymo bankai), 6061–6062 (kredito unijos), 6081–6082 (užsienio bankai),
                  6712 (bankų holdingai, jei pasitaiko)
  insurer         6311, 6321, 6324*, 6331, 6351, 6361, 6399   (* 6324 – sveikatos planai / managed care: dviprasmiška)
  other_financial 6091*, 6099*, 6100–6199, 6200–6299, 6371*, 6411*, 6500–6599, 6700–6799 (išskyrus 6712) – NEišskiriami, tik žymimi
  non_financial   visa kita
  unknown         SIC nėra arba neskaitinis – žymima, neišskiriama tyliai
"""
BANK_RANGES = ((6000, 6036), (6061, 6062), (6081, 6082), (6712, 6712))
# 6324 (sveikatos planai / managed care, pvz., Humana, UnitedHealth, Centene): savininko sprendimas 2026-12-06 (4.4.1) – lieka draudikai
# ir neįtraukiami į keturias strategijas. Priežastis: prisiima draudimo riziką, prižiūrimi draudimo reguliuotojų (rizikos kapitalas,
# statutory reikalavimai, MLR). Poveikis (4.4 auditas): 89 įmonės-metų eilutės / 15 įmonių neįtraukiama; jei būtų įtrauktos – QV 1–3 m.
# ir QV 3–10 m. po 57 tinkamas eilutes, HG 1–3 m. 6, HG 3–10 m. 8. Nekeisti be naujo savininko sprendimo.
INSURER = {6311, 6321, 6324, 6331, 6351, 6361, 6399}
AMBIGUOUS = {6091: "patikėjimo veikla be indėlių", 6099: "su bankininkyste susijusios funkcijos (pvz., mokėjimai)",
             6324: "sveikatos planai / managed care – draudimo rizika, bet bendri rodikliai iš dalies tinka",
             6371: "pensijų / sveikatos fondai", 6411: "draudimo agentai ir brokeriai – ne rizikos prisiėmėjai",
             6211: "brokeriai-dileriai (kai kurie – bankų holdingai)", 6798: "REIT – atskiri rodikliai (FFO)",
             6770: "SPAC / tuščios bendrovės"}
EXCLUDED_FROM_STRATEGIES = ("bank", "insurer")
INCOMPATIBLE_METRICS = ("gross_margin", "operating_margin", "fcf", "fcf_margin", "fcf_minus_sbc", "returns_to_fcf", "roic_proxy",
                        "cash_conversion", "fcf_conversion", "capex_to_cfo", "capital_deployed_to_cfo")


def _sic(v):
    try:
        x = int(str(v).strip())
        return x if 100 <= x <= 9999 else None
    except (TypeError, ValueError):
        return None


def classify(sic):
    """{"class", "sic", "ambiguous", "note"}"""
    x = _sic(sic)
    if x is None:
        return {"class": "unknown", "sic": None, "ambiguous": True, "note": "SIC nėra – klasifikacija nežinoma"}
    amb = x in AMBIGUOUS
    note = AMBIGUOUS.get(x, "")
    if any(a <= x <= b for a, b in BANK_RANGES):
        cls = "bank"
    elif x in INSURER:
        cls = "insurer"
    elif 6000 <= x <= 6799:
        cls = "other_financial"
    else:
        cls = "non_financial"
    return {"class": cls, "sic": x, "ambiguous": amb, "note": note}


def is_excluded(sic):
    return classify(sic)["class"] in EXCLUDED_FROM_STRATEGIES


def metric_allowed(metric_key, sic):
    """Ar bendras rodiklis taikytinas šiai įmonei (bankams ir draudikams kai kurie – ne)."""
    return not (is_excluded(sic) and metric_key in INCOMPATIBLE_METRICS)
