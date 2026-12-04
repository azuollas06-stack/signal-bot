"""V3 modelių registras: kiekvienas produkcinis / snapshot modelis išsaugomas su maiša ir metaduomenimis.
Modelio failai – Actions artefakte (v3_work/models), registras (maišos, parametrai) – Git'e: model_registry_v3.json."""
import hashlib
import json
import os
import pickle

REG = "model_registry_v3.json"


def model_hash(model):
    return hashlib.sha256(pickle.dumps(model)).hexdigest()[:16]


def register(model, meta, work_dir):
    os.makedirs(os.path.join(work_dir, "models"), exist_ok=True)
    h = model_hash(model)
    path = os.path.join(work_dir, "models", f"{meta.get('purpose', 'model')}_{h}.pkl")
    with open(path, "wb") as fh:
        pickle.dump(model, fh)
    try:
        reg = json.load(open(REG))
    except FileNotFoundError:
        reg = {}
    reg[h] = {**meta, "file": os.path.basename(path)}
    with open(REG, "w") as fh:
        json.dump(reg, fh, ensure_ascii=False, indent=1, default=str)
    return h
