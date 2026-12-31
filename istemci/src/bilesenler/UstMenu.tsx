import { Link, useNavigate } from 'react-router';
import { useAuth } from '../context/AuthContext';

export function UstMenu() {
  const { kullanici, cikisYap } = useAuth();
  const navigate = useNavigate();

  function cikis() {
    cikisYap();
    navigate('/');
  }

  return (
    <header className="ust-menu">
      <div className="ust-menu-ic">
        <Link to="/" className="marka">
          Kampüs Kütüphanesi
        </Link>
        <nav className="menu-linkleri">
          <Link to="/">Katalog</Link>
          {kullanici ? (
            <>
              <Link to="/hesabim">Hesabım</Link>
              {kullanici.rol === 'kutuphaneci' && (
                <Link to="/kutuphaneci">Kütüphaneci Paneli</Link>
              )}
              <span className="menu-kullanici">
                {kullanici.kullaniciAdi} ({kullanici.rol})
              </span>
              <button
                type="button"
                className="dugme dugme-acik dugme-kucuk"
                onClick={cikis}
              >
                Çıkış Yap
              </button>
            </>
          ) : (
            <>
              <Link to="/giris">Giriş Yap</Link>
              <Link to="/kayit">Kayıt Ol</Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}