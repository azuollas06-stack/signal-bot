"""H1 užantspaudavimo apsauga (savininko nurodymas 2026-12-10: pasirengimo audito metu H1 rezultatų failų skaityti negalima).

`SealedReadGuard` – konteksto valdiklis, kuris pakeičia `builtins.open`, `io.open`, `gzip.open` ir `pandas.read_csv`:
bandymas atverti užantspauduotą kelią kelia `SealedPathError`. Visi atverti keliai registruojami (`opened`) – audito įrodymas.

Užantspauduota:
  * `prediction_snapshots/` – retrospektyvūs V3/V4 2023/2024 (ir vėlesnių) kohortų prognozių snapshot'ai;
  * `out_v6/h1/`, `work_h1/` – būsimi H1 požymiai, tikslai, prognozės ir rezultatai;
  * `research_registry/*/2026-*` – AI ataskaitos su po 2023-12-31 įmonių finansiniais faktais;
  * bet koks failas, kurio pavadinime yra `h1` ir `target|label|outcome|pred|result|score`.
Failų metaduomenis (dydis, git objekto ID) galima gauti be atvėrimo (os.stat, git ls-tree).
"""
import builtins
import fnmatch
import gzip
import io
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEALED_GLOBS = ["prediction_snapshots/*", "out_v6/h1/*", "work_h1/*", "research_registry/*/2026-*"]
SEALED_NAME_TOKENS = ("target", "label", "outcome", "pred", "result", "score")


class SealedPathError(PermissionError):
    pass


def rel(path):
    p = os.path.abspath(os.fspath(path))
    return os.path.relpath(p, REPO).replace(os.sep, "/") if p.startswith(REPO) else p


def is_sealed(path):
    r = rel(path)
    if any(fnmatch.fnmatch(r, g) or r.startswith(g.rstrip("*")) and g.endswith("/*") for g in SEALED_GLOBS):
        return True
    base = os.path.basename(r).lower()
    return "h1" in base and any(t in base for t in SEALED_NAME_TOKENS)


class SealedReadGuard:
    def __init__(self):
        self.opened = []

    def _check(self, path):
        if isinstance(path, (str, bytes, os.PathLike)):
            if is_sealed(path):
                raise SealedPathError(f"H1 užantspauduota: {rel(path)}")
            self.opened.append(rel(path))

    def __enter__(self):
        import pandas as pd
        self._orig = (builtins.open, io.open, gzip.open, pd.read_csv)
        o_open, o_io, o_gz, o_csv = self._orig

        def g_open(file, *a, **k):
            self._check(file)
            return o_open(file, *a, **k)

        def g_io(file, *a, **k):
            self._check(file)
            return o_io(file, *a, **k)

        def g_gz(filename, *a, **k):
            self._check(filename)
            return o_gz(filename, *a, **k)

        def g_csv(filepath_or_buffer, *a, **k):
            self._check(filepath_or_buffer)
            return o_csv(filepath_or_buffer, *a, **k)

        builtins.open, io.open, gzip.open, pd.read_csv = g_open, g_io, g_gz, g_csv
        return self

    def __exit__(self, *exc):
        import pandas as pd
        builtins.open, io.open, gzip.open, pd.read_csv = self._orig
        return False
