from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.ayarlar import ayarlar
from app.modeller import Kullanici
from app.veritabani import get_db

oauth2_sema = OAuth2PasswordBearer(tokenUrl="/auth/token")


def sifre_ozetle(sifre: str) -> str:
    tuz = bcrypt.gensalt()
    return bcrypt.hashpw(sifre.encode("utf-8"), tuz).decode("utf-8")


def sifre_dogrula(sifre: str, sifre_ozeti: str) -> bool:
    return bcrypt.checkpw(sifre.encode("utf-8"), sifre_ozeti.encode("utf-8"))


def token_olustur(kullanici_id: int, rol: str) -> str:
    simdi = datetime.now(timezone.utc)
    yuk = {
        "sub": str(kullanici_id),
        "rol": rol,
        "exp": simdi + timedelta(minutes=ayarlar.token_dakika),
    }
    return jwt.encode(yuk, ayarlar.secret_key, algorithm=ayarlar.algoritma)


def mevcut_kullanici(
    token: str = Depends(oauth2_sema),
    db: Session = Depends(get_db),
) -> Kullanici:
    kimlik_hatasi = HTTPException(
        status_code=401,
        detail="Geçersiz veya süresi dolmuş oturum",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        yuk = jwt.decode(
            token,
            ayarlar.secret_key,
            algorithms=[ayarlar.algoritma],
        )
        kullanici_id = int(yuk["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise kimlik_hatasi from None

    kullanici = db.get(Kullanici, kullanici_id)
    if kullanici is None:
        raise kimlik_hatasi
    return kullanici


def kutuphaneci_gerekli(
    kullanici: Kullanici = Depends(mevcut_kullanici),
) -> Kullanici:
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(
            status_code=403,
            detail="Bu işlem için kütüphaneci yetkisi gerekli",
        )
    return kullanici