import { useEffect, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { kitaplariGetir } from '../api';
import { KitapKarti } from '../bilesenler/KitapKarti';
import { useYukle } from '../hooks/useYukle';
import type { Kitap } from '../tipler';

const KATEGORILER = ['', 'Roman', 'Bilgisayar', 'Tarih', 'Bilim'];
const SAYFA_BOYUTU = 5;

export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  const aramaSorgusu = parametreler.get('q') ?? '';
  const hamSayfa = Number(parametreler.get('sayfa') ?? '1');
  const sayfa = Number.isInteger(hamSayfa) && hamSayfa >= 1 ? hamSayfa : 1;

  const [aramaMetni, setAramaMetni] = useState(aramaSorgusu);

  useEffect(() => {
    setAramaMetni(aramaSorgusu);
  }, [aramaSorgusu]);

  const { veri, yukleniyor, hata } = useYukle<Kitap[]>(
    (signal) =>
      kitaplariGetir(
        {
          kategori: kategori || undefined,
          q: aramaSorgusu || undefined,
          sayfa,
          boyut: SAYFA_BOYUTU,
        },
        signal,
      ),
    [kategori, aramaSorgusu, sayfa],
  );

  function parametreGuncelle(
    yeniKategori: string,
    yeniQ: string,
    yeniSayfa: number,
  ) {
    const sonraki: Record<string, string> = { sayfa: String(yeniSayfa) };
    if (yeniKategori) {
      sonraki.kategori = yeniKategori;
    }
    if (yeniQ.trim()) {
      sonraki.q = yeniQ.trim();
    }
    setParametreler(sonraki);
  }

  function aramaGonder(e: FormEvent) {
    e.preventDefault();
    parametreGuncelle(kategori, aramaMetni, 1);
  }

  function aramaTemizle() {
    setAramaMetni('');
    parametreGuncelle(kategori, '', 1);
  }

  function kategoriSec(yeniKategori: string) {
    parametreGuncelle(yeniKategori, aramaSorgusu, 1);
  }

  function sayfaDegistir(yeniSayfa: number) {
    parametreGuncelle(kategori, aramaSorgusu, yeniSayfa);
  }

  return (
    <section>
      <h1 className="sayfa-baslik">Kitap Kataloğu</h1>

      <form onSubmit={aramaGonder} className="arama-cubugu">
        <input
          type="search"
          value={aramaMetni}
          onChange={(e) => setAramaMetni(e.target.value)}
          placeholder="Kitap adı, yazar veya ISBN ara..."
          aria-label="Kitap ara"
        />
        <button type="submit" className="dugme dugme-kucuk">
          Ara
        </button>
        {aramaSorgusu && (
          <button
            type="button"
            className="dugme dugme-ikincil dugme-kucuk"
            onClick={aramaTemizle}
          >
            Temizle
          </button>
        )}
      </form>

      <div className="suzgec-cubugu">
        {KATEGORILER.map((kat) => {
          const aktif = kat === kategori;
          return (
            <button
              key={kat || 'tumu'}
              type="button"
              className={`dugme dugme-kucuk ${aktif ? '' : 'dugme-ikincil'}`}
              onClick={() => kategoriSec(kat)}
            >
              {kat || 'Tümü'}
            </button>
          );
        })}
      </div>

      {yukleniyor && <p className="uyari uyari-bilgi">Kitaplar yükleniyor...</p>}
      {hata && <p className="uyari uyari-hata">{hata}</p>}

      {!yukleniyor && !hata && veri && veri.length === 0 && (
        <p className="uyari uyari-bilgi">Bu görünümde gösterilecek kitap yok.</p>
      )}

      {!yukleniyor && !hata && veri && veri.length > 0 && (
        <div className="kitap-izgara">
          {veri.map((kitap) => (
            <KitapKarti key={kitap.id} kitap={kitap} />
          ))}
        </div>
      )}

      <div className="sayfalama">
        <button
          type="button"
          className="dugme dugme-ikincil dugme-kucuk"
          disabled={sayfa <= 1 || yukleniyor}
          onClick={() => sayfaDegistir(sayfa - 1)}
        >
          Önceki
        </button>
        <span>Sayfa {sayfa}</span>
        <button
          type="button"
          className="dugme dugme-ikincil dugme-kucuk"
          disabled={yukleniyor || (veri?.length ?? 0) < SAYFA_BOYUTU}
          onClick={() => sayfaDegistir(sayfa + 1)}
        >
          Sonraki
        </button>
      </div>
    </section>
  );
}