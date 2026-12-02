import re
from collections import Counter
from dataclasses import dataclass

from app.document_processing.pdf_extractor import PageData

KEYWORDS = [
    "resumen", "abstract", "introducción", "introduccion", "planteamiento del problema",
    "pregunta de investigación", "objetivos", "objetivo general", "objetivos específicos",
    "justificación", "antecedentes", "marco teórico", "marco conceptual", "metodología",
    "diseño metodológico", "población y muestra", "resultados", "conclusiones",
    "recomendaciones", "referencias", "bibliografía", "cronograma", "anexos",
]
NUMBERED = re.compile(r"^(\d+(\.\d+)*\.?|cap[ií]tulo\s+\d+\.?|[ivx]+\.)\s+\S", re.IGNORECASE)


@dataclass
class Section:
    title: str
    level: int
    page: int


def normalizar(t: str) -> str:
    t = re.sub(r"^(\d+(\.\d+)*\.?|cap[ií]tulo\s+\d+\.?|[ivx]+\.)\s+", "", t.strip(), flags=re.IGNORECASE)
    return t.strip(" .:").lower()


def detect_structure(pages: list[PageData]) -> list[Section]:
    # tamaño del cuerpo = tamaño más frecuente ponderado por caracteres
    pesos: Counter[float] = Counter()
    for p in pages:
        for l in p.lines:
            if l.size:
                pesos[l.size] += len(l.text)
    cuerpo = pesos.most_common(1)[0][0] if pesos else None

    # encabezados y pies repetidos en muchas páginas no son secciones
    repetidas = Counter(l.text for p in pages for l in p.lines)
    umbral = max(3, len(pages) // 2)

    candidatas: list[tuple[str, float | None, int, bool]] = []
    for p in pages:
        for l in p.lines:
            t = l.text.strip()
            if not t or len(t) > 120 or t.isdigit() or repetidas[t] >= umbral:
                continue
            es_keyword = normalizar(t) in KEYWORDS
            if l.size is None:  # OCR: solo palabras clave exactas
                if es_keyword:
                    candidatas.append((t, None, p.number, False))
                continue
            grande = cuerpo is not None and l.size >= cuerpo * 1.15
            numerada = bool(NUMBERED.match(t)) and (l.bold or grande)
            negrita_corta = l.bold and len(t) <= 80 and not t.endswith(".") and (es_keyword or numerada)
            if grande or numerada or negrita_corta or (es_keyword and l.bold):
                if grande and (t.endswith(".") or len(t.split()) > 14):
                    continue  # párrafo grande, no título
                candidatas.append((t, l.size, p.number, l.bold))

    tamanos = sorted({c[1] for c in candidatas if c[1] is not None}, reverse=True)
    secciones: list[Section] = []
    for t, size, page, _bold in candidatas:
        nivel = 1 if size is None else min(tamanos.index(size) + 1, 3)
        secciones.append(Section(t, nivel, page))
    return secciones
