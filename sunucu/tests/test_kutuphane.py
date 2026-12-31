from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.guvenlik import sifre_ozetle
from app.main import app
from app.modeller import Kitap, Kullanici, Nusha, Odunc
from app.veritabani import Base, get_db


@pytest.fixture()
def test_ortami(tmp_path):
    # Her test kendi tertemiz gecici SQLite dosyasini kullanir;
    # boylece gercek kutuphane.db dosyan hic bozulmaz.
    db_yolu = (tmp_path / "test.db").as_posix()
    test_engine = create_engine(
        f"sqlite:///{db_yolu}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def yabanci_anahtar_ac(dbapi_connection, connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(test_engine)
    TestOturum = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)

    def override_get_db():
        db = TestOturum()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestOturum() as db:
        gorevli = Kullanici(
            kullanici_adi="gorevli",
            sifre_ozeti=sifre_ozetle("sifre1234"),
            rol="kutuphaneci",
        )
        ayse = Kullanici(
            kullanici_adi="ayse",
            sifre_ozeti=sifre_ozetle("sifre1234"),
            rol="uye",
        )
        mehmet = Kullanici(
            kullanici_adi="mehmet",
            sifre_ozeti=sifre_ozetle("sifre1234"),
            rol="uye",
        )
        db.add_all([gorevli, ayse, mehmet])
        db.commit()
        veri = {
            "gorevli_id": gorevli.id,
            "ayse_id": ayse.id,
            "mehmet_id": mehmet.id,
        }

    yield TestClient(app), TestOturum, veri

    app.dependency_overrides.clear()
    test_engine.dispose()


def token_al(client: TestClient, kullanici_adi: str, sifre: str = "sifre1234") -> str:
    # OAuth2 girisi JSON degil form verisi (data=...) bekler.
    yanit = client.post(
        "/auth/token",
        data={"username": kullanici_adi, "password": sifre},
    )
    assert yanit.status_code == 200
    return yanit.json()["access_token"]


def baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def kitap_olustur(
    client: TestClient,
    token: str,
    baslik_adi: str = "Deneme Kitap",
    isbn: str = "9781111111111",
    kategori: str = "Roman",
) -> dict:
    yanit = client.post(
        "/kitaplar",
        json={
            "baslik": baslik_adi,
            "yazar": "Test Yazar",
            "isbn": isbn,
            "yayinYili": 2024,
            "kategori": kategori,
        },
        headers=baslik(token),
    )
    assert yanit.status_code == 201
    return yanit.json()


def nusha_olustur(
    client: TestClient, token: str, kitap_id: int, barkod: str
) -> dict:
    yanit = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": barkod, "durum": "rafta"},
        headers=baslik(token),
    )
    assert yanit.status_code == 201
    return yanit.json()


# --- 1) KATALOG, FİLTRE VE SAYFALAMA TESTLERİ ---
def test_ziyaretci_katalogu_gorur_200(test_ortami):
    client, _, _ = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap_olustur(client, t_gor, "Suç ve Ceza", "9780000000101", "Roman")

    yanit = client.get("/kitaplar")
    assert yanit.status_code == 200
    veri = yanit.json()
    assert len(veri) == 1
    assert veri[0]["yayinYili"] == 2024  # camelCase kontrolu


def test_kategori_filtresi_ve_sayfalama(test_ortami):
    client, _, _ = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap_olustur(client, t_gor, "Roman 1", "9780000000201", "Roman")
    kitap_olustur(client, t_gor, "Roman 2", "9780000000202", "Roman")
    kitap_olustur(client, t_gor, "Roman 3", "9780000000203", "Roman")
    kitap_olustur(client, t_gor, "Bilim 1", "9780000000204", "Bilim")

    sayfa1 = client.get("/kitaplar?kategori=Roman&sayfa=1&boyut=2")
    assert sayfa1.status_code == 200
    assert len(sayfa1.json()) == 2
    assert all(k["kategori"] == "Roman" for k in sayfa1.json())

    sayfa2 = client.get("/kitaplar?kategori=Roman&sayfa=2&boyut=2")
    assert sayfa2.status_code == 200
    assert len(sayfa2.json()) == 1
    assert sayfa2.json()[0]["id"] not in {k["id"] for k in sayfa1.json()}


def test_kitap_detay_ve_olmayan_kitap_404(test_ortami):
    client, _, _ = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap = kitap_olustur(client, t_gor)
    nusha_olustur(client, t_gor, kitap["id"], "BRK-A1")
    nusha_olustur(client, t_gor, kitap["id"], "BRK-A2")

    detay = client.get(f"/kitaplar/{kitap['id']}")
    assert detay.status_code == 200
    assert detay.json()["raftaSayisi"] == 2
    assert len(detay.json()["nushalar"]) == 2

    yok = client.get("/kitaplar/99999")
    assert yok.status_code == 404


# --- 2) KİMLİK DOĞRULAMA VE YETKİ TESTLERİ (401 / 403) ---
def test_kayit_her_zaman_uye_olur_ve_sifre_donmez(test_ortami):
    client, _, _ = test_ortami
    yanit = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "yeniuye",
            "sifre": "guclu1234",
            "rol": "kutuphaneci",  # saldirgan rol yukseltmeyi deniyor
        },
    )
    assert yanit.status_code == 201
    govde = yanit.json()
    assert govde["rol"] == "uye"
    assert "sifre" not in govde
    assert "sifreOzeti" not in govde


def test_hatali_giris_401(test_ortami):
    client, _, _ = test_ortami
    yanit = client.post(
        "/auth/token",
        data={"username": "ayse", "password": "yanlis_sifre"},
    )
    assert yanit.status_code == 401


def test_tokensiz_istekler_401(test_ortami):
    client, _, _ = test_ortami
    assert client.get("/auth/ben").status_code == 401
    assert client.get("/oduncler/benim").status_code == 401
    assert client.post("/rezervasyonlar", json={"kitapId": 1}).status_code == 401
    assert client.post("/kitaplar", json={}).status_code == 401


def test_uye_kitap_ekleyemez_403(test_ortami):
    client, _, _ = test_ortami
    t_ayse = token_al(client, "ayse")
    yanit = client.post(
        "/kitaplar",
        json={
            "baslik": "Yasak Kitap",
            "yazar": "Biri",
            "isbn": "9780000000301",
            "yayinYili": 2020,
            "kategori": "Roman",
        },
        headers=baslik(t_ayse),
    )
    assert yanit.status_code == 403


def test_uye_kutuphaneci_rotalarina_erisemez_403(test_ortami):
    client, _, veri = test_ortami
    t_ayse = token_al(client, "ayse")
    assert client.get("/uyeler", headers=baslik(t_ayse)).status_code == 403
    assert client.get("/oduncler", headers=baslik(t_ayse)).status_code == 403
    assert (
        client.post(
            "/oduncler",
            json={"nushaId": 1, "kullaniciId": veri["ayse_id"]},
            headers=baslik(t_ayse),
        ).status_code
        == 403
    )


# --- 3) KİTAP VE NÜSHA KURALLARI ---
def test_kutuphaneci_kitap_ve_nusha_ekler_ve_tekrar_409(test_ortami):
    client, _, _ = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap = kitap_olustur(client, t_gor, isbn="9780000000401")
    nusha_olustur(client, t_gor, kitap["id"], "BRK-401")

    # Ayni ISBN tekrar eklenemez
    ayni_isbn = client.post(
        "/kitaplar",
        json={
            "baslik": "Baska Kitap",
            "yazar": "Biri",
            "isbn": "9780000000401",
            "yayinYili": 2021,
            "kategori": "Roman",
        },
        headers=baslik(t_gor),
    )
    assert ayni_isbn.status_code == 409

    # Ayni barkod tekrar eklenemez
    ayni_barkod = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": "BRK-401", "durum": "rafta"},
        headers=baslik(t_gor),
    )
    assert ayni_barkod.status_code == 409


# --- 4) ÖDÜNÇ, İADE, LİMİT VE KISMİ İNDEKS TESTLERİ ---
def test_odunc_ver_ve_iade_al_dongusu(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")
    t_ayse = token_al(client, "ayse")

    kitap = kitap_olustur(client, t_gor, isbn="9780000000501")
    nusha = nusha_olustur(client, t_gor, kitap["id"], "BRK-501")

    # Odunc ver
    odunc_yanit = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )
    assert odunc_yanit.status_code == 201
    odunc = odunc_yanit.json()
    assert odunc["durum"] == "aktif"
    assert odunc["iadeTarihi"] is None

    # Uye kendi oduncunu /oduncler/benim ile gorur
    benim = client.get("/oduncler/benim", headers=baslik(t_ayse))
    assert benim.status_code == 200
    assert len(benim.json()) == 1
    assert benim.json()[0]["id"] == odunc["id"]

    # Iade al
    iade = client.post(f"/oduncler/{odunc['id']}/iade", headers=baslik(t_gor))
    assert iade.status_code == 200
    assert iade.json()["durum"] == "iade_edildi"
    assert iade.json()["iadeTarihi"] is not None

    # Nusha tekrar rafta olmali
    detay = client.get(f"/kitaplar/{kitap['id']}").json()
    assert detay["raftaSayisi"] == 1
    assert detay["nushalar"][0]["durum"] == "rafta"

    # Ayni odunc ikinci kez iade edilemez
    assert (
        client.post(f"/oduncler/{odunc['id']}/iade", headers=baslik(t_gor)).status_code
        == 409
    )


def test_ayni_nusha_iki_kez_odunc_409(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap = kitap_olustur(client, t_gor, isbn="9780000000601")
    nusha = nusha_olustur(client, t_gor, kitap["id"], "BRK-601")

    ilk = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )
    assert ilk.status_code == 201

    ikinci = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["mehmet_id"]},
        headers=baslik(t_gor),
    )
    assert ikinci.status_code == 409


def test_kismi_unique_indeks_veritabani_duzeyi(test_ortami):
    _, TestOturum, veri = test_ortami
    simdi = datetime.now().isoformat()

    with TestOturum() as db:
        kitap = Kitap(
            baslik="Indeks Test",
            yazar="Yazar",
            isbn="9780000000699",
            yayin_yili=2025,
            kategori="Bilim",
        )
        db.add(kitap)
        db.flush()
        nusha = Nusha(kitap_id=kitap.id, barkod="BRK-IDX", durum="oduncte")
        db.add(nusha)
        db.flush()

        # Eski iade edilmis kayit + 1 aktif kayit serbesttir:
        db.add(
            Odunc(
                nusha_id=nusha.id,
                kullanici_id=veri["ayse_id"],
                alis_tarihi=simdi,
                son_iade_tarihi=simdi,
                iade_tarihi=simdi,
                durum="iade_edildi",
            )
        )
        db.add(
            Odunc(
                nusha_id=nusha.id,
                kullanici_id=veri["ayse_id"],
                alis_tarihi=simdi,
                son_iade_tarihi=simdi,
                durum="aktif",
            )
        )
        db.commit()

        # Ayni nushaya ikinci aktif satir veritabani tarafindan reddedilmeli:
        db.add(
            Odunc(
                nusha_id=nusha.id,
                kullanici_id=veri["mehmet_id"],
                alis_tarihi=simdi,
                son_iade_tarihi=simdi,
                durum="aktif",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_dorduncu_odunc_limiti_409(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")
    kitap = kitap_olustur(client, t_gor, isbn="9780000000701")

    nushalar = [
        nusha_olustur(client, t_gor, kitap["id"], f"BRK-70{i}") for i in range(1, 5)
    ]

    for n in nushalar[:3]:
        yanit = client.post(
            "/oduncler",
            json={"nushaId": n["id"], "kullaniciId": veri["ayse_id"]},
            headers=baslik(t_gor),
        )
        assert yanit.status_code == 201

    dorduncu = client.post(
        "/oduncler",
        json={"nushaId": nushalar[3]["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )
    assert dorduncu.status_code == 409


def test_aktif_odunclu_kitap_silinemez_409_ve_temiz_silme_204(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")

    kitap1 = kitap_olustur(client, t_gor, isbn="9780000000801")
    nusha1 = nusha_olustur(client, t_gor, kitap1["id"], "BRK-801")
    client.post(
        "/oduncler",
        json={"nushaId": nusha1["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )
    assert (
        client.delete(f"/kitaplar/{kitap1['id']}", headers=baslik(t_gor)).status_code
        == 409
    )

    kitap2 = kitap_olustur(client, t_gor, isbn="9780000000802")
    assert (
        client.delete(f"/kitaplar/{kitap2['id']}", headers=baslik(t_gor)).status_code
        == 204
    )
    assert client.get(f"/kitaplar/{kitap2['id']}").status_code == 404


# --- 5) REZERVASYON VE SAHİPLİK TESTLERİ ---
def test_rafta_nusha_varken_rezervasyon_409(test_ortami):
    client, _, _ = test_ortami
    t_gor = token_al(client, "gorevli")
    t_ayse = token_al(client, "ayse")

    kitap = kitap_olustur(client, t_gor, isbn="9780000000901")
    nusha_olustur(client, t_gor, kitap["id"], "BRK-901")

    yanit = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=baslik(t_ayse),
    )
    assert yanit.status_code == 409


def test_rezervasyon_ve_ayni_kitap_ikinci_rezervasyon_409(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")
    t_ayse = token_al(client, "ayse")
    t_mehmet = token_al(client, "mehmet")

    kitap = kitap_olustur(client, t_gor, isbn="9780000000902")
    nusha = nusha_olustur(client, t_gor, kitap["id"], "BRK-902")
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )

    ilk = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=baslik(t_mehmet),
    )
    assert ilk.status_code == 201
    assert ilk.json()["durum"] == "bekliyor"

    ikinci = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=baslik(t_mehmet),
    )
    assert ikinci.status_code == 409

    # Kendi rezervasyonunu gorur; baskasi kendi listesinde gormez
    assert len(client.get("/rezervasyonlar/benim", headers=baslik(t_mehmet)).json()) == 1
    assert len(client.get("/rezervasyonlar/benim", headers=baslik(t_ayse)).json()) == 0


def test_baskasinin_rezervasyonunu_iptal_403_ve_kendi_iptali_204(test_ortami):
    client, _, veri = test_ortami
    t_gor = token_al(client, "gorevli")
    t_ayse = token_al(client, "ayse")
    t_mehmet = token_al(client, "mehmet")

    kitap = kitap_olustur(client, t_gor, isbn="9780000000903")
    nusha = nusha_olustur(client, t_gor, kitap["id"], "BRK-903")
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    )

    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=baslik(t_mehmet),
    ).json()

    # Ayse, Mehmet'in rezervasyonunu iptal edemez -> 403
    assert (
        client.delete(
            f"/rezervasyonlar/{rez['id']}", headers=baslik(t_ayse)
        ).status_code
        == 403
    )

    # Mehmet kendi rezervasyonunu iptal eder -> 204
    assert (
        client.delete(
            f"/rezervasyonlar/{rez['id']}", headers=baslik(t_mehmet)
        ).status_code
        == 204
    )


def test_gecikmis_oduncler_listesi(test_ortami):
    client, TestOturum, veri = test_ortami
    t_gor = token_al(client, "gorevli")

    kitap = kitap_olustur(client, t_gor, isbn="9780000000950")
    nusha = nusha_olustur(client, t_gor, kitap["id"], "BRK-950")
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": veri["ayse_id"]},
        headers=baslik(t_gor),
    ).json()

    # Son iade tarihini gecmise cekip gecikmis sorgusunu dene
    with TestOturum() as db:
        kayit = db.get(Odunc, odunc["id"])
        simdi = datetime.now()
        kayit.alis_tarihi = (simdi - timedelta(days=20)).isoformat()
        kayit.son_iade_tarihi = (simdi - timedelta(days=6)).isoformat()
        db.commit()

    gecikmisler = client.get("/oduncler?gecikmis=true", headers=baslik(t_gor))
    assert gecikmisler.status_code == 200
    assert [o["id"] for o in gecikmisler.json()] == [odunc["id"]]