from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class TabanModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


# --- Kimlik Doğrulama (Kullanıcı) ---
class KullaniciKayitGirdi(TabanModel):
    kullanici_adi: str = Field(min_length=3, max_length=32)
    sifre: str = Field(min_length=6, max_length=64)


class KullaniciCikti(TabanModel):
    id: int
    kullanici_adi: str
    rol: str


class TokenCikti(BaseModel):
    # DİKKAT: TabanModel değil BaseModel! Çünkü OAuth2 standardı ve /docs ekranı
    # burada camelCase (accessToken) değil özellikle snake_case (access_token) bekler.
    access_token: str
    token_type: str = "bearer"


# --- Nüsha (Fiziksel Kopya) ---
class NushaGirdi(TabanModel):
    barkod: str = Field(min_length=3, max_length=50)
    durum: Literal["rafta", "oduncte", "kayip"] = "rafta"


class NushaCikti(TabanModel):
    id: int
    kitap_id: int
    barkod: str
    durum: str


# --- Kitap ---
class KitapGirdi(TabanModel):
    baslik: str = Field(min_length=1, max_length=200)
    yazar: str = Field(min_length=1, max_length=120)
    isbn: str = Field(min_length=10, max_length=20)
    yayin_yili: int = Field(ge=1450, le=2030)
    kategori: str = Field(min_length=1, max_length=60)


class KitapCikti(TabanModel):
    id: int
    baslik: str
    yazar: str
    isbn: str
    yayin_yili: int
    kategori: str


class KitapDetayCikti(KitapCikti):
    nushalar: list[NushaCikti]
    rafta_sayisi: int


# --- Ödünç ---
class OduncGirdi(TabanModel):
    nusha_id: int = Field(gt=0)
    kullanici_id: int = Field(gt=0)


class OduncCikti(TabanModel):
    id: int
    nusha_id: int
    kullanici_id: int
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None = None
    durum: str


# --- Rezervasyon ---
class RezervasyonGirdi(TabanModel):
    kitap_id: int = Field(gt=0)


class RezervasyonCikti(TabanModel):
    id: int
    kitap_id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: str