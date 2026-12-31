# Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi

KTÜ Bilgisayar Bilimleri — Web Programlama (IST4017) 2026-2027 Güz dönemi Proje 1 çalışmasıdır. Ziyaretçilerin katalogda kitap ve nüsha durumlarını görebildiği, üyelerin ödünçte olan kitaplara rezervasyon yapabildiği ve kütüphanecilerin ödünç verme, iade alma ile gecikme takibi gerçekleştirdiği tam yığın web uygulamasıdır.

## Kullanılan Teknolojiler

- **Ön yüz (`istemci/`):** React 19, TypeScript, Vite, React Router (`react-router`), düz CSS (Flexbox/Grid)
- **Arka uç (`sunucu/`):** Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, SQLite
- **Kimlik doğrulama:** bcrypt, PyJWT, OAuth2 password akışı, pydantic-settings
- **Test ve doğrulama:** pytest, FastAPI TestClient (httpx), `tsc --noEmit`

## Kurulum

Gerekli araçlar: **Python 3.12**, **Node.js 22+ (LTS)** ve **Git**.

### 1. Arka uç (`sunucu/`)
```powershell
cd sunucu
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Rastgele bir `SECRET_KEY` üretip `sunucu\.env` dosyasına yazın:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```
Örnek `.env` yapısı:
```env
SECRET_KEY=urettiginiz_uzun_rastgele_anahtar
VERITABANI_URL=sqlite:///./kutuphane.db
```

### 2. Ön yüz (`istemci/`)
```powershell
cd istemci
npm install
```

## Çalıştırma

### Tohum verisi (her rolden deneme hesabı + 12 kitap, 14 nüsha)
```powershell
cd sunucu
venv\Scripts\activate
python -m app.tohum
```
*(Komut birden fazla kez çalıştırılırsa mevcut verileri çiftlemez.)*

### Arka uç sunucusu
```powershell
cd sunucu
venv\Scripts\activate
uvicorn app.main:app --reload
```
API ve Swagger arayüzü: `http://127.0.0.1:8000/docs`

### Ön yüz uygulaması
Yeni bir terminalde:
```powershell
cd istemci
npm run dev
```
Uygulama adresi: `http://localhost:5173`

### Testler ve derleme kontrolü
```powershell
# Arka uç (18 pytest testi)
cd sunucu
venv\Scripts\activate
python -m pytest -v

# Ön yüz tip ve derleme kontrolü
cd istemci
npx tsc -p tsconfig.app.json --noEmit
npm run build
```

## Deneme Hesapları

| Rol | Kullanıcı Adı | Şifre | Açıklama |
| --- | --- | --- | --- |
| Kütüphaneci (`kutuphaneci`) | `gorevli` | `sifre1234` | Katalog, nüsha, ödünç/iade ve gecikme yönetimi |
| Üye (`uye`) | `ayse` | `sifre1234` | 1 gecikmiş aktif ödünç + 1 geçmiş iade kaydı |
| Üye (`uye`) | `mehmet` | `sifre1234` | 1 aktif ödünç + 1 bekleyen rezervasyon |

## REST Uç Nokta Özeti

| Metot | Yol | Erişim | Açıklama |
| --- | --- | --- | --- |
| `POST` | `/auth/kayit` | Herkes | Üye kaydı (`rol` her zaman `uye`, 201 / 409) |
| `POST` | `/auth/token` | Herkes | OAuth2 form-encoded giriş ve JWT üretimi (200 / 401) |
| `GET` | `/auth/ben` | Girişli | Oturum sahibinin bilgisi (200 / 401) |
| `GET` | `/uyeler` | Kütüphaneci | Üye listesi |
| `GET` | `/kitaplar` | Herkes | Sayfalı katalog (`?kategori=&sayfa=&boyut=`; varsayılan boyut 10, ön yüzde 5) |
| `GET` | `/kitaplar/{kitap_id}` | Herkes | Kitap detayı, nüshalar ve rafta sayısı |
| `POST` / `PUT` / `DELETE` | `/kitaplar`, `/kitaplar/{kitap_id}` | Kütüphaneci | Katalog yönetimi (ödünç kaydı olan kitap silinemez: 409) |
| `POST` | `/kitaplar/{kitap_id}/nushalar` | Kütüphaneci | Kitaba nüsha ekle (201 / 409) |
| `PUT` / `DELETE` | `/nushalar/{nusha_id}` | Kütüphaneci | Nüsha güncelle / sil (ödünçteki nüsha: 409) |
| `GET` | `/oduncler/benim` | Girişli | Oturum sahibinin ödünç geçmişi |
| `GET` | `/oduncler` | Kütüphaneci | Tüm veya `?gecikmis=true` ödünçler |
| `POST` | `/oduncler` | Kütüphaneci | 14 günlük ödünç ver (aynı nüsha veya 4. aktif ödünç: 409) |
| `POST` | `/oduncler/{odunc_id}/iade` | Kütüphaneci | İade al; kayıt silinmez, nüsha `rafta` olur |
| `GET` | `/rezervasyonlar/benim` | Girişli | Oturum sahibinin rezervasyonları |
| `POST` | `/rezervasyonlar` | Girişli | Rafta nüsha yoksa rezervasyon (201 / 409) |
| `DELETE` | `/rezervasyonlar/{rez_id}` | Sahibi | Rezervasyon iptali (başkasınınki: 403) |

## Bilinen Eksikler ve Geliştirme Fırsatları

- Kütüphaneci panelinde kitap güncelleme (`PUT /kitaplar/{kitap_id}`), nüsha güncelleme (`PUT /nushalar/{nusha_id}`) ve nüsha silme (`DELETE /nushalar/{nusha_id}`) uç noktaları arka uçta ve `/docs` üzerinde çalışır ancak arayüzde henüz buton/form olarak eklenmemiştir.
- Kitap iade edildiğinde sıradaki rezervasyon otomatik `hazir` durumuna geçirilmez; `bekliyor` olarak listelenir.
- Ön yüz `api.ts` içinde arka uç adresi geliştirme ortamı için `http://127.0.0.1:8000` olarak sabittir; üretim dağıtımında ortam değişkenine (`VITE_API_URL`) taşınmalıdır.