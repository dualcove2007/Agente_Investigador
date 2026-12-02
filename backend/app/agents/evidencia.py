"""Anti-alucinación: una cita solo se conserva si aparece realmente en los fragmentos entregados."""
import re

from app.agents.schemas import Evidencia


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t.lower()).strip(" \"'“”«».")


def verificar_evidencia(evidencias: list[Evidencia], chunks) -> tuple[list[dict], int]:
    """Devuelve (evidencias verificadas con su página real, cuántas se descartaron)."""
    textos = [(c, _norm(c.texto)) for c in chunks]
    ok, descartadas = [], 0
    for ev in evidencias:
        cita = _norm(ev.cita)
        if len(cita) < 8:
            descartadas += 1
            continue
        for c, t in textos:
            if cita in t:
                ok.append({"pagina": c.pagina_inicio, "cita": ev.cita.strip()})
                break
        else:
            descartadas += 1
    return ok, descartadas
