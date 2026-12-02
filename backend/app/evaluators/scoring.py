from dataclasses import dataclass


@dataclass
class ItemNota:
    puntuacion: float
    maximo: float
    ponderacion: float  # porcentaje (la suma esperada es 100)


def calcular_nota(items: list[ItemNota], escala_min: float = 0, escala_max: float = 5) -> tuple[float, float]:
    """Nota final = Σ (puntuación/máximo × ponderación) / Σ ponderación, llevada a la escala.

    Devuelve (nota_en_escala, porcentaje_de_cumplimiento).
    """
    if not items:
        raise ValueError("Se necesita al menos un criterio.")
    total_pond = sum(i.ponderacion for i in items)
    if total_pond <= 0:
        raise ValueError("La suma de ponderaciones debe ser mayor que 0.")
    fraccion = 0.0
    for i in items:
        if i.maximo <= 0:
            raise ValueError("La puntuación máxima debe ser mayor que 0.")
        p = min(max(i.puntuacion, 0), i.maximo)  # se acota al rango válido
        fraccion += (p / i.maximo) * i.ponderacion
    fraccion /= total_pond
    return escala_min + fraccion * (escala_max - escala_min), fraccion * 100
