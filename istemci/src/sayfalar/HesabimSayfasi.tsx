import { useState } from 'react';
import { Link } from 'react-router';
import {
  benimOdunclerimGetir,
  benimRezervasyonlarimGetir,
  rezervasyonIptalIstegi,
} from '../api';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import type { Odunc, Rezervasyon } from '../tipler';

function gecikmisMi(odunc: Odunc): boolean {
  return odunc.durum === 'aktif' && new Date(odunc.sonIadeTarihi) < new Date();
}

function tarihBicimle(iso: string | null): string {
  if (!iso) return '-';
  return new Date(iso).toLocaleDateString('tr-TR');
}

export function HesabimSayfasi() {
  const { kullanici, token } = useAuth();
  const [iptalHatasi, setIptalHatasi] = useState<string | null>(null);
  const [iptalMesaji, setIptalMesaji] = useState<string | null>(null);

  const oduncDurum = useYukle<Odunc[]>(
    (signal) =>
      token ? benimOdunclerimGetir(token, signal) : Promise.resolve([]),
    [token],
  );

  const rezDurum = useYukle<Rezervasyon[]>(
    (signal) =>
      token ? benimRezervasyonlarimGetir(token, signal) : Promise.resolve([]),
    [token],
  );

  async function iptalEt(rezId: number) {
    if (!token) return;
    setIptalHatasi(null);
    setIptalMesaji(null);
    try {
      await rezervasyonIptalIstegi(token, rezId);
      setIptalMesaji('Rezervasyon iptal edildi.');
      rezDurum.yenile();
    } catch (err: unknown) {
      setIptalHatasi(
        err instanceof Error ? err.message : 'Rezervasyon iptal edilemedi',
      );
    }
  }

  return (
    <section>
      <h1 className="sayfa-baslik">Hesabım</h1>
      {kullanici && (
        <p className="soluk">
          Kullanıcı: <strong>{kullanici.kullaniciAdi}</strong> · Üye No:{' '}
          <strong>#{kullanici.id}</strong> · Rol: <strong>{kullanici.rol}</strong>
        </p>
      )}

      <div className="kart">
        <h2>Ödünçlerim</h2>
        {oduncDurum.yukleniyor && (
          <p className="uyari uyari-bilgi">Ödünçler yükleniyor...</p>
        )}
        {oduncDurum.hata && <p className="uyari uyari-hata">{oduncDurum.hata}</p>}
        {!oduncDurum.yukleniyor &&
          !oduncDurum.hata &&
          oduncDurum.veri &&
          oduncDurum.veri.length === 0 && (
            <p className="soluk">Henüz ödünç kaydınız yok.</p>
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
                    <th>Alış</th>
                    <th>Son İade</th>
                    <th>İade Tarihi</th>
                    <th>Durum</th>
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
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
      </div>

      <div className="kart">
        <h2>Rezervasyonlarım</h2>
        {iptalMesaji && <p className="uyari uyari-basari">{iptalMesaji}</p>}
        {iptalHatasi && <p className="uyari uyari-hata">{iptalHatasi}</p>}

        {rezDurum.yukleniyor && (
          <p className="uyari uyari-bilgi">Rezervasyonlar yükleniyor...</p>
        )}
        {rezDurum.hata && <p className="uyari uyari-hata">{rezDurum.hata}</p>}
        {!rezDurum.yukleniyor &&
          !rezDurum.hata &&
          rezDurum.veri &&
          rezDurum.veri.length === 0 && (
            <p className="soluk">Henüz rezervasyonunuz yok.</p>
          )}
        {!rezDurum.yukleniyor &&
          !rezDurum.hata &&
          rezDurum.veri &&
          rezDurum.veri.length > 0 && (
            <div className="tablo-sar">
              <table className="tablo">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Kitap</th>
                    <th>Tarih</th>
                    <th>Durum</th>
                    <th>İşlem</th>
                  </tr>
                </thead>
                <tbody>
                  {rezDurum.veri.map((rez) => (
                    <tr key={rez.id}>
                      <td>{rez.id}</td>
                      <td>
                        <Link to={`/kitaplar/${rez.kitapId}`}>
                          Kitap #{rez.kitapId}
                        </Link>
                      </td>
                      <td>{tarihBicimle(rez.olusturmaZamani)}</td>
                      <td>
                        <span className={`rozet rozet-${rez.durum}`}>
                          {rez.durum}
                        </span>
                      </td>
                      <td>
                        {rez.durum === 'bekliyor' ? (
                          <button
                            type="button"
                            className="dugme dugme-tehlike dugme-kucuk"
                            onClick={() => iptalEt(rez.id)}
                          >
                            İptal Et
                          </button>
                        ) : (
                          '-'
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
      </div>
    </section>
  );
}