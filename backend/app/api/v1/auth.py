from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models import Usuario
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.utils.audit import registrar
from app.utils.rate_limit import limitar_auth

router = APIRouter(prefix="/auth", tags=["autenticación"])

# Hash de relleno para que login tarde igual exista o no el correo
_DUMMY = hash_password("relleno-no-valido")


@router.post("/register", response_model=TokenOut, status_code=201, dependencies=[Depends(limitar_auth)])
def register(data: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if db.scalar(select(Usuario).where(Usuario.correo == data.correo)):
        raise HTTPException(409, "Ya existe una cuenta con ese correo.")
    user = Usuario(nombre=data.nombre.strip(), correo=data.correo, contrasena_hash=hash_password(data.contrasena))
    db.add(user)
    db.commit()
    db.refresh(user)
    registrar(db, "registro", request, user.id)
    return TokenOut(access_token=create_access_token(user.id), usuario=user)


@router.post("/login", response_model=TokenOut, dependencies=[Depends(limitar_auth)])
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(Usuario).where(Usuario.correo == data.correo))
    ok = verify_password(data.contrasena, user.contrasena_hash if user else _DUMMY)
    if not user or not ok:
        registrar(db, "login_fallido", request, None, correo=data.correo)
        raise HTTPException(401, "Correo o contraseña incorrectos.")
    registrar(db, "login", request, user.id)
    return TokenOut(access_token=create_access_token(user.id), usuario=user)


@router.get("/me", response_model=UserOut)
def me(user: Usuario = Depends(get_current_user)):
    return user
