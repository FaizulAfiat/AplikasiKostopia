from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import jwt
from app.core.config import settings
from app.core.database import get_db
from app.models.domain import User
from app.models.domain import PeranPengguna

# Menentukan dari mana token diambil (header Authorization, URL login di bawah)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

# Dependency untuk memvalidasi token dan mengambil user yang login; error 401 jika token tidak valid
def _user_dari_token(token: str | None, db: Session) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesi tidak valid atau sudah berakhir",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    return user


def get_validasi_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    return _user_dari_token(token, db)


def get_validasi_user_file(
    token_header: str | None = Depends(oauth2_scheme),
    token: str | None = Query(default=None, description="Token untuk <img> atau tautan unduhan"),
    db: Session = Depends(get_db),
) -> User:
    """Selain header Authorization, file unggahan boleh diakses lewat ?token= agar bisa dirender <img>."""
    return _user_dari_token(token_header or token, db)

def get_pemilik_saja(current_user=Depends(get_validasi_user)):
    # Tolak akses jika bukan pemilik
    if current_user.peran != PeranPengguna.pemilik:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: Hanya Pemilik yang dapat mengakses fitur ini"
        )
    return current_user

def get_penghuni_saja(current_user=Depends(get_validasi_user)):
    # Tolak akses jika bukan penghuni
    if current_user.peran != PeranPengguna.penghuni:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: Hanya Penghuni yang dapat melakukan aksi ini"
        )
    return current_user
