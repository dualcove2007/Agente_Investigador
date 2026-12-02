from sqlalchemy import select

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models import EventoAuditoria, Usuario

R = "/api/v1/auth"


def test_registro_y_login(client):
    r = client.post(f"{R}/register", json={"nombre": "Ana", "correo": "Ana@Example.com", "contrasena": "ClaveSegura123"})
    assert r.status_code == 201
    body = r.json()
    assert body["usuario"]["correo"] == "ana@example.com"  # se normaliza a minúsculas
    assert "contrasena" not in str(body) and "hash" not in str(body)
    r = client.post(f"{R}/login", json={"correo": "ana@example.com", "contrasena": "ClaveSegura123"})
    assert r.status_code == 200 and r.json()["access_token"]


def test_contrasena_se_guarda_con_hash(client):
    client.post(f"{R}/register", json={"nombre": "Ana", "correo": "a@example.com", "contrasena": "ClaveSegura123"})
    with SessionLocal() as db:
        u = db.scalar(select(Usuario))
        assert u.contrasena_hash.startswith("$argon2") and "ClaveSegura123" not in u.contrasena_hash


def test_registro_duplicado_y_datos_invalidos(client, auth):
    assert client.post(f"{R}/register", json={"nombre": "Otra", "correo": "ana@example.com", "contrasena": "ClaveSegura123"}).status_code == 409
    assert client.post(f"{R}/register", json={"nombre": "X", "correo": "x@example.com", "contrasena": "corta"}).status_code == 422
    assert client.post(f"{R}/register", json={"nombre": "Xy", "correo": "no-es-correo", "contrasena": "ClaveSegura123"}).status_code == 422


def test_login_incorrecto(client, auth):
    assert client.post(f"{R}/login", json={"correo": "ana@example.com", "contrasena": "mala"}).status_code == 401
    assert client.post(f"{R}/login", json={"correo": "nadie@example.com", "contrasena": "ClaveSegura123"}).status_code == 401
    with SessionLocal() as db:
        assert db.scalars(select(EventoAuditoria).where(EventoAuditoria.accion == "login_fallido")).all()


def test_me_requiere_token(client, auth):
    assert client.get(f"{R}/me").status_code == 401
    assert client.get(f"{R}/me", headers={"Authorization": "Bearer basura"}).status_code == 401
    assert client.get(f"{R}/me", headers=auth).json()["correo"] == "ana@example.com"


def test_limite_de_intentos(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_rate_limit_per_minute", 3)
    codigos = [client.post(f"{R}/login", json={"correo": "a@example.com", "contrasena": "x"}).status_code for _ in range(5)]
    assert codigos[:3] == [401, 401, 401] and codigos[3:] == [429, 429]
