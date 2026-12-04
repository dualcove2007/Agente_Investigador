import json


class FakeProvider:
    """Proveedor de IA falso: responde según el marcador [agente:...] del prompt de sistema."""

    name, model = "fake", "fake-1"

    def __init__(self, respuestas: dict | None = None):
        self.respuestas = respuestas or {}
        self.llamadas: list[tuple[str, list]] = []

    def complete(self, system, messages, max_tokens=None, temperature=0.2):
        self.llamadas.append((system, messages))
        agente = system.split("]")[0].replace("[agente:", "")
        r = self.respuestas.get(agente) or DEFAULTS[agente]
        return r(system, messages) if callable(r) else r


def _j(**kw) -> str:
    return json.dumps(kw, ensure_ascii=False)


DEFAULTS = {
    "criterio": _j(puntuacion=4, justificacion="ok", fortalezas=["f"], debilidades=["d"],
                   evidencia=[{"pagina": 1, "cita": "Texto de prueba suficientemente largo"}],
                   recomendacion="mejorar", nivel_confianza="alta"),
    "criterios": _j(criterios=[
        {"indice": i, "puntuacion": 4, "justificacion": "ok", "fortalezas": ["f"], "debilidades": ["d"],
         "evidencia": [{"pagina": 1, "cita": "Texto de prueba suficientemente largo"}],
         "recomendacion": "mejorar", "nivel_confianza": "alta"} for i in range(1, 7)]),
    "revision": _j(
        metodologia={"puntuacion": 70, "fortalezas": ["f"], "debilidades": ["d"], "faltantes": ["x"],
                     "recomendaciones": [{"categoria": "Metodología", "problema": "p", "prioridad": "alta"}]},
        redaccion={"puntuacion": 70, "fortalezas": ["f"], "debilidades": ["d"], "faltantes": ["x"],
                   "recomendaciones": [{"categoria": "Metodología", "problema": "p", "prioridad": "alta"}]},
        tecnologico={"puntuacion": 70, "fortalezas": ["f"], "debilidades": ["d"], "faltantes": ["x"],
                     "recomendaciones": [{"categoria": "Metodología", "problema": "p", "prioridad": "alta"}]},
        apa={"puntuacion": 60, "hallazgos": [{"categoria": "Citas", "estado": "posible", "descripcion": "algo"}],
             "referencias_observadas": [], "observaciones": "obs"}),
    "area": _j(puntuacion=70, fortalezas=["f"], debilidades=["d"], faltantes=["x"],
               recomendaciones=[{"categoria": "Metodología", "problema": "p", "prioridad": "alta"}]),
    "apa": _j(puntuacion=60, hallazgos=[{"categoria": "Citas", "estado": "posible", "descripcion": "algo"}],
              referencias_observadas=[], observaciones="obs"),
    "sintesis": _j(observaciones_generales="Buen trabajo.", fortalezas=["a"], debilidades=["b"], faltantes=["c"]),
    "chat": "Revisa el planteamiento (pág. 1).",
}
