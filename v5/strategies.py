"""Keturių strategijų karkasas (TIK konfigūracija, jokių reitingų).

Kiekviena strategija turi atskirus: tinkamumo ribas, požymius, rizikos ribas, tikslus, etalonus, perbalansavimą ir validavimą.
Ta pati įmonė skirtingose strategijose gali būti vertinama skirtingai. „Jokio veiksmo“ – visada galimas rezultatas (min_candidates = 0).

Tinkamumo ribos (D4) – savininko patvirtintos pradinės TYRIMO ribos (2026-12-05), NEoptimizuotos ir nelaikomos optimaliomis.
Jų negalima keisti pagal istorinius rezultatus; keitimas – tik nauja plano versija (INVESTAI_V5_STAGE4_VALIDATION_PLAN.md).
"""
from dataclasses import asdict, dataclass, field

THRESHOLDS_META = {"selected_on": "2026-12-05", "decision": "D4 (savininko patvirtinta, Stage 4.3)",
                   "reason": "pradinės tyrimo tinkamumo ribos; neoptimizuotos pagal istorinius rezultatus",
                   "pit_rule": "istorinė kapitalizacija ir likvidumas tik datai t; dabartinė kapitalizacija istoriniam tinkamumui nenaudojama"}
# Įmonės būsenos konvejeryje (STAGE4_ARCHITECTURE 3 sk.). 4.3 etape naudojamos tik pirmos trys.
STATUSES = ("ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_EVIDENCE", "REJECTED_RISK", "ACCEPTED_FOR_RESEARCH", "NO_ACTION")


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
    weights: str = "nenustatyta – tik pagal iš anksto registruotą vertinimo planą"
    status: str = "karkasas; reitingai nekuriami"
    mcap_min_usd: float = None
    mcap_max_usd: float = None        # None – viršutinės ribos nėra
    adv_min_usd: float = None         # vidutinė dienos apyvarta doleriais
    excluded_fin_classes: tuple = ("bank", "insurer")       # D5
    thresholds_meta: dict = field(default_factory=lambda: dict(THRESHOLDS_META))


STRATEGIES = (
    Strategy("hg_short", "Hidden Gems – 1–3 m.", (1, 3), ("r2x36", "biz25"), ("growth", "distress", "severe_loss"),
             ("IWM", "atsitiktinė tos pačios dydžio grupės imtis", "momentum"), "quarterly",
             {"max_distress_pct": "TBD", "max_severe_loss_pct": "TBD"},
             mcap_min_usd=50e6, mcap_max_usd=2e9, adv_min_usd=1e6),
    Strategy("hg_long", "Hidden Gems – 3–10 m.", (3, 10), ("r5x60", "r10x84", "biz25"), ("growth", "quality", "distress"),
             ("IWM", "atsitiktinė tos pačios dydžio grupės imtis"), "annually",
             {"max_distress_pct": "TBD"},
             mcap_min_usd=50e6, mcap_max_usd=2e9, adv_min_usd=2.5e5),
    Strategy("qv_short", "Quality & Value – 1–3 m.", (1, 3), ("r2x36", "quality_next"), ("quality", "distress", "severe_loss"),
             ("SPY", "IWM", "kokybės taisyklė"), "quarterly",
             {"max_distress_pct": "TBD", "max_severe_loss_pct": "TBD"},
             mcap_min_usd=300e6, mcap_max_usd=None, adv_min_usd=1e6),
    Strategy("qv_long", "Quality & Value – 3–10 m.", (3, 10), ("r5x60", "quality_next"), ("quality", "distress"),
             ("SPY", "kokybės taisyklė"), "annually", {"max_distress_pct": "TBD"},
             mcap_min_usd=300e6, mcap_max_usd=None, adv_min_usd=1e6),
)


def get(key):
    return next(s for s in STRATEGIES if s.key == key)


def as_table():
    return [asdict(s) for s in STRATEGIES]
