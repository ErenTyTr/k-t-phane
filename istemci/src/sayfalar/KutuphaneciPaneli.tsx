import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import {
  iadeAlIstegi,
  kitapDetayGetir,
  kitapEkle,
  kitapSil,
  kitaplariGetir,
  nushaEkle,
  oduncVerIstegi,
  oduncleriGetir,
  uyeleriGetir,
} from '../api';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import type { Kitap, Kullanici, Nusha, NushaDurumu, Odunc } from '../tipler';

function gecikmisMi(odunc: Odunc): boolean {
  return odunc.durum === 'aktif' && new Date(odunc.sonIadeTarihi) < new Date();
}

function tarihBicimle(iso: string | null): string {
  if (!iso) return '-';
  return new Date(iso).toLocaleDateString('tr-TR');
}

export function KutuphaneciPaneli() {
  const { token } = useAuth();
  const [gecikmisFiltre, setGecikmisFiltre] = useState(false);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Ödünç ver formu
  const [seciliKitapId, setSeciliKitapId] = useState('');
  const [seciliNushaId, setSeciliNushaId] = useState('');
  const [seciliUyeId, setSeciliUyeId] = useState('');
  const [nushaListesi, setNushaListesi] = useState<Nusha[]>([]);
  const [nushaSayac, setNushaSayac] = useState(0);

  // Kitap ekle formu
  const [baslik, setBaslik] = useState('');
  const [yazar, setYazar] = useState('');
  const [isbn, setIsbn] = useState('');
  const [yayinYili, setYayinYili] = useState('2025');
  const [kategori, setKategori] = useState('Bilgisayar');

  // Nüsha ekle formu
  const [nushaKitapId, setNushaKitapId] = useState('');
  const [barkod, setBarkod] = useState('');
  const [nushaDurum, setNushaDurum] = useState<NushaDurumu>('rafta');

  const oduncDurum = useYukle<Odunc[]>(
    (signal) =>
      token
        ? oduncleriGetir(token, gecikmisFiltre, signal)
        : Promise.resolve([]),
    [token, gecikmisFiltre],
  );

  const uyeDurum = useYukle<Kullanici[]>(
    (signal) => (token ? uyeleriGetir(token, signal) : Promise.resolve([])),
    [token],
  );

  const kitapDurum = useYukle<Kitap[]>(
    (signal) => kitaplariGetir({ sayfa: 1, boyut: 100 }, signal),
    [],
  );

  useEffect(() => {
    const idNum = Number(seciliKitapId);
    if (!Number.isInteger(idNum) || idNum <= 0) {
      setNushaListesi([]);
      setSeciliNushaId('');
      return;
    }

    const kontrolcu = new AbortController();
    let iptal = false;

    kitapDetayGetir(idNum, kontrolcu.signal)
      .then((detay) => {
        if (iptal) return;
        setNushaListesi(detay.nushalar);
        setSeciliNushaId(detay.nushalar[0] ? String(detay.nushalar[0].id) : '');
      })
      .catch(() => {
        if (!iptal) {
          setNushaListesi([]);
          setSeciliNushaId('');
        }
      });

    return () => {
      iptal = true;
      kontrolcu.abort();
    };
  }, [seciliKitapId, nushaSayac]);

  function bildirimiTemizle() {
    setMesaj(null);
    setHata(null);
  }

  async function oduncVer(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimiTemizle();
    try {
      await oduncVerIstegi(token, Number(seciliNushaId), Number(seciliUyeId));
      setMesaj('Ödünç verme işlemi tamamlandı.');
      oduncDurum.yenile();
      setNushaSayac((s) => s + 1);
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Ödünç verilemedi');
    }
  }

  async function iadeAl(oduncId: number) {
    if (!token) return;
    bildirimiTemizle();
    try {
      await iadeAlIstegi(token, oduncId);
      setMesaj(`Ödünç #${oduncId} iade alındı.`);
      oduncDurum.yenile();
      setNushaSayac((s) => s + 1);
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'İade alınamadı');
    }
  }

  async function yeniKitapEkle(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimiTemizle();
    try {
      const eklenen = await kitapEkle(token, {
        baslik: baslik.trim(),
        yazar: yazar.trim(),
        isbn: isbn.trim(),
        yayinYili: Number(yayinYili),
        kategori: kategori.trim(),
      });
      setMesaj(`"${eklenen.baslik}" kitabı eklendi.`);
      setBaslik('');
      setYazar('');
      setIsbn('');
      kitapDurum.yenile();
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Kitap eklenemedi');
    }
  }

  async function yeniNushaEkle(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    bildirimiTemizle();
    try {
      const eklenen = await nushaEkle(token, Number(nushaKitapId), {
        barkod: barkod.trim(),
        durum: nushaDurum,
      });
      setMesaj(`Nüsha (${eklenen.barkod}) eklendi.`);
      setBarkod('');
      setNushaSayac((s) => s + 1);
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Nüsha eklenemedi');
    }
  }

  async function kitapSilTikla(kitap: Kitap) {
    if (!token) return;
    bildirimiTemizle();
    try {
      await kitapSil(token, kitap.id);
      setMesaj(`"${kitap.baslik}" silindi.`);
      kitapDurum.yenile();
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Kitap silinemedi');
    }
  }

  return (
    <section>
      <h1 className="sayfa-baslik">Kütüphaneci Paneli</h1>
      {mesaj && <p className="uyari uyari-basari">{mesaj}</p>}
      {hata && <p className="uyari uyari-hata">{hata}</p>}

      <div className="kart">
        <h2>Ödünç Ver</h2>
        <form onSubmit={oduncVer} className="form-izgara">
          <div className="alan">
            <label htmlFor="odunc-kitap">Kitap</label>
            <select
              id="odunc-kitap"
              value={seciliKitapId}
              onChange={(e) => setSeciliKitapId(e.target.value)}
              required
            >
              <option value="">Kitap seçin...</option>
              {kitapDurum.veri?.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.baslik} (#{k.id})
                </option>
              ))}
            </select>
          </div>

          <div className="alan">
            <label htmlFor="odunc-nusha">Nüsha (Barkod)</label>
            <select
              id="odunc-nusha"
              value={seciliNushaId}
              onChange={(e) => setSeciliNushaId(e.target.value)}
              required
              disabled={!seciliKitapId || nushaListesi.length === 0}
            >
              <option value="">Nüsha seçin...</option>
              {nushaListesi.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.barkod} ({n.durum}) — #{n.id}
                </option>
              ))}
            </select>
          </div>

          <div className="alan">
            <label htmlFor="odunc-uye">Üye</label>
            <select
              id="odunc-uye"
              value={seciliUyeId}
              onChange={(e) => setSeciliUyeId(e.target.value)}
              required
            >
              <option value="">Üye seçin...</option>
              {uyeDurum.veri?.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.kullaniciAdi} (#{u.id} - {u.rol})
                </option>
              ))}
            </select>
          </div>

          <button type="submit" className="dugme">
            Ödünç Ver (14 gün)
          </button>
        </form>
      </div>

      <div className="kart">
        <h2>Ödünçler ve İade</h2>
        <div className="sekme-satiri">
          <button
            type="button"
            className={`dugme dugme-kucuk ${!gecikmisFiltre ? '' : 'dugme-ikincil'}`}
            onClick={() => setGecikmisFiltre(false)}
          >
            Tüm Ödünçler
          </button>
          <button
            type="button"
            className={`dugme dugme-kucuk ${gecikmisFiltre ? '' : 'dugme-ikincil'}`}
            onClick={() => setGecikmisFiltre(true)}
          >
            Gecikmiş Ödünçler
          </button>
        </div>

        {oduncDurum.yukleniyor && (
          <p className="uyari uyari-bilgi">Ödünçler yükleniyor...</p>
        )}
        {oduncDurum.hata && <p className="uyari uyari-hata">{oduncDurum.hata}</p>}
        {!oduncDurum.yukleniyor &&
          !oduncDurum.hata &&
          oduncDurum.veri &&
          oduncDurum.veri.length === 0 && (
            <p className="soluk">Listelenecek ödünç kaydı yok.</p>
          )}
        {!oduncDurum.yukleniyor &&
          !oduncDurum.hata &&
          oduncDurum.veri &&
          oduncDurum.veri.length > 0 && (
            <div className="tablo-sar">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Nüsha ID</th>
                    <th>Üye ID</th>
                    <th>Alış</th>
                    <th>Son İade</th>
                    <th>İade</th>
                    <th>Durum</th>
                    <th>İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {oduncDurum.veri.map((odunc) => {
                    const gecikmis = gecikmisMi(odunc);
                    return (
                      <tr
                        key={odunc.id}
                        className={gecikmis ? 'satir-gecikmis' : undefined}
                      >
                        <td>{odunc.id}</td>
                        <td>{odunc.nushaId}</td>
                        <td>{odunc.kullaniciId}</td>
                        <td>{tarihBicimle(odunc.alisTarihi)}</td>
                        <td>{tarihBicimle(odunc.sonIadeTarihi)}</td>
                        <td>{tarihBicimle(odunc.iadeTarihi)}</td>
                        <td>
                          {gecikmis ? (
                            <span className="rozet rozet-gecikmis">Gecikmiş</span>
                          ) : (
                            <span className={`rozet rozet-${odunc.durum}`}>
                              {odunc.durum === 'aktif' ? 'aktif' : 'iade edildi'}
                            </span>
                          )}
                        </td>
                        <td>
                          {odunc.durum === 'aktif' ? (
                            <button
                              type="button"
                              className="dugme dugme-kucuk"
                              onClick={() => iadeAl(odunc.id)}
                            >
                              İade Al
                            </button>
                          ) : (
                            '-'
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
      </div>

      <div className="iki-sutun">
        <div className="kart">
          <h2>Yeni Kitap Ekle</h2>
          <form onSubmit={yeniKitapEkle}>
            <div className="alan">
              <label htmlFor="kitap-baslik">Başlık</label>
              <input
                id="kitap-baslik"
                type="text"
                value={baslik}
                onChange={(e) => setBaslik(e.target.value)}
                required
              />
            </div>
            <div className="alan">
              <label htmlFor="kitap-yazar">Yazar</label>
              <input
                id="kitap-yazar"
                type="text"
                value={yazar}
                onChange={(e) => setYazar(e.target.value)}
                required
              />
            </div>
            <div className="alan">
              <label htmlFor="kitap-isbn">ISBN (10–20 karakter)</label>
              <input
                id="kitap-isbn"
                type="text"
                minLength={10}
                maxLength={20}
                value={isbn}
                onChange={(e) => setIsbn(e.target.value)}
                required
              />
            </div>
            <div className="alan">
              <label htmlFor="kitap-yil">Yayın Yılı</label>
              <input
                id="kitap-yil"
                type="number"
                min={1450}
                max={2030}
                value={yayinYili}
                onChange={(e) => setYayinYili(e.target.value)}
                required
              />
            </div>
            <div className="alan">
              <label htmlFor="kitap-kategori">Kategori</label>
              <input
                id="kitap-kategori"
                type="text"
                value={kategori}
                onChange={(e) => setKategori(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="dugme">
              Kitap Ekle
            </button>
          </form>
        </div>

        <div className="kart">
          <h2>Nüsha Ekle</h2>
          <form onSubmit={yeniNushaEkle}>
            <div className="alan">
              <label htmlFor="nusha-kitap">Kitap</label>
              <select
                id="nusha-kitap"
                value={nushaKitapId}
                onChange={(e) => setNushaKitapId(e.target.value)}
                required
              >
                <option value="">Kitap seçin...</option>
                {kitapDurum.veri?.map((k) => (
                  <option key={k.id} value={k.id}>
                    {k.baslik} (#{k.id})
                  </option>
                ))}
              </select>
            </div>
            <div className="alan">
              <label htmlFor="nusha-barkod">Barkod</label>
              <input
                id="nusha-barkod"
                type="text"
                minLength={3}
                maxLength={50}
                value={barkod}
                onChange={(e) => setBarkod(e.target.value)}
                required
              />
            </div>
            <div className="alan">
              <label htmlFor="nusha-durum">Durum</label>
              <select
                id="nusha-durum"
                value={nushaDurum}
                onChange={(e) => setNushaDurum(e.target.value as NushaDurumu)}
              >
                <option value="rafta">rafta</option>
                <option value="kayip">kayip</option>
              </select>
            </div>
            <button type="submit" className="dugme">
              Nüsha Ekle
            </button>
          </form>
        </div>
      </div>

      <div className="kart">
        <h2>Katalogdaki Kitaplar</h2>
        {kitapDurum.veri && kitapDurum.veri.length > 0 ? (
          <div className="tablo-sar">
            <table className="tablo">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Başlık</th>
                  <th>Yazar</th>
                  <th>ISBN</th>
                  <th>Kategori</th>
                  <th>İşlem</th>
                </tr>
              </thead>
              <tbody>
                {kitapDurum.veri.map((k) => (
                  <tr key={k.id}>
                    <td>{k.id}</td>
                    <td>
                      <Link to={`/kitaplar/${k.id}`}>{k.baslik}</Link>
                    </td>
                    <td>{k.yazar}</td>
                    <td>{k.isbn}</td>
                    <td>{k.kategori}</td>
                    <td>
                      <button
                        type="button"
                        className="dugme dugme-tehlike dugme-kucuk"
                        onClick={() => kitapSilTikla(k)}
                      >
                        Sil
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="soluk">Kayıtlı kitap yok.</p>
        )}
      </div>
    </section>
  );
}