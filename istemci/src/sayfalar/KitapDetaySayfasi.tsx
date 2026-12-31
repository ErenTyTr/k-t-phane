import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { kitapDetayGetir, rezervasyonEkleIstegi } from '../api';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import type { KitapDetay } from '../tipler';

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const { kullanici, token } = useAuth();
  const kitapId = Number(id);
  const gecerliId = Number.isInteger(kitapId) && kitapId > 0;

  const [islemSuruyor, setIslemSuruyor] = useState(false);
  const [basari, setBasari] = useState<string | null>(null);
  const [islemHatasi, setIslemHatasi] = useState<string | null>(null);

  const { veri, yukleniyor, hata } = useYukle<KitapDetay>(
    (signal) => {
      if (!gecerliId) {
        return Promise.reject(new Error('Geçersiz kitap numarası'));
      }
      return kitapDetayGetir(kitapId, signal);
    },
    [kitapId, gecerliId],
  );

  async function rezerveEt() {
    if (!token || !gecerliId) return;
    setIslemSuruyor(true);
    setBasari(null);
    setIslemHatasi(null);
    try {
      await rezervasyonEkleIstegi(token, kitapId);
      setBasari(
        'Rezervasyon oluşturuldu (bekliyor). Hesabım sayfasından takip edebilirsiniz.',
      );
    } catch (err: unknown) {
      setIslemHatasi(
        err instanceof Error ? err.message : 'Rezervasyon yapılamadı',
      );
    } finally {
      setIslemSuruyor(false);
    }
  }

  return (
    <section>
      <p>
        <Link to="/">← Kataloğa dön</Link>
      </p>

      {yukleniyor && <p className="uyari uyari-bilgi">Kitap bilgisi yükleniyor...</p>}
      {hata && <p className="uyari uyari-hata">{hata}</p>}

      {!yukleniyor && !hata && veri && (
        <>
          <div className="kart">
            <h1 className="sayfa-baslik">{veri.baslik}</h1>
            <p>
              <strong>Yazar:</strong> {veri.yazar}
            </p>
            <p>
              <strong>Kategori:</strong> {veri.kategori} ·{' '}
              <strong>Yayın Yılı:</strong> {veri.yayinYili}
            </p>
            <p>
              <strong>ISBN:</strong> {veri.isbn} ·{' '}
              <strong>Raftaki nüsha sayısı:</strong> {veri.raftaSayisi}
            </p>

            {basari && <p className="uyari uyari-basari">{basari}</p>}
            {islemHatasi && <p className="uyari uyari-hata">{islemHatasi}</p>}

            {!kullanici ? (
              <p className="uyari uyari-bilgi">
                Rezervasyon yapabilmek için <Link to="/giris">giriş yapın</Link>.
              </p>
            ) : veri.raftaSayisi > 0 ? (
              <p className="uyari uyari-bilgi">
                Bu kitabın rafta müsait nüshası var. Ödünç almak için kütüphaneciye
                başvurabilirsiniz.
              </p>
            ) : (
              <button
                type="button"
                className="dugme"
                disabled={islemSuruyor}
                onClick={rezerveEt}
              >
                {islemSuruyor ? 'Gönderiliyor...' : 'Rezerve Et'}
              </button>
            )}
          </div>

          <div className="kart">
            <h2>Nüshalar</h2>
            {veri.nushalar.length === 0 ? (
              <p className="soluk">Bu kitaba henüz nüsha eklenmemiş.</p>
            ) : (
              <div className="tablo-sar">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>Nüsha ID</th>
                      <th>Barkod</th>
                      <th>Durum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {veri.nushalar.map((nusha) => (
                      <tr key={nusha.id}>
                        <td>{nusha.id}</td>
                        <td>{nusha.barkod}</td>
                        <td>
                          <span className={`rozet rozet-${nusha.durum}`}>
                            {nusha.durum}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
