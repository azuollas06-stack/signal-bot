"""SEC EDGAR klientas naujam 4 etapo kodui: deklaruotas User-Agent, ≤ 8 užklausos/s (SEC riba – 10), pakartojimai su
eksponentine pauze (429 / 5xx / ryšio klaidos), failų talpykla (tas pats URL antrą kartą nesiunčiamas).

Esamos V2–V5 integracijos (v2.sources.download, research.evidence.fetch) nekeičiamos.
"""
import hashlib
import os
import threading
import time

MAX_RPS = 8.0
RETRY_STATUS = {429, 500, 502, 503, 504}


class SecClient:
    def __init__(self, user_agent=None, cache_dir="work_v5/sec_cache", max_rps=MAX_RPS, max_retries=5, session=None, sleep=time.sleep,
                 clock=time.monotonic):
        ua = user_agent if user_agent is not None else os.getenv("SEC_USER_AGENT", "")
        if not ua or "@" not in ua:
            raise ValueError("SEC reikalauja identifikuojamo User-Agent (vardas ir el. paštas) – nustatykite SEC_USER_AGENT")
        self.ua, self.cache_dir, self.min_gap = ua, cache_dir, 1.0 / max_rps
        self.max_retries, self._sleep, self._clock = max_retries, sleep, clock
        self._last = 0.0
        self._lock = threading.Lock()
        self.stats = {"requests": 0, "cache_hits": 0, "retries": 0}
        if session is None:
            import requests
            session = requests.Session()
        self.s = session

    def _throttle(self):
        with self._lock:
            wait = self._last + self.min_gap - self._clock()
            if wait > 0:
                self._sleep(wait)
            self._last = self._clock()

    def _path(self, url):
        return os.path.join(self.cache_dir, hashlib.sha256(url.encode()).hexdigest()[:24] + "_" + url.rsplit("/", 1)[-1][:80])

    def get(self, url, cache=True, stream_to=None, timeout=300):
        """Grąžina baitus (arba kelią, jei stream_to). Talpykla – pagal URL; klaidos po pakartojimų – išimtis."""
        path = stream_to or self._path(url)
        if cache and os.path.exists(path):
            self.stats["cache_hits"] += 1
            return path if stream_to else open(path, "rb").read()
        delay = 1.0
        for attempt in range(self.max_retries + 1):
            self._throttle()
            self.stats["requests"] += 1
            try:
                r = self.s.get(url, headers={"User-Agent": self.ua, "Accept-Encoding": "gzip, deflate"}, timeout=timeout, stream=bool(stream_to))
                code = r.status_code
            except Exception:                                  # ryšio klaida – kartojama
                code = None
            if code == 200:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                tmp = path + ".part"
                with open(tmp, "wb") as fh:
                    if stream_to:
                        for b in r.iter_content(1 << 20):
                            fh.write(b)
                    else:
                        fh.write(r.content)
                os.replace(tmp, path)
                return path if stream_to else open(path, "rb").read()
            if code is not None and code not in RETRY_STATUS:
                raise RuntimeError(f"SEC {code}: {url}")
            if attempt == self.max_retries:
                break
            self.stats["retries"] += 1
            self._sleep(delay)
            delay = min(delay * 2, 60)
        raise RuntimeError(f"SEC nepasiekiamas po {self.max_retries} pakartojimų: {url}")
