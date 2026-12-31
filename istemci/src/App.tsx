import { Route, Routes } from 'react-router';
import { KorunanRota } from './bilesenler/KorunanRota';
import { UstMenu } from './bilesenler/UstMenu';
import { GirisSayfasi } from './sayfalar/GirisSayfasi';
import { HesabimSayfasi } from './sayfalar/HesabimSayfasi';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi';
import { KayitSayfasi } from './sayfalar/KayitSayfasi';
import { KitapDetaySayfasi } from './sayfalar/KitapDetaySayfasi';
import { KutuphaneciPaneli } from './sayfalar/KutuphaneciPaneli';

export default function App() {
  return (
    <>
      <UstMenu />
      <main className="icerik">
        <Routes>
          <Route path="/" element={<KatalogSayfasi />} />
          <Route path="/kitaplar/:id" element={<KitapDetaySayfasi />} />
          <Route path="/giris" element={<GirisSayfasi />} />
          <Route path="/kayit" element={<KayitSayfasi />} />
          <Route
            path="/hesabim"
            element={
              <KorunanRota>
                <HesabimSayfasi />
              </KorunanRota>
            }
          />
          <Route
            path="/kutuphaneci"
            element={
              <KorunanRota roller={['kutuphaneci']}>
                <KutuphaneciPaneli />
              </KorunanRota>
            }
          />
          <Route
            path="*"
            element={
              <p className="uyari uyari-hata">Aradığınız sayfa bulunamadı.</p>
            }
          />
        </Routes>
      </main>
    </>
  );
}