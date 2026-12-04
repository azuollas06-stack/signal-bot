"""Duomenų šaltinių atsisiuntimas ir versijų manifestas.

Kiekvienam failui įrašoma: URL, dydis, SHA-256, serverio Last-Modified / ETag, atsisiuntimo laikas.
Duomenų versijos ID = manifesto SHA-256 (be laikų), todėl tie patys failai → ta pati versija.
"""
import datetime as dt
import hashlib
import json
import os

import requests

import config as C


def _headers():
    return {"User-Agent": C.SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}


def sha256_file(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def download(url, path):
    """Atsisiunčia failą (jei dar nėra) ir grąžina manifesto įrašą."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    meta = {}
    if not os.path.exists(path):
        with requests.get(url, headers=_headers(), stream=True, timeout=900) as r:
            r.raise_for_status()
            meta = {"last_modified": r.headers.get("Last-Modified"), "etag": r.headers.get("ETag")}
            tmp = path + ".part"
            with open(tmp, "wb") as fh:
                for b in r.iter_content(1 << 20):
                    fh.write(b)
            os.replace(tmp, path)
    return {"url": url, "path": path, "bytes": os.path.getsize(path), "sha256": sha256_file(path),
            "downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **meta}


def data_version(manifest):
    """Stabilus duomenų versijos ID: tik turinio maišos (be laikų)."""
    core = {k: {kk: v[kk] for kk in ("url", "sha256", "bytes") if kk in v} for k, v in sorted(manifest.items())}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]
