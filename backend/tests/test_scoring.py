import pytest

from app.evaluators.scoring import ItemNota, calcular_nota


def test_nota_ponderada_ejemplo_del_frontend():
    items = [ItemNota(4, 5, 20), ItemNota(3.5, 5, 15), ItemNota(3, 5, 10),
             ItemNota(3, 5, 15), ItemNota(3.5, 5, 25), ItemNota(4, 5, 15)]
    nota, pct = calcular_nota(items, 0, 5)
    assert nota == pytest.approx(3.55) and pct == pytest.approx(71)


def test_cambio_de_escala():
    items = [ItemNota(5, 10, 50), ItemNota(10, 10, 50)]
    assert calcular_nota(items, 0, 100)[0] == pytest.approx(75)
    assert calcular_nota(items, 1, 5)[0] == pytest.approx(4.0)


def test_no_es_promedio_simple():
    items = [ItemNota(5, 5, 90), ItemNota(0, 5, 10)]
    assert calcular_nota(items)[1] == pytest.approx(90)  # el promedio simple daría 50


def test_puntuacion_fuera_de_rango_se_acota():
    assert calcular_nota([ItemNota(9, 5, 100)])[1] == pytest.approx(100)
    assert calcular_nota([ItemNota(-3, 5, 100)])[1] == pytest.approx(0)


def test_entradas_invalidas():
    with pytest.raises(ValueError):
        calcular_nota([])
    with pytest.raises(ValueError):
        calcular_nota([ItemNota(1, 5, 0)])
    with pytest.raises(ValueError):
        calcular_nota([ItemNota(1, 0, 50)])
