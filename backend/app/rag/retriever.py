"""Recuperación léxica (BM25 sencillo). No necesita embeddings ni servicios externos."""
import math
import re
import unicodedata
from collections import Counter

STOP = set("""de la que el en y a los del se las por un para con no una su al lo como mas pero sus le ya o este si porque esta
entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso
ante ellos e esto mi antes algunos que unos yo otro otras otra el tanto esa estos mucho quienes nada muchos cual poco ella
estar estas algunas algo nosotros mis tu te ti tu tus ellas nosotras vosotros vosotras os mio mia mios mias tuyo""".split())


def _tokens(texto: str) -> list[str]:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [w for w in re.findall(r"[a-z0-9]{3,}", t) if w not in STOP]


class IndiceLexico:
    def __init__(self, chunks, k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = list(chunks), k1, b
        self._tf = [Counter(_tokens(f"{c.texto}")) for c in self.chunks]
        self._len = [sum(tf.values()) or 1 for tf in self._tf]
        self._avg = (sum(self._len) / len(self._len)) if self._len else 1
        df: Counter = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        n = len(self.chunks)
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self._sec = [set(_tokens(c.seccion or "")) for c in self.chunks]

    def buscar(self, consulta: str, k: int = 6) -> list:
        """Devuelve hasta k fragmentos relevantes, en orden de lectura."""
        if not self.chunks:
            return []
        q = set(_tokens(consulta))
        puntajes = []
        for i, tf in enumerate(self._tf):
            s = sum(self._idf.get(t, 0) * tf[t] * (self.k1 + 1) /
                    (tf[t] + self.k1 * (1 - self.b + self.b * self._len[i] / self._avg)) for t in q if t in tf)
            if q & self._sec[i]:
                s = s * 1.5 + 1  # bonus si el título de la sección coincide
            puntajes.append((s, i))
        puntajes.sort(reverse=True)
        elegidos = [i for s, i in puntajes[:k] if s > 0]
        if not elegidos:  # sin coincidencias: muestra repartida por el documento
            paso = max(len(self.chunks) // k, 1)
            elegidos = list(range(0, len(self.chunks), paso))[:k]
        return [self.chunks[i] for i in sorted(elegidos)]

    def por_seccion(self, patron: str, maximo: int = 25) -> list:
        rx = re.compile(patron, re.IGNORECASE)
        return [c for c in self.chunks if c.seccion and rx.search(c.seccion)][:maximo]
