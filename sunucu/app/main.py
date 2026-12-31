from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import modeller  # noqa: F401  (tablolar Base'e kaydolsun diye)
from app.guvenlik import (
    kutuphaneci_gerekli,
    mevcut_kullanici,
    sifre_dogrula,
    sifre_ozetle,
    token_olustur,
)
from app.modeller import Kullanici
from app.semalar import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    KullaniciCikti,
    KullaniciKayitGirdi,
    NushaCikti,
    NushaGirdi,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
    RezervasyonGirdi,
    TokenCikti,
)
from app.servis import KutuphaneServisi
from app.veritabani import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Kampüs Kütüphanesi API", lifespan=lifespan)

# İleride React ön yüzümüz (localhost:5173) bu sunucuya (127.0.0.1:8000) istek atabilsin diye:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def servis_getir(db: Session = Depends(get_db)) -> KutuphaneServisi:
    return KutuphaneServisi(db)


# --- KİMLİK DOĞRULAMA (/auth) ---
@app.post("/auth/kayit", response_model=KullaniciCikti, status_code=201)
def kayit_ol(veri: KullaniciKayitGirdi, db: Session = Depends(get_db)):
    kullanici_adi = veri.kullanici_adi.strip()
    if len(kullanici_adi) < 3:
        raise HTTPException(
            status_code=422, detail="Kullanıcı adı en az 3 karakter olmalı"
        )

    var_mi = db.execute(
        select(Kullanici).where(Kullanici.kullanici_adi == kullanici_adi)
    ).scalar_one_or_none()
    if var_mi is not None:
        raise HTTPException(status_code=409, detail="Bu kullanıcı adı zaten alınmış")

    # Güvenlik: Kayıt olan herkes her zaman "uye" olur.
    yeni = Kullanici(
        kullanici_adi=kullanici_adi,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="uye",
    )
    db.add(yeni)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Bu kullanıcı adı zaten alınmış"
        ) from None
    db.refresh(yeni)
    return KullaniciCikti.model_validate(yeni, from_attributes=True)


@app.post("/auth/token", response_model=TokenCikti)
def giris_yap(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    kullanici = db.execute(
        select(Kullanici).where(Kullanici.kullanici_adi == form.username)
    ).scalar_one_or_none()
    if kullanici is None or not sifre_dogrula(form.password, kullanici.sifre_ozeti):
        raise HTTPException(
            status_code=401,
            detail="Kullanıcı adı veya şifre hatalı",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = token_olustur(kullanici.id, kullanici.rol)
    return TokenCikti(access_token=token)


@app.get("/auth/ben", response_model=KullaniciCikti)
def ben_kimim(kullanici: Kullanici = Depends(mevcut_kullanici)):
    return KullaniciCikti.model_validate(kullanici, from_attributes=True)


@app.get("/uyeler", response_model=list[KullaniciCikti])
def uyeleri_listele(
    db: Session = Depends(get_db),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    uyeler = db.execute(select(Kullanici).order_by(Kullanici.id)).scalars().all()
    return [KullaniciCikti.model_validate(u, from_attributes=True) for u in uyeler]


# --- KİTAP KATALOĞU ---
@app.get("/kitaplar", response_model=list[KitapCikti])
def kitaplari_listele(
    kategori: str | None = None,
    q: str | None = None,
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=10, ge=1, le=100),
    servis: KutuphaneServisi = Depends(servis_getir),
):
    return servis.kitaplari_listele(kategori=kategori, sayfa=sayfa, boyut=boyut)


@app.get("/kitaplar/{kitap_id}", response_model=KitapDetayCikti)
def kitap_detay(
    kitap_id: int,
    servis: KutuphaneServisi = Depends(servis_getir),
):
    return servis.kitap_detay(kitap_id)


@app.post("/kitaplar", response_model=KitapCikti, status_code=201)
def kitap_ekle(
    veri: KitapGirdi,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.kitap_ekle(veri)


@app.put("/kitaplar/{kitap_id}", response_model=KitapCikti)
def kitap_guncelle(
    kitap_id: int,
    veri: KitapGirdi,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.kitap_guncelle(kitap_id, veri)


@app.delete("/kitaplar/{kitap_id}", status_code=204)
def kitap_sil(
    kitap_id: int,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    servis.kitap_sil(kitap_id)


# --- NÜSHALAR (FİZİKSEL KOPYALAR) ---
@app.post("/kitaplar/{kitap_id}/nushalar", response_model=NushaCikti, status_code=201)
def nusha_ekle(
    kitap_id: int,
    veri: NushaGirdi,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.nusha_ekle(kitap_id, veri)


@app.put("/nushalar/{nusha_id}", response_model=NushaCikti)
def nusha_guncelle(
    nusha_id: int,
    veri: NushaGirdi,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.nusha_guncelle(nusha_id, veri)


@app.delete("/nushalar/{nusha_id}", status_code=204)
def nusha_sil(
    nusha_id: int,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    servis.nusha_sil(nusha_id)


# --- ÖDÜNÇ VE İADE ---
# DİKKAT: /oduncler/benim gibi sabit yollar her zaman /oduncler/{odunc_id}/...
# yollarından ÖNCE yazılmalı; yoksa FastAPI "benim" yazısını sayı (int) sanıp 422 verir!
@app.get("/oduncler/benim", response_model=list[OduncCikti])
def benim_odunclerim(
    kullanici: Kullanici = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(servis_getir),
):
    return servis.kullanicinin_oduncleri(kullanici.id)


@app.get("/oduncler", response_model=list[OduncCikti])
def oduncleri_listele(
    gecikmis: bool = False,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.oduncleri_listele(gecikmis=gecikmis)


@app.post("/oduncler", response_model=OduncCikti, status_code=201)
def odunc_ver(
    veri: OduncGirdi,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.odunc_ver(veri)


@app.post("/oduncler/{odunc_id}/iade", response_model=OduncCikti)
def iade_al(
    odunc_id: int,
    servis: KutuphaneServisi = Depends(servis_getir),
    _: Kullanici = Depends(kutuphaneci_gerekli),
):
    return servis.iade_al(odunc_id)


# --- REZERVASYONLAR ---
@app.get("/rezervasyonlar/benim", response_model=list[RezervasyonCikti])
def benim_rezervasyonlarim(
    kullanici: Kullanici = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(servis_getir),
):
    return servis.kullanicinin_rezervasyonlari(kullanici.id)


@app.post("/rezervasyonlar", response_model=RezervasyonCikti, status_code=201)
def rezervasyon_ekle(
    veri: RezervasyonGirdi,
    kullanici: Kullanici = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(servis_getir),
):
    return servis.rezervasyon_ekle(veri, kullanici.id)


@app.delete("/rezervasyonlar/{rez_id}", status_code=204)
def rezervasyon_iptal(
    rez_id: int,
    kullanici: Kullanici = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(servis_getir),
):
    servis.rezervasyon_iptal(rez_id, kullanici.id)