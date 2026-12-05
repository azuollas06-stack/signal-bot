"""V5 duomenų saugykla: neapdoroti (raw) duomenys atskirai nuo apdorotų (processed), su kilme.

Raw: kiekvienas gautas failas – nekeičiamas. Jei tas pats šaltinis grąžina kitokį turinį, saugoma NAUJA versija
(failo vardas su SHA-256 pradžia), sena lieka. Įraše: šaltinis, URL (be raktų), gavimo laikas, publikavimo data
(jei žinoma), įmonės identifikatorius, SHA-256, dydis, ar užšifruota.
Processed: kiekvienas išvestinis rinkinys turi kilmės įrašą – iš kokių raw / processed įrašų (SHA), kokia
transformacija, kokiais parametrais ir kokiu kodo commit'u gautas.

Manifestai (`data_v5/raw_manifest.json`, `data_v5/processed_lineage.json`) – Git'e. Patys failai – darbo kataloge,
Actions artefaktuose arba Release'uose (licencijuoti duomenys – tik užšifruoti).
"""
import datetime as dt
import hashlib
import json
import os
import re

MAN_DIR = os.getenv("V5_MANIFEST_DIR", "data_v5")
RAW_MAN = "raw_manifest.json"
PROC_MAN = "processed_lineage.json"
_SECRET_QS = re.compile(r"(api_token|apikey|api_key|token|key)=[^&\s]+", re.I)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def redact(url):
    """URL be raktų – raktai niekada nepatenka į manifestą ar log'us."""
    return _SECRET_QS.sub(lambda m: m.group(1) + "=***", url or "")


def _load(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def _save(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, path)


class RawStore:
    def __init__(self, root, man_dir=MAN_DIR):
        self.root = root
        self.man_path = os.path.join(man_dir, RAW_MAN)
        self.man = _load(self.man_path)

    def _rec(self, source, name, sha, size, path, meta):
        rid = f"{source}/{name}@{sha[:12]}"
        rec = {"id": rid, "source": source, "name": name, "sha256": sha, "bytes": size, "path": path,
               "retrieved_at": meta.get("retrieved_at") or now(), "published_at": meta.get("published_at"),
               "identifier": meta.get("identifier"), "url": redact(meta.get("url")), "encrypted": bool(meta.get("encrypted")),
               "license": meta.get("license"), "note": meta.get("note")}
        if rid not in self.man:
            self.man[rid] = rec
            _save(self.man_path, self.man)
        return self.man[rid]

    def put_bytes(self, source, name, data, **meta):
        """Įrašo baitus. Tas pats turinys → tas pats įrašas; kitas turinys → nauja versija. Niekada neperrašo."""
        sha = sha256_bytes(data)
        base, ext = os.path.splitext(name)
        path = os.path.join(self.root, source, f"{base}@{sha[:12]}{ext}")
        if os.path.exists(path):
            if sha256_file(path) != sha:
                raise RuntimeError(f"raw failas pakeistas: {path}")
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".part"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, path)
        return self._rec(source, name, sha, len(data), path, meta)

    def register_file(self, source, path, **meta):
        """Didelis jau atsisiųstas failas (pvz., companyfacts.zip) – registruojamas be kopijavimo."""
        sha = sha256_file(path)
        return self._rec(source, os.path.basename(path), sha, os.path.getsize(path), path, meta)

    def add_record(self, r):
        """Raw failas, atsisiųstas ir apdorotas kitame darbe (pvz., FS&Notes matrix job) ir po apdorojimo ištrintas:
        įrašomas tik jo SHA-256, dydis, URL ir laikas – kilmės grandinei."""
        return self._rec(r["source"], r["name"], r["sha256"], r["bytes"], None,
                         {**r, "note": r.get("note") or "apdorotas atskirame darbe; raw failas neišsaugotas (vieši SEC duomenys, galima atsisiųsti iš naujo)"})

    def verify(self):
        """Visiems lokaliai esantiems raw failams perskaičiuoja SHA-256. Grąžina neatitikimus."""
        bad = []
        for rid, r in self.man.items():
            if r.get("path") and os.path.exists(r["path"]) and sha256_file(r["path"]) != r["sha256"]:
                bad.append(rid)
        return bad


class Lineage:
    def __init__(self, man_dir=MAN_DIR):
        self.path = os.path.join(man_dir, PROC_MAN)
        self.man = _load(self.path)

    def record(self, name, out_path, inputs, transform, params=None, code_commit=None, rows=None):
        """inputs – raw įrašų id arba kitų processed įrašų id. Be įvesčių įrašas neleidžiamas."""
        if not inputs:
            raise ValueError("processed rinkinys turi turėti bent vieną įvestį (kilmė privaloma)")
        sha = sha256_file(out_path)
        pid = f"{name}@{sha[:12]}"
        self.man[pid] = {"id": pid, "name": name, "path": out_path, "sha256": sha, "created_at": now(), "inputs": list(inputs),
                         "transform": transform, "params": params or {}, "code_commit": code_commit, "rows": rows}
        _save(self.path, self.man)
        return self.man[pid]

    def trace(self, pid, raw_man):
        """Visa kilmės grandinė iki raw įrašų. Grąžina (raw id sąrašas, trūkstami id)."""
        raws, missing, stack, seen = [], [], [pid], set()
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            if k in self.man:
                stack.extend(self.man[k]["inputs"])
            elif k in raw_man:
                raws.append(k)
            else:
                missing.append(k)
        return sorted(raws), sorted(missing)


def write_csv_gz(df, path, sort_by=None):
    """Deterministinis CSV.gz: stabilus rikiavimas ir gzip be laiko žymos – tie patys duomenys → ta pati SHA-256."""
    import gzip
    if sort_by:
        df = df.sort_values(list(sort_by), kind="mergesort")
    data = df.to_csv(index=False, lineterminator="\n").encode()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
            gz.write(data)
    return sha256_bytes(data)


def encrypt_bytes(data, key_text):
    """AES-256-GCM. Raktas išvedamas iš slapto teksto (scrypt, druska įrašoma į rezultatą)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    salt, nonce = os.urandom(16), os.urandom(12)
    key = Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(key_text.encode())
    return b"IV5E" + salt + nonce + AESGCM(key).encrypt(nonce, data, None)


def decrypt_bytes(blob, key_text):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    if blob[:4] != b"IV5E":
        raise ValueError("ne V5 užšifruotas failas")
    salt, nonce, ct = blob[4:20], blob[20:32], blob[32:]
    key = Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(key_text.encode())
    return AESGCM(key).decrypt(nonce, ct, None)
