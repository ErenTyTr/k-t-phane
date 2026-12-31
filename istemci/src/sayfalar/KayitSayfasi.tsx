import { useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../context/AuthContext';

export function KayitSayfasi() {
  const { kayitOl } = useAuth();

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifreTekrar, setSifreTekrar] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [tamamlandi, setTamamlandi] = useState(false);

  async function formuGonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setTamamlandi(false);

    if (sifre !== sifreTekrar) {
      setHata('Şifreler birbiriyle eşleşmiyor.');
      return;
    }

    setGonderiliyor(true);
    try {
      await kayitOl(kullaniciAdi.trim(), sifre);
      setTamamlandi(true);
      setKullaniciAdi('');
      setSifre('');
      setSifreTekrar('');
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Kayıt oluşturulamadı');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="kart form-kutu">
      <h1 className="sayfa-baslik">Kayıt Ol</h1>
      {hata && <p className="uyari uyari-hata">{hata}</p>}
      {tamamlandi && (
        <p className="uyari uyari-basari">
          Kayıt oluşturuldu! Şimdi <Link to="/giris">giriş yapabilirsin</Link>.
        </p>
      )}

      <form onSubmit={formuGonder}>
        <div className="alan">
          <label htmlFor="kayit-kullanici">Kullanıcı Adı</label>
          <input
            id="kayit-kullanici"
            type="text"
            minLength={3}
            maxLength={32}
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
            required
          />
        </div>

        <div className="alan">
          <label htmlFor="kayit-sifre">Şifre</label>
          <input
            id="kayit-sifre"
            type="password"
            minLength={6}
            maxLength={64}
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
            required
          />
        </div>

        <div className="alan">
          <label htmlFor="kayit-sifre-tekrar">Şifre Tekrar</label>
          <input
            id="kayit-sifre-tekrar"
            type="password"
            minLength={6}
            maxLength={64}
            value={sifreTekrar}
            onChange={(e) => setSifreTekrar(e.target.value)}
            required
          />
        </div>

        <button type="submit" className="dugme" disabled={gonderiliyor}>
          {gonderiliyor ? 'Kaydediliyor...' : 'Kayıt Ol'}
        </button>
      </form>

      <p className="soluk">
        Zaten hesabın var mı? <Link to="/giris">Giriş Yap</Link>
      </p>
    </section>
  );
}