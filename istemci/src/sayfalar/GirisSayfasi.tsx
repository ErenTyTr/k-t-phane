import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { useAuth } from '../context/AuthContext';

export function GirisSayfasi() {
  const { girisYap } = useAuth();
  const navigate = useNavigate();

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  async function formuGonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      const kullanici = await girisYap(kullaniciAdi.trim(), sifre);
      if (kullanici.rol === 'kutuphaneci') {
        navigate('/kutuphaneci');
      } else {
        navigate('/hesabim');
      }
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Giriş yapılamadı');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="kart form-kutu">
      <h1 className="sayfa-baslik">Giriş Yap</h1>
      {hata && <p className="uyari uyari-hata">{hata}</p>}

      <form onSubmit={formuGonder}>
        <div className="alan">
          <label htmlFor="giris-kullanici">Kullanıcı Adı</label>
          <input
            id="giris-kullanici"
            type="text"
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
            required
          />
        </div>

        <div className="alan">
          <label htmlFor="giris-sifre">Şifre</label>
          <input
            id="giris-sifre"
            type="password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
            required
          />
        </div>

        <button type="submit" className="dugme" disabled={gonderiliyor}>
          {gonderiliyor ? 'Giriş yapılıyor...' : 'Giriş Yap'}
        </button>
      </form>

      <p className="soluk">
        Hesabın yok mu? <Link to="/kayit">Kayıt Ol</Link>
      </p>
    </section>
  );
}