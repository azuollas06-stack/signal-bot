"""Keturių strategijų karkasas (2 etapas – TIK konfigūracija, jokių reitingų).

Kiekviena strategija turės atskirus: požymių svorius (bus nustatyti tik iš mokymo duomenų 5 etape), rizikos ribas,
tikslo horizontus, etalonus, perbalansavimo taisykles ir validavimo rezultatus. Ta pati įmonė skirtingose strategijose
gali būti vertinama skirtingai. „Jokio veiksmo“ – visada galimas rezultatas (min_candidates = 0).
"""
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Strategy:
    key: str
    name: str
    horizon_years: tuple
    primary_targets: tuple            # tik tie, kuriems yra patikimos etiketės (žr. INVESTAI_V5_TARGETS.md)
    required_models: tuple
    benchmarks: tuple
    rebalancing: str
    risk_limits: dict = field(default_factory=dict)
    min_candidates: int = 0           # 0 = „jokio veiksmo“ leidžiamas
    weights: str = "nenustatyta – 5 etapas, tik iš mokymo duomenų"
    status: str = "karkasas; reitingai nekuriami"


STRATEGIES = (
    Strategy("hg_short", "Hidden Gems – 1–3 m.", (1, 3), ("r2x36", "biz25"), ("growth", "distress", "severe_loss"),
             ("IWM", "atsitiktinė tos pačios dydžio grupės imtis", "momentum"), "kas ketvirtį (planuojama)",
             {"max_distress_pct": "TBD", "max_severe_loss_pct": "TBD", "min_liquidity_usd_day": 1e6}),
    Strategy("hg_long", "Hidden Gems – 3–10 m.", (3, 10), ("r5x60", "r10x84", "biz25"), ("growth", "quality", "distress"),
             ("IWM", "atsitiktinė tos pačios dydžio grupės imtis"), "kas metus (planuojama)",
             {"max_distress_pct": "TBD", "min_liquidity_usd_day": 2.5e5}),
    Strategy("qv_short", "Quality & Value – 1–3 m.", (1, 3), ("r2x36", "quality_next"), ("quality", "distress", "severe_loss"),
             ("SPY", "IWM", "kokybės taisyklė"), "kas ketvirtį (planuojama)",
             {"max_distress_pct": "TBD", "max_severe_loss_pct": "TBD"}),
    Strategy("qv_long", "Quality & Value – 3–10 m.", (3, 10), ("r5x60", "quality_next"), ("quality", "distress"),
             ("SPY", "kokybės taisyklė"), "kas metus (planuojama)", {"max_distress_pct": "TBD"}),
)


def as_table():
    return [asdict(s) for s in STRATEGIES]
