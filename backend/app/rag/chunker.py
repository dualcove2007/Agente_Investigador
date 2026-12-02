from dataclasses import dataclass

from app.document_processing.pdf_extractor import PageData
from app.document_processing.structure_detector import Section, normalizar


@dataclass
class Chunk:
    indice: int
    pagina_inicio: int
    pagina_fin: int
    seccion: str | None
    texto: str


def build_chunks(pages: list[PageData], sections: list[Section], max_chars: int = 1200, overlap: int = 150) -> list[Chunk]:
    """Divide el documento en fragmentos que respetan secciones y conservan la página."""
    titulos = {(s.page, normalizar(s.title)): s.title for s in sections}
    chunks: list[Chunk] = []
    buffer: list[tuple[int, str]] = []
    seccion_actual: str | None = None
    seccion_buffer: str | None = None

    def flush(conservar_solapamiento: bool):
        nonlocal buffer
        if not buffer:
            return
        texto = "\n".join(t for _, t in buffer).strip()
        if texto:
            paginas = [p for p, _ in buffer]
            chunks.append(Chunk(len(chunks), min(paginas), max(paginas), seccion_buffer, texto))
        cola: list[tuple[int, str]] = []
        if conservar_solapamiento:
            total = 0
            for item in reversed(buffer):
                total += len(item[1])
                if total > overlap:
                    break
                cola.insert(0, item)
        buffer = cola

    for p in pages:
        for linea in p.lines:
            titulo = titulos.get((p.number, normalizar(linea.text)))
            if titulo is not None:
                flush(False)
                seccion_actual = titulo
            if not buffer:
                seccion_buffer = seccion_actual
            buffer.append((p.number, linea.text))
            if sum(len(t) for _, t in buffer) >= max_chars:
                flush(True)
    flush(False)
    return chunks
