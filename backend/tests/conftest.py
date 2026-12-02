import os
import shutil
import tempfile

# Estas variables deben fijarse ANTES de importar la aplicación
_tmp = tempfile.mkdtemp()
TEST_PG = os.environ.get("TEST_DATABASE_URL")
os.environ["DATABASE_URL"] = TEST_PG or f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["AUTH_RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-0123456789-abcdef"
os.environ["OCR_LANG"] = "eng"

import pymupdf  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402,F401
from app.database.base import Base  # noqa: E402
from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.utils import rate_limit  # noqa: E402


@pytest.fixture(autouse=True)
def base_limpia():
    rate_limit.reiniciar()
    shutil.rmtree(os.environ["UPLOAD_DIR"], ignore_errors=True)  # cada prueba parte sin archivos
    if TEST_PG:  # esquema creado con Alembic: solo se vacían las tablas
        with engine.begin() as c:
            tablas = ", ".join(Base.metadata.tables)
            c.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))
    else:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def _registrar(client, correo="ana@example.com", nombre="Ana"):
    r = client.post("/api/v1/auth/register", json={"nombre": nombre, "correo": correo, "contrasena": "ClaveSegura123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return _registrar(client)


@pytest.fixture
def auth2(client):
    return _registrar(client, "luis@example.com", "Luis")


def hacer_pdf(paginas: list[list[tuple[str, float]]], **kw) -> bytes:
    """Crea un PDF: cada página es una lista de (texto, tamaño). Tamaño >=16 se dibuja en negrita."""
    doc = pymupdf.open()
    for lineas in paginas:
        page = doc.new_page()
        y = 72
        for texto, tam in lineas:
            page.insert_text((72, y), texto, fontsize=tam, fontname="hebo" if tam >= 16 else "helv")
            y += tam * 1.9
    return doc.tobytes(**kw)


@pytest.fixture
def pdf_tesis() -> bytes:
    cuerpo = lambda n: [(f"Este es el parrafo numero {n} del documento de prueba academico.", 11)] * 5  # noqa: E731
    return hacer_pdf([
        [("Introducción", 18)] + cuerpo(1) + [("Planteamiento del problema", 18)] + cuerpo(2),
        [("Objetivos", 18)] + cuerpo(3) + [("Metodología", 18)] + cuerpo(4),
        [("Conclusiones", 18)] + cuerpo(5) + [("Referencias", 18)] + cuerpo(6),
    ])
