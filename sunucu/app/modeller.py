from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class Kullanici(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(unique=True, index=True)
    sifre_ozeti: Mapped[str]
    rol: Mapped[str] = mapped_column(default="uye")  # "uye" veya "kutuphaneci"

    oduncler: Mapped[list["Odunc"]] = relationship(back_populates="kullanici")
    rezervasyonlar: Mapped[list["Rezervasyon"]] = relationship(back_populates="kullanici")


class Kitap(Base):
    __tablename__ = "kitaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str]
    yazar: Mapped[str]
    isbn: Mapped[str] = mapped_column(unique=True)
    yayin_yili: Mapped[int]
    kategori: Mapped[str] = mapped_column(index=True)

    nushalar: Mapped[list["Nusha"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )
    rezervasyonlar: Mapped[list["Rezervasyon"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )


class Nusha(Base):
    __tablename__ = "nushalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    barkod: Mapped[str] = mapped_column(unique=True)
    durum: Mapped[str] = mapped_column(default="rafta")  # "rafta", "oduncte", "kayip"

    kitap: Mapped["Kitap"] = relationship(back_populates="nushalar")
    oduncler: Mapped[list["Odunc"]] = relationship(back_populates="nusha")


class Odunc(Base):
    __tablename__ = "oduncler"

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nushalar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    alis_tarihi: Mapped[str]
    son_iade_tarihi: Mapped[str]
    iade_tarihi: Mapped[str | None] = mapped_column(default=None)
    durum: Mapped[str] = mapped_column(default="aktif")  # "aktif" veya "iade_edildi"

    nusha: Mapped["Nusha"] = relationship(back_populates="oduncler")
    kullanici: Mapped["Kullanici"] = relationship(back_populates="oduncler")


Index(
    "ux_oduncler_aktif_nusha",
    Odunc.nusha_id,
    unique=True,
    sqlite_where=(Odunc.durum == "aktif"),
)


class Rezervasyon(Base):
    __tablename__ = "rezervasyonlar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    olusturma_zamani: Mapped[str]
    durum: Mapped[str] = mapped_column(default="bekliyor")  # bekliyor/hazir/iptal/tamamlandi

    kitap: Mapped["Kitap"] = relationship(back_populates="rezervasyonlar")
    kullanici: Mapped["Kullanici"] = relationship(back_populates="rezervasyonlar")