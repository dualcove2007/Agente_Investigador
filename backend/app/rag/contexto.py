"""Texto completo del documento para enviarlo al modelo cuando cabe en el presupuesto de contexto."""


def _sin_solape(previas: list[str], actuales: list[str]) -> list[str]:
    """Los fragmentos se solapan unas líneas (ver chunker): se descarta la parte repetida."""
    for n in range(min(len(previas), len(actuales), 8), 0, -1):
        if previas[-n:] == actuales[:n]:
            return actuales[n:]
    return actuales


def contexto_documento(chunks, max_chars: int) -> str | None:
    """Une todos los fragmentos en orden de lectura, con marcadores de página y sección.

    Devuelve None si el documento no cabe en `max_chars` (o si el modo está desactivado con 0);
    en ese caso quien llama debe usar la recuperación por fragmentos.
    """
    if max_chars <= 0 or not chunks:
        return None
    partes: list[str] = []
    previas: list[str] = []
    total = 0
    for c in sorted(chunks, key=lambda c: c.indice):
        lineas = [ln.strip() for ln in c.texto.splitlines() if ln.strip()]
        nuevas = _sin_solape(previas, lineas)
        previas = lineas
        if not nuevas:
            continue
        pag = f"{c.pagina_inicio}" if c.pagina_inicio == c.pagina_fin else f"{c.pagina_inicio}-{c.pagina_fin}"
        parte = f"[Página {pag} | Sección: {c.seccion or 'sin sección'}]\n" + "\n".join(nuevas)
        total += len(parte) + 2
        if total > max_chars:
            return None
        partes.append(parte)
    return "\n\n".join(partes) or None


def indice_secciones(chunks, max_entradas: int = 40, max_titulo: int = 90) -> str:
    """MAPA del documento: secciones detectadas con su rango de páginas, en orden de lectura.

    Sirve para que el modelo sepa qué apartados existen aunque solo reciba un extracto
    (evita afirmar que "falta" algo que sí está en otra parte). Devuelve "" si no hay secciones.
    """
    grupos: list[list] = []  # [titulo, pag_ini, pag_fin]
    for c in sorted(chunks, key=lambda c: c.indice):
        titulo = " ".join((c.seccion or "").split())[:max_titulo]
        if not titulo:
            continue
        if grupos and grupos[-1][0] == titulo:
            grupos[-1][1] = min(grupos[-1][1], c.pagina_inicio)
            grupos[-1][2] = max(grupos[-1][2], c.pagina_fin)
        else:
            grupos.append([titulo, c.pagina_inicio, c.pagina_fin])
    if not grupos:
        return ""
    lineas = [f"- {t} (pág. {i})" if i == f else f"- {t} (págs. {i}-{f})" for t, i, f in grupos[:max_entradas]]
    if len(grupos) > max_entradas:
        lineas.append(f"- … y {len(grupos) - max_entradas} secciones más")
    return "<indice>\nÍNDICE DEL DOCUMENTO (secciones detectadas y sus páginas):\n" + "\n".join(lineas) + "\n</indice>"
