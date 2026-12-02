import os
import shutil
from pathlib import Path

import pymupdf
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models import Documento, DocumentoChunk
from tests.conftest import hacer_pdf

D = "/api/v1/documents"


def subir(client, headers, contenido, nombre="tesis.pdf", tipo="application/pdf"):
    return client.post(D, headers=headers, files={"file": (nombre, contenido, tipo)})


def test_requiere_autenticacion(client, pdf_tesis):
    assert subir(client, {}, pdf_tesis).status_code == 401
    assert client.get(D).status_code == 401


def test_subida_valida_extrae_estructura_y_fragmentos(client, auth, pdf_tesis):
    r = subir(client, auth, pdf_tesis)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["num_paginas"] == 3 and doc["estado_procesamiento"] == "listo" and doc["requiere_ocr"] is False

    det = client.get(f"{D}/{doc['id']}", headers=auth).json()
    titulos = [s["title"] for s in det["secciones"]]
    for esperado in ["Introducción", "Planteamiento del problema", "Objetivos", "Metodología", "Conclusiones", "Referencias"]:
        assert esperado in titulos, titulos
    assert all(s["page"] >= 1 for s in det["secciones"])

    chunks = client.get(f"{D}/{doc['id']}/chunks", headers=auth).json()
    assert det["num_chunks"] == len(chunks) > 0
    metodologia = [c for c in chunks if c["seccion"] == "Metodología"]
    assert metodologia and metodologia[0]["pagina_inicio"] == 2
    assert all(c["pagina_fin"] >= c["pagina_inicio"] and c["texto"].strip() for c in chunks)
    # un fragmento no mezcla dos secciones: el texto de "Conclusiones" no aparece en uno de "Metodología"
    assert not any("Conclusiones" in c["texto"] for c in metodologia)


def test_archivo_guardado_en_disco(client, auth, pdf_tesis):
    doc = subir(client, auth, pdf_tesis).json()
    with SessionLocal() as db:
        ruta = db.get(Documento, doc["id"]).ruta_archivo
    assert Path(ruta).read_bytes() == pdf_tesis


@pytest.mark.parametrize("nombre,contenido,esperado", [
    ("notas.txt", b"hola mundo", 400),
    ("vacio.pdf", b"", 400),
    ("falso.pdf", b"esto no es un pdf" * 10, 400),
    ("roto.pdf", b"%PDF-1.4\nbasura basura basura\n%%EOF", 400),
])
def test_rechaza_archivos_invalidos(client, auth, nombre, contenido, esperado):
    assert subir(client, auth, contenido, nombre).status_code == esperado
    assert client.get(D, headers=auth).json() == []


def test_rechaza_demasiado_grande(client, auth, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_mb", 1)
    assert subir(client, auth, b"%PDF-1.4" + b"0" * (1024 * 1024 + 10)).status_code == 413


def test_rechaza_pdf_con_contrasena(client, auth):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "secreto " * 10)
    cifrado = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="a", owner_pw="b")
    r = subir(client, auth, cifrado)
    assert r.status_code == 400 and "contraseña" in r.json()["detail"]


def test_pdf_en_blanco_se_rechaza_sin_dejar_rastro(client, auth):
    vacio = hacer_pdf([[]])
    r = subir(client, auth, vacio)
    assert r.status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Documento)) == 0
    carpeta = Path(get_settings().upload_dir)
    assert not list(carpeta.rglob("*.pdf"))


def test_nombre_de_archivo_se_sanea(client, auth, pdf_tesis):
    doc = subir(client, auth, pdf_tesis, nombre="../../etc/passwd.pdf").json()
    assert doc["nombre_archivo"] == "passwd.pdf"


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract no instalado")
def test_pdf_escaneado_usa_ocr(client, auth):
    origen = hacer_pdf([[("Introduction", 28), ("This research studies rural delivery routes", 22),
                         ("and mobile applications for small stores", 22)]])
    pix = pymupdf.open(stream=origen, filetype="pdf")[0].get_pixmap(dpi=200)
    escaneado = pymupdf.open()
    escaneado.new_page(width=pix.width, height=pix.height).insert_image(pymupdf.Rect(0, 0, pix.width, pix.height), pixmap=pix)
    doc = subir(client, auth, escaneado.tobytes()).json()
    assert doc["requiere_ocr"] is True
    texto = " ".join(c["texto"] for c in client.get(f"{D}/{doc['id']}/chunks", headers=auth).json()).lower()
    assert "rural" in texto and "delivery" in texto


def test_aislamiento_entre_usuarios(client, auth, auth2, pdf_tesis):
    doc = subir(client, auth, pdf_tesis).json()
    assert client.get(f"{D}/{doc['id']}", headers=auth2).status_code == 404
    assert client.get(f"{D}/{doc['id']}/chunks", headers=auth2).status_code == 404
    assert client.delete(f"{D}/{doc['id']}", headers=auth2).status_code == 404
    assert client.get(D, headers=auth2).json() == []
    assert len(client.get(D, headers=auth).json()) == 1


def test_eliminar_borra_archivo_y_fragmentos(client, auth, pdf_tesis):
    doc = subir(client, auth, pdf_tesis).json()
    with SessionLocal() as db:
        ruta = db.get(Documento, doc["id"]).ruta_archivo
    assert os.path.exists(ruta)
    assert client.delete(f"{D}/{doc['id']}", headers=auth).status_code == 204
    assert not os.path.exists(ruta)
    assert client.get(f"{D}/{doc['id']}", headers=auth).status_code == 404
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(DocumentoChunk)) == 0
