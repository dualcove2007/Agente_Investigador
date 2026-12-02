R = "/api/v1/rubrics"

RUBRICA = {
    "nombre": "Rúbrica anteproyecto",
    "escala_min": 0,
    "escala_max": 5,
    "criterios": [
        {"nombre_criterio": "Problema", "ponderacion": 40, "puntuacion_maxima": 5},
        {"nombre_criterio": "Objetivos", "ponderacion": 30},
        {"nombre_criterio": "Metodología", "descripcion": "Coherente", "ponderacion": 30},
    ],
}


def test_crear_listar_obtener(client, auth):
    r = client.post(R, json=RUBRICA, headers=auth)
    assert r.status_code == 201
    rid = r.json()["id"]
    assert len(r.json()["criterios"]) == 3 and r.json()["origen"] == "manual"
    assert len(client.get(R, headers=auth).json()) == 1
    assert client.get(f"{R}/{rid}", headers=auth).json()["nombre"] == "Rúbrica anteproyecto"


def test_ponderaciones_deben_sumar_100(client, auth):
    mala = {**RUBRICA, "criterios": [{"nombre_criterio": "A", "ponderacion": 50}, {"nombre_criterio": "B", "ponderacion": 30}]}
    r = client.post(R, json=mala, headers=auth)
    assert r.status_code == 422 and "100" in r.text


def test_validaciones(client, auth):
    assert client.post(R, json={**RUBRICA, "escala_max": 0}, headers=auth).status_code == 422
    assert client.post(R, json={**RUBRICA, "criterios": []}, headers=auth).status_code == 422
    c = [{"nombre_criterio": "A", "ponderacion": 150}]
    assert client.post(R, json={**RUBRICA, "criterios": c}, headers=auth).status_code == 422


def test_actualizar_reemplaza_criterios(client, auth):
    rid = client.post(R, json=RUBRICA, headers=auth).json()["id"]
    nueva = {**RUBRICA, "nombre": "v2", "criterios": [{"nombre_criterio": "Único", "ponderacion": 100}]}
    r = client.put(f"{R}/{rid}", json=nueva, headers=auth)
    assert r.status_code == 200 and r.json()["nombre"] == "v2"
    assert [c["nombre_criterio"] for c in client.get(f"{R}/{rid}", headers=auth).json()["criterios"]] == ["Único"]


def test_eliminar_y_aislamiento(client, auth, auth2):
    rid = client.post(R, json=RUBRICA, headers=auth).json()["id"]
    assert client.get(f"{R}/{rid}", headers=auth2).status_code == 404
    assert client.put(f"{R}/{rid}", json=RUBRICA, headers=auth2).status_code == 404
    assert client.delete(f"{R}/{rid}", headers=auth2).status_code == 404
    assert client.get(R, headers=auth2).json() == []
    assert client.delete(f"{R}/{rid}", headers=auth).status_code == 204
    assert client.get(f"{R}/{rid}", headers=auth).status_code == 404


def test_requiere_autenticacion(client):
    assert client.get(R).status_code == 401
    assert client.post(R, json=RUBRICA).status_code == 401
