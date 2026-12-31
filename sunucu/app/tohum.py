from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import modeller  # noqa: F401
from app.guvenlik import sifre_ozetle
from app.modeller import Kitap, Kullanici, Nusha, Odunc, Rezervasyon
from app.veritabani import Base, OturumOlustur, engine


def kullanici_ekle_yoksa(
    db: Session, kullanici_adi: str, sifre: str, rol: str
) -> Kullanici:
    mevcut = db.execute(
        select(Kullanici).where(Kullanici.kullanici_adi == kullanici_adi)
    ).scalar_one_or_none()
    if mevcut is not None:
        return mevcut
    yeni = Kullanici(
        kullanici_adi=kullanici_adi,
        sifre_ozeti=sifre_ozetle(sifre),
        rol=rol,
    )
    db.add(yeni)
    db.flush()
    return yeni


def tohum_yukle() -> None:
    Base.metadata.create_all(engine)

    with OturumOlustur() as db:
        # 1) Her rolden deneme hesapları (1 kütüphaneci + 2 üye)
        kullanici_ekle_yoksa(db, "gorevli", "sifre1234", "kutuphaneci")
        ayse = kullanici_ekle_yoksa(db, "ayse", "sifre1234", "uye")
        mehmet = kullanici_ekle_yoksa(db, "mehmet", "sifre1234", "uye")

        # 2) 12 örnek kitap (sayfalama ve kategori filtresi hemen denensin diye)
        #    ISBN değerleri test amaçlı benzersiz örnek numaralardır.
        kitap_verileri = [
            ("Suç ve Ceza", "Fyodor Dostoyevski", "9780000000001", 1866, "Roman", ["BRK-101"]),
            ("Temiz Kod", "Robert C. Martin", "9780000000002", 2008, "Bilgisayar", ["BRK-102", "BRK-103"]),
            ("Şeker Portakalı", "Jose Mauro de Vasconcelos", "9780000000003", 1968, "Roman", ["BRK-104"]),
            ("Kürk Mantolu Madonna", "Sabahattin Ali", "9780000000004", 1943, "Roman", ["BRK-105", "BRK-106"]),
            ("Effective Java", "Joshua Bloch", "9780000000005", 2018, "Bilgisayar", ["BRK-107"]),
            ("Designing Data-Intensive Applications", "Martin Kleppmann", "9780000000006", 2017, "Bilgisayar", ["BRK-108"]),
            ("Python Crash Course", "Eric Matthes", "9780000000007", 2019, "Bilgisayar", ["BRK-109"]),
            ("Sapiens", "Yuval Noah Harari", "9780000000008", 2011, "Tarih", ["BRK-110"]),
            ("Nutuk", "Mustafa Kemal Atatürk", "9780000000009", 1927, "Tarih", ["BRK-111"]),
            ("Osmanlı Tarihi", "Halil İnalcık", "9780000000010", 2003, "Tarih", ["BRK-112"]),
            ("Kozmos", "Carl Sagan", "9780000000011", 1980, "Bilim", ["BRK-113"]),
            ("Zamanın Kısa Tarihi", "Stephen Hawking", "9780000000012", 1988, "Bilim", ["BRK-114"]),
        ]

        kitaplar: dict[str, Kitap] = {}
        nushalar: dict[str, Nusha] = {}

        for baslik, yazar, isbn, yil, kategori, barkodlar in kitap_verileri:
            kitap = db.execute(
                select(Kitap).where(Kitap.isbn == isbn)
            ).scalar_one_or_none()
            if kitap is None:
                kitap = Kitap(
                    baslik=baslik,
                    yazar=yazar,
                    isbn=isbn,
                    yayin_yili=yil,
                    kategori=kategori,
                )
                db.add(kitap)
                db.flush()
            kitaplar[isbn] = kitap

            for barkod in barkodlar:
                nusha = db.execute(
                    select(Nusha).where(Nusha.barkod == barkod)
                ).scalar_one_or_none()
                if nusha is None:
                    nusha = Nusha(kitap_id=kitap.id, barkod=barkod, durum="rafta")
                    db.add(nusha)
                    db.flush()
                nushalar[barkod] = nusha

        # 3) Örnek ödünç kayıtları (tablo boşsa ekle)
        if db.execute(select(Odunc)).first() is None:
            simdi = datetime.now()

            # Gecikmiş aktif ödünç (Suç ve Ceza'nın tek nüshası BRK-101 -> rafta 0 kaldı!)
            nushalar["BRK-101"].durum = "oduncte"
            db.add(
                Odunc(
                    nusha_id=nushalar["BRK-101"].id,
                    kullanici_id=ayse.id,
                    alis_tarihi=(simdi - timedelta(days=20)).isoformat(),
                    son_iade_tarihi=(simdi - timedelta(days=6)).isoformat(),
                    durum="aktif",
                )
            )

            # Normal aktif ödünç (Temiz Kod BRK-102 -> mehmet'te, BRK-103 rafta)
            nushalar["BRK-102"].durum = "oduncte"
            db.add(
                Odunc(
                    nusha_id=nushalar["BRK-102"].id,
                    kullanici_id=mehmet.id,
                    alis_tarihi=(simdi - timedelta(days=2)).isoformat(),
                    son_iade_tarihi=(simdi + timedelta(days=12)).isoformat(),
                    durum="aktif",
                )
            )

            # Geçmişte iade edilmiş ödünç (geçmiş kaydın silinmediğini göstermek için)
            db.add(
                Odunc(
                    nusha_id=nushalar["BRK-103"].id,
                    kullanici_id=ayse.id,
                    alis_tarihi=(simdi - timedelta(days=30)).isoformat(),
                    son_iade_tarihi=(simdi - timedelta(days=16)).isoformat(),
                    iade_tarihi=(simdi - timedelta(days=18)).isoformat(),
                    durum="iade_edildi",
                )
            )

        # 4) Örnek rezervasyon (tablo boşsa ekle; Suç ve Ceza rafta olmadığı için geçerli)
        if db.execute(select(Rezervasyon)).first() is None:
            simdi = datetime.now()
            db.add(
                Rezervasyon(
                    kitap_id=kitaplar["9780000000001"].id,
                    kullanici_id=mehmet.id,
                    olusturma_zamani=(simdi - timedelta(days=1)).isoformat(),
                    durum="bekliyor",
                )
            )

        db.commit()

    print("TOHUM VERISI HAZIR!")
    print("Kutuphaneci -> gorevli / sifre1234")
    print("Uyeler      -> ayse / sifre1234  |  mehmet / sifre1234")


if __name__ == "__main__":
    tohum_yukle()