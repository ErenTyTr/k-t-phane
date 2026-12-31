from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeller import Kitap, Kullanici, Nusha, Odunc, Rezervasyon
from app.semalar import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    NushaCikti,
    NushaGirdi,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
    RezervasyonGirdi,
)


class KutuphaneServisi:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _commit_veya_409(self, mesaj: str) -> None:
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail=mesaj) from None

    # --- KİTAP İŞLEMLERİ ---
    def kitaplari_listele(
        self,
        kategori: str | None = None,
        q: str | None = None,
        sayfa: int = 1,
        boyut: int = 10,
    ) -> list[KitapCikti]:
        stmt = select(Kitap)
        if kategori:
            stmt = stmt.where(Kitap.kategori == kategori)
        if q and q.strip():
            kalip = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    Kitap.baslik.ilike(kalip),
                    Kitap.yazar.ilike(kalip),
                    Kitap.isbn.ilike(kalip),
                )
            )
        stmt = stmt.order_by(Kitap.id).limit(boyut).offset((sayfa - 1) * boyut)
        kitaplar = self.db.execute(stmt).scalars().all()
        return [KitapCikti.model_validate(k, from_attributes=True) for k in kitaplar]

    def kitap_detay(self, kitap_id: int) -> KitapDetayCikti:
        kitap = self.db.get(Kitap, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nushalar = [
            NushaCikti.model_validate(n, from_attributes=True) for n in kitap.nushalar
        ]
        rafta_sayisi = sum(1 for n in kitap.nushalar if n.durum == "rafta")
        return KitapDetayCikti(
            id=kitap.id,
            baslik=kitap.baslik,
            yazar=kitap.yazar,
            isbn=kitap.isbn,
            yayin_yili=kitap.yayin_yili,
            kategori=kitap.kategori,
            nushalar=nushalar,
            rafta_sayisi=rafta_sayisi,
        )

    def kitap_ekle(self, veri: KitapGirdi) -> KitapCikti:
        kitap = Kitap(**veri.model_dump())
        self.db.add(kitap)
        self._commit_veya_409("Bu ISBN numarası zaten kayıtlı")
        self.db.refresh(kitap)
        return KitapCikti.model_validate(kitap, from_attributes=True)

    def kitap_guncelle(self, kitap_id: int, veri: KitapGirdi) -> KitapCikti:
        kitap = self.db.get(Kitap, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        for alan, deger in veri.model_dump().items():
            setattr(kitap, alan, deger)
        self._commit_veya_409("Bu ISBN numarası başka bir kitapta kayıtlı")
        self.db.refresh(kitap)
        return KitapCikti.model_validate(kitap, from_attributes=True)

    def kitap_sil(self, kitap_id: int) -> None:
        kitap = self.db.get(Kitap, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")

        aktif_sayisi = self.db.scalar(
            select(func.count())
            .select_from(Odunc)
            .join(Nusha, Odunc.nusha_id == Nusha.id)
            .where(Nusha.kitap_id == kitap_id, Odunc.durum == "aktif")
        )
        if aktif_sayisi:
            raise HTTPException(
                status_code=409,
                detail="Aktif ödüncü olan kitap silinemez",
            )

        gecmis_sayisi = self.db.scalar(
            select(func.count())
            .select_from(Odunc)
            .join(Nusha, Odunc.nusha_id == Nusha.id)
            .where(Nusha.kitap_id == kitap_id)
        )
        if gecmis_sayisi:
            raise HTTPException(
                status_code=409,
                detail="Ödünç geçmişi olan kitap silinemez",
            )

        self.db.delete(kitap)
        self.db.commit()

    # --- NÜSHA (FİZİKSEL KOPYA) İŞLEMLERİ ---
    def nusha_ekle(self, kitap_id: int, veri: NushaGirdi) -> NushaCikti:
        kitap = self.db.get(Kitap, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha = Nusha(kitap_id=kitap_id, **veri.model_dump())
        self.db.add(nusha)
        self._commit_veya_409("Bu barkod zaten kayıtlı")
        self.db.refresh(nusha)
        return NushaCikti.model_validate(nusha, from_attributes=True)

    def nusha_guncelle(self, nusha_id: int, veri: NushaGirdi) -> NushaCikti:
        nusha = self.db.get(Nusha, nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if veri.durum != "oduncte":
            aktif_var = self.db.scalar(
                select(func.count())
                .select_from(Odunc)
                .where(Odunc.nusha_id == nusha_id, Odunc.durum == "aktif")
            )
            if aktif_var:
                raise HTTPException(
                    status_code=409,
                    detail="Ödünçteki nüshanın durumu iade almadan değiştirilemez",
                )
        nusha.barkod = veri.barkod
        nusha.durum = veri.durum
        self._commit_veya_409("Bu barkod başka bir nüshada kayıtlı")
        self.db.refresh(nusha)
        return NushaCikti.model_validate(nusha, from_attributes=True)

    def nusha_sil(self, nusha_id: int) -> None:
        nusha = self.db.get(Nusha, nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        aktif_var = self.db.scalar(
            select(func.count())
            .select_from(Odunc)
            .where(Odunc.nusha_id == nusha_id, Odunc.durum == "aktif")
        )
        if aktif_var:
            raise HTTPException(
                status_code=409,
                detail="Aktif ödüncü olan nüsha silinemez",
            )
        gecmis_var = self.db.scalar(
            select(func.count())
            .select_from(Odunc)
            .where(Odunc.nusha_id == nusha_id)
        )
        if gecmis_var:
            raise HTTPException(
                status_code=409,
                detail="Ödünç geçmişi olan nüsha silinemez",
            )
        self.db.delete(nusha)
        self.db.commit()

    # --- ÖDÜNÇ VE İADE İŞLEMLERİ ---
    def aktif_odunc_sayisi(self, kullanici_id: int) -> int:
        stmt = (
            select(func.count())
            .select_from(Odunc)
            .where(Odunc.kullanici_id == kullanici_id, Odunc.durum == "aktif")
        )
        return self.db.scalar(stmt) or 0

    def odunc_ver(self, veri: OduncGirdi) -> OduncCikti:
        nusha = self.db.get(Nusha, veri.nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        kullanici = self.db.get(Kullanici, veri.kullanici_id)
        if kullanici is None:
            raise HTTPException(status_code=404, detail="Üye bulunamadı")
        if nusha.durum != "rafta":
            raise HTTPException(status_code=409, detail="Nüsha rafta değil")
        if self.aktif_odunc_sayisi(veri.kullanici_id) >= 3:
            raise HTTPException(status_code=409, detail="Ödünç limiti dolu (en çok 3)")

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc = Odunc(
            **veri.model_dump(),
            alis_tarihi=simdi.isoformat(),
            son_iade_tarihi=(simdi + timedelta(days=14)).isoformat(),
        )
        self.db.add(odunc)
        self._commit_veya_409("Bu nüsha şu anda zaten ödünçte")
        self.db.refresh(odunc)
        return OduncCikti.model_validate(odunc, from_attributes=True)

    def iade_al(self, odunc_id: int) -> OduncCikti:
        odunc = self.db.get(Odunc, odunc_id)
        if odunc is None:
            raise HTTPException(status_code=404, detail="Ödünç kaydı bulunamadı")
        if odunc.durum != "aktif":
            raise HTTPException(status_code=409, detail="Bu ödünç zaten iade edilmiş")

        odunc.durum = "iade_edildi"
        odunc.iade_tarihi = datetime.now().isoformat()
        odunc.nusha.durum = "rafta"
        self.db.commit()
        self.db.refresh(odunc)
        return OduncCikti.model_validate(odunc, from_attributes=True)

    def oduncleri_listele(self, gecikmis: bool = False) -> list[OduncCikti]:
        stmt = select(Odunc)
        if gecikmis:
            simdi = datetime.now().isoformat()
            stmt = stmt.where(Odunc.durum == "aktif", Odunc.son_iade_tarihi < simdi)
        stmt = stmt.order_by(Odunc.son_iade_tarihi)
        kayitlar = self.db.execute(stmt).scalars().all()
        return [OduncCikti.model_validate(o, from_attributes=True) for o in kayitlar]

    def kullanicinin_oduncleri(self, kullanici_id: int) -> list[OduncCikti]:
        stmt = (
            select(Odunc)
            .where(Odunc.kullanici_id == kullanici_id)
            .order_by(Odunc.alis_tarihi.desc())
        )
        kayitlar = self.db.execute(stmt).scalars().all()
        return [OduncCikti.model_validate(o, from_attributes=True) for o in kayitlar]

    # --- REZERVASYON İŞLEMLERİ ---
    def rezervasyon_ekle(
        self, veri: RezervasyonGirdi, kullanici_id: int
    ) -> RezervasyonCikti:
        kitap = self.db.get(Kitap, veri.kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")

        rafta_sayisi = self.db.scalar(
            select(func.count())
            .select_from(Nusha)
            .where(Nusha.kitap_id == veri.kitap_id, Nusha.durum == "rafta")
        )
        if rafta_sayisi and rafta_sayisi > 0:
            raise HTTPException(
                status_code=409,
                detail="Rafta müsait nüsha varken rezervasyon yapılamaz",
            )

        mevcut = (
            self.db.execute(
                select(Rezervasyon).where(
                    Rezervasyon.kitap_id == veri.kitap_id,
                    Rezervasyon.kullanici_id == kullanici_id,
                    Rezervasyon.durum == "bekliyor",
                )
            )
            .scalars()
            .first()
        )
        if mevcut is not None:
            raise HTTPException(
                status_code=409,
                detail="Bu kitap için zaten aktif rezervasyonunuz var",
            )

        rez = Rezervasyon(
            kitap_id=veri.kitap_id,
            kullanici_id=kullanici_id,
            olusturma_zamani=datetime.now().isoformat(),
            durum="bekliyor",
        )
        self.db.add(rez)
        self.db.commit()
        self.db.refresh(rez)
        return RezervasyonCikti.model_validate(rez, from_attributes=True)

    def rezervasyon_iptal(self, rez_id: int, kullanici_id: int) -> None:
        rez = self.db.get(Rezervasyon, rez_id)
        if rez is None:
            raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
        if rez.kullanici_id != kullanici_id:
            raise HTTPException(
                status_code=403,
                detail="Yalnızca kendi rezervasyonunuzu iptal edebilirsiniz",
            )
        if rez.durum != "bekliyor":
            raise HTTPException(
                status_code=409,
                detail="Bu rezervasyon artık iptal edilemez",
            )
        rez.durum = "iptal"
        self.db.commit()

    def kullanicinin_rezervasyonlari(
        self, kullanici_id: int
    ) -> list[RezervasyonCikti]:
        stmt = (
            select(Rezervasyon)
            .where(Rezervasyon.kullanici_id == kullanici_id)
            .order_by(Rezervasyon.olusturma_zamani.desc())
        )
        kayitlar = self.db.execute(stmt).scalars().all()
        return [
            RezervasyonCikti.model_validate(r, from_attributes=True) for r in kayitlar
        ]
    