"""Informe PDF completo de una evaluación (resumen, rúbrica, APA, recomendaciones y plan de mejora)."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

BRAND = colors.HexColor("#0d9488")
BRAND_CLARO = colors.HexColor("#ccfbf1")
GRIS = colors.HexColor("#64748b")
GRIS_CLARO = colors.HexColor("#f1f5f9")
TEXTO = colors.HexColor("#0f172a")

ORDEN_PRIORIDAD = ["Crítica", "Alta", "Media", "Baja"]
COLOR_PRIORIDAD = {"Crítica": "#b91c1c", "Alta": "#c2410c", "Media": "#a16207", "Baja": "#475569"}
ETIQUETA_APA = {"confirmado": "Confirmado", "posible": "Posible", "no_verificable": "No verificable"}
AREAS = [("apa", "APA 7"), ("metodologia", "Metodología"), ("redaccion", "Redacción"), ("tecnologico", "Tecnológico")]
AVISO = ("Esta calificación es una estimación académica fundamentada, no una nota oficial del docente.")

ANCHO = A4[0] - 4 * cm  # ancho útil con márgenes de 2 cm


def _g(obj, clave, defecto=None):
    """Lee un campo de un diccionario o de un objeto ORM."""
    valor = obj.get(clave, defecto) if isinstance(obj, dict) else getattr(obj, clave, defecto)
    return defecto if valor is None else valor


def _t(texto) -> str:
    """Texto seguro para Paragraph: escapa XML y reemplaza caracteres que Helvetica no puede dibujar."""
    s = str(texto if texto is not None else "")
    s = s.encode("cp1252", "replace").decode("cp1252")
    return escape(s).replace("\n", "<br/>")


def _nota(n) -> str:
    return f"{float(n):.1f}"


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()["Normal"]
    n = ParagraphStyle("n", parent=base, fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=TEXTO)
    return {
        "n": n,
        "peq": ParagraphStyle("peq", parent=n, fontSize=8.5, leading=11.5, textColor=GRIS),
        "titulo": ParagraphStyle("titulo", parent=n, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=BRAND),
        "doc": ParagraphStyle("doc", parent=n, fontName="Helvetica-Bold", fontSize=13, leading=17),
        "h1": ParagraphStyle("h1", parent=n, fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=BRAND,
                             spaceBefore=14, spaceAfter=4),
        "h2": ParagraphStyle("h2", parent=n, fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=6),
        "etq": ParagraphStyle("etq", parent=n, fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=GRIS,
                              spaceBefore=4),
        "vi": ParagraphStyle("vi", parent=n, leftIndent=12, bulletIndent=2),
        "cita": ParagraphStyle("cita", parent=n, fontName="Helvetica-Oblique", fontSize=9, textColor=GRIS, leftIndent=12),
        "nota": ParagraphStyle("nota", parent=n, fontName="Helvetica-Bold", fontSize=30, leading=34, alignment=TA_CENTER,
                               textColor=BRAND),
        "notasub": ParagraphStyle("notasub", parent=n, fontSize=9, alignment=TA_CENTER, textColor=GRIS),
    }


def _barra(porcentaje: float, ancho: float = 4.2 * cm, alto: float = 0.28 * cm) -> Drawing:
    p = max(0.0, min(100.0, float(porcentaje or 0)))
    d = Drawing(ancho, alto)
    d.add(Rect(0, 0, ancho, alto, fillColor=GRIS_CLARO, strokeColor=None))
    if p > 0:
        d.add(Rect(0, 0, ancho * p / 100, alto, fillColor=BRAND, strokeColor=None))
    return d


def _vinetas(items, est) -> list:
    return [Paragraph(_t(i), est["vi"], bulletText="•") for i in items]


def _seccion(titulo: str, est) -> list:
    return [Paragraph(_t(titulo), est["h1"]), HRFlowable(width="100%", thickness=0.6, color=BRAND_CLARO, spaceAfter=4)]


def _lista_o_vacio(titulo: str, items, est, vacio: str = "Sin elementos registrados.") -> list:
    bloque = [Paragraph(_t(titulo), est["h2"])]
    bloque += _vinetas(items, est) if items else [Paragraph(_t(vacio), est["peq"])]
    return [KeepTogether(bloque[:2])] + bloque[2:]


def _pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(2 * cm, 1.2 * cm, "INVESTIGADOR IA · Estimación académica, no es una nota oficial del docente")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Pág. {doc.page}")
    canvas.restoreState()


def _portada(d, est) -> list:
    fecha = _g(d, "fecha_evaluacion")
    fecha_txt = fecha.strftime("%d/%m/%Y %H:%M") if isinstance(fecha, datetime) else str(fecha or "")
    esc_min, esc_max = float(_g(d, "escala_min", 0)), float(_g(d, "escala_max", 5))
    nota, pct = _g(d, "calificacion_general", None), _g(d, "porcentaje_cumplimiento", None)
    nota_txt = f"{_nota(nota)}" if nota is not None else "—"
    pct_txt = f"{float(pct):.0f}% de cumplimiento" if pct is not None else ""

    tarjeta = Table(
        [[Paragraph(_t(nota_txt), est["nota"])],
         [Paragraph(_t(f"sobre {_nota(esc_max)}" + (f" (mín. {_nota(esc_min)})" if esc_min else "")), est["notasub"])],
         [Paragraph(_t(pct_txt), est["notasub"])]],
        colWidths=[4.2 * cm])
    tarjeta.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, BRAND), ("BACKGROUND", (0, 0), (-1, -1), BRAND_CLARO),
                                 ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    datos = [Paragraph("Informe de evaluación", est["titulo"]), Spacer(1, 4),
             Paragraph(_t(_g(d, "documento_nombre", "Documento")), est["doc"]),
             Paragraph(_t(f"Evaluado el {fecha_txt}"), est["peq"])]
    cab = Table([[datos, tarjeta]], colWidths=[ANCHO - 4.6 * cm, 4.4 * cm])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))

    aviso = Table([[Paragraph(_t(AVISO), est["peq"])]], colWidths=[ANCHO])
    aviso.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GRIS_CLARO), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [cab, Spacer(1, 10), aviso]


def _resumen(d, est) -> list:
    out = _seccion("1. Resumen general", est)
    obs = _g(d, "observaciones_generales", "")
    out.append(Paragraph(_t(obs) if obs else _t("Sin observaciones generales."), est["n"]))

    sub = _g(d, "subnotas", {}) or {}
    sub = sub if isinstance(sub, dict) else {k: _g(sub, k) for k, _ in AREAS}
    filas = [[Paragraph(f"<b>{_t(etq)}</b>", est["n"]), _barra(sub[k]), Paragraph(f"{float(sub[k]):.0f}%", est["n"])]
             for k, etq in AREAS if sub.get(k) is not None]
    if filas:
        out += [Paragraph("Calificación por área", est["h2"]), Spacer(1, 3)]
        t = Table(filas, colWidths=[3.5 * cm, 4.6 * cm, 2 * cm], hAlign="LEFT")
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 3)]))
        out.append(t)

    out += _lista_o_vacio("Fortalezas", _g(d, "fortalezas", []), est)
    out += _lista_o_vacio("Debilidades", _g(d, "debilidades", []), est)
    out += _lista_o_vacio("Elementos faltantes", _g(d, "faltantes", []), est)
    return out


def _rubrica(d, est) -> list:
    out = _seccion("2. Evaluación por criterio de la rúbrica", est)
    criterios = list(_g(d, "resultados", []))
    if not criterios:
        return out + [Paragraph("No hay resultados por criterio.", est["peq"])]
    for c in criterios:
        maximo = float(_g(c, "puntuacion_maxima", 5) or 5)
        punt = float(_g(c, "puntuacion", 0))
        pond = _g(c, "ponderacion", None)
        pond_txt = f" ({float(pond):g}%)" if pond is not None else ""
        conf = _g(c, "nivel_confianza", None)
        derecha = f"{punt:g}/{maximo:g}" + ("  · confianza baja" if conf == "baja" else "")
        cab = Table([[Paragraph(f"<b>{_t(_g(c, 'nombre_criterio', 'Criterio'))}</b>{_t(pond_txt)}", est["n"]),
                      Paragraph(f"<b>{_t(derecha)}</b>", est["n"])],
                     [_barra(punt / maximo * 100 if maximo else 0, ancho=ANCHO - 12 - 12), ""]],
                    colWidths=[ANCHO - 4.1 * cm, 4.1 * cm])
        cab.setStyle(TableStyle([("SPAN", (0, 1), (1, 1)), ("BACKGROUND", (0, 0), (-1, -1), GRIS_CLARO),
                                 ("ALIGN", (1, 0), (1, 0), "RIGHT"), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                 ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        cuerpo: list = []
        just = _g(c, "justificacion", "")
        if just:
            cuerpo += [Paragraph("Justificación de la nota", est["etq"]), Paragraph(_t(just), est["n"])]
        if _g(c, "fortalezas", []):
            cuerpo += [Paragraph("Fortalezas", est["etq"])] + _vinetas(_g(c, "fortalezas", []), est)
        if _g(c, "debilidades", []):
            cuerpo += [Paragraph("Debilidades", est["etq"])] + _vinetas(_g(c, "debilidades", []), est)
        evid = _g(c, "evidencia", [])
        cuerpo.append(Paragraph("Evidencia", est["etq"]))
        if evid:
            cuerpo += [Paragraph(_t(f"pág. {_g(e, 'pagina', '?')}: «{_g(e, 'cita', '')}»"), est["cita"]) for e in evid]
        else:
            cuerpo.append(Paragraph("No se encontró evidencia verificable en el texto.", est["peq"]))
        mejora = _g(c, "recomendaciones", "")
        if mejora:
            cuerpo += [Paragraph("Cómo mejorar", est["etq"]), Paragraph(_t(mejora), est["n"])]
        out += [KeepTogether([Spacer(1, 6), cab, Spacer(1, 3)] + cuerpo[:2]), *cuerpo[2:]]
    return out


def _apa(d, est) -> list:
    out = _seccion("3. Normas APA 7", est)
    apa = _g(d, "apa", None)
    if not apa:
        return out + [Paragraph("Sin hallazgos APA registrados.", est["peq"])]
    punt = _g(apa, "puntuacion", None)
    if punt is not None:
        out.append(Paragraph(f"<b>Puntuación APA:</b> {float(punt):.0f}%", est["n"]))
    hallazgos = list(_g(apa, "hallazgos", []))
    if hallazgos:
        filas = [[Paragraph("<b>Estado</b>", est["peq"]), Paragraph("<b>Categoría</b>", est["peq"]),
                  Paragraph("<b>Descripción</b>", est["peq"])]]
        for h in hallazgos:
            estado = str(_g(h, "estado", "posible"))
            filas.append([Paragraph(_t(ETIQUETA_APA.get(estado, estado)), est["n"]),
                          Paragraph(_t(_g(h, "categoria", "")), est["n"]),
                          Paragraph(_t(_g(h, "descripcion", "")), est["n"])])
        t = Table(filas, colWidths=[2.8 * cm, 3.4 * cm, ANCHO - 6.2 * cm], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BRAND_CLARO), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.4, GRIS_CLARO)]))
        out += [Spacer(1, 4), t]
    else:
        out.append(Paragraph("Sin hallazgos APA registrados.", est["peq"]))
    obs = _g(apa, "observaciones", "")
    if obs:
        out += [Paragraph("Observaciones", est["h2"]), Paragraph(_t(obs), est["n"])]
    return out


def _recomendaciones(d, est) -> list:
    out = _seccion("4. Recomendaciones detalladas", est)
    recs = sorted(_g(d, "recomendaciones", []),
                  key=lambda r: ORDEN_PRIORIDAD.index(_g(r, "prioridad")) if _g(r, "prioridad") in ORDEN_PRIORIDAD else 99)
    if not recs:
        return out + [Paragraph("No hay recomendaciones registradas.", est["peq"])]
    for i, r in enumerate(recs, 1):
        prio = _g(r, "prioridad", "")
        color = COLOR_PRIORIDAD.get(prio, "#475569")
        cab = Paragraph(f"<b>{i}. {_t(_g(r, 'problema', ''))}</b>", est["n"])
        sub = Paragraph(f'<font color="{color}"><b>{_t(prio)}</b></font> · {_t(_g(r, "categoria", ""))}', est["peq"])
        cuerpo = []
        for etq, clave in (("Evidencia", "evidencia"), ("Explicación académica", "explicacion"),
                           ("Solución propuesta", "solucion"), ("Ejemplo de mejora", "ejemplo_mejora")):
            txt = _g(r, clave, "")
            if txt:
                cuerpo += [Paragraph(etq, est["etq"]), Paragraph(_t(txt), est["n"])]
        out += [KeepTogether([Spacer(1, 6), cab, sub] + cuerpo[:2]), *cuerpo[2:]]
    return out


def _plan(d, est) -> list:
    out = _seccion("5. Plan de mejora", est)
    recs = sorted(_g(d, "recomendaciones", []),
                  key=lambda r: ORDEN_PRIORIDAD.index(_g(r, "prioridad")) if _g(r, "prioridad") in ORDEN_PRIORIDAD else 99)
    if not recs:
        return out + [Paragraph("No hay acciones registradas.", est["peq"])]
    for i, r in enumerate(recs, 1):
        color = COLOR_PRIORIDAD.get(_g(r, "prioridad", ""), "#475569")
        txt = (f'<b>{i}.</b> <font color="{color}"><b>{_t(_g(r, "prioridad", ""))}</b></font> · '
               f'{_t(_g(r, "categoria", ""))}<br/>{_t(_g(r, "solucion", "") or _g(r, "problema", ""))}')
        out += [Paragraph(txt, est["n"]), Spacer(1, 5)]
    return out


def generar_informe_pdf(detalle: dict) -> bytes:
    """Recibe el mismo diccionario que devuelve GET /evaluations/{id} y devuelve el PDF en bytes."""
    est = _estilos()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=2 * cm, title=f"Informe - {_g(detalle, 'documento_nombre', '')}",
                            author="INVESTIGADOR IA")
    historia = [*_portada(detalle, est), *_resumen(detalle, est), *_rubrica(detalle, est), *_apa(detalle, est),
                *_recomendaciones(detalle, est), *_plan(detalle, est)]
    doc.build(historia, onFirstPage=_pie, onLaterPages=_pie)
    return buf.getvalue()
