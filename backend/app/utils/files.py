import os
import re
import uuid
from pathlib import Path

from app.core.config import get_settings


def nombre_seguro(nombre: str) -> str:
    base = os.path.basename(nombre.replace("\\", "/"))
    base = re.sub(r"[^\w.\- ()áéíóúñÁÉÍÓÚÑ]", "_", base).strip() or "documento.pdf"
    return base[:200]


def guardar_pdf(usuario_id: int, contenido: bytes) -> str:
    carpeta = Path(get_settings().upload_dir) / str(usuario_id)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{uuid.uuid4().hex}.pdf"
    ruta.write_bytes(contenido)
    return str(ruta)


def eliminar_seguro(ruta: str) -> None:
    """Sobrescribe el archivo con ceros antes de borrarlo."""
    p = Path(ruta)
    if not p.exists():
        return
    try:
        tam = p.stat().st_size
        with open(p, "r+b") as f:
            f.write(b"\x00" * tam)
            f.flush()
            os.fsync(f.fileno())
    finally:
        p.unlink(missing_ok=True)
