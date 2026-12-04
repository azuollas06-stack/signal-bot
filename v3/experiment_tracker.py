"""V3 eksperimentų sekimas: kiekvienas modelio vertinimas – įrašas INVESTAI_V3_EXPERIMENT_LOG.json.
Privalomi laukai: duomenų versija, kodo commit, modelio tipas, hiperparametrai, seed, mokymo / validavimo / testo laikotarpiai,
tikslo apibrėžimas, požymių sąrašas, metrikos, modelio maiša (jei yra)."""
import datetime as dt
import json

from . import settings as S

REQUIRED = ("data_version", "code_commit", "model_type", "hyperparameters", "seed", "training_period", "validation_period",
            "test_period", "target", "features", "metrics")


class Tracker:
    def __init__(self, run_id, data_version, commit):
        self.run = {"run_id": run_id, "started": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    "data_version": data_version, "code_commit": commit, "experiments": []}

    def add(self, **kw):
        e = {"data_version": self.run["data_version"], "code_commit": self.run["code_commit"], "seed": S.SEED, **kw}
        missing = [k for k in REQUIRED if k not in e]
        if missing:
            raise ValueError(f"Eksperimento įrašui trūksta laukų: {missing}")
        self.run["experiments"].append(e)
        return e

    def save(self, extra=None, path=S.LOG):
        try:
            log = json.load(open(path))
        except FileNotFoundError:
            log = []
        rec = {**self.run, **(extra or {}), "finished": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        log.append(rec)
        with open(path, "w") as fh:
            json.dump(log, fh, ensure_ascii=False, indent=1, default=str)
        return len(log)
