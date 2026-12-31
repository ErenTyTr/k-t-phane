import { Link } from 'react-router';
import type { Kitap } from '../tipler';

export function KitapKarti({ kitap }: { kitap: Kitap }) {
  return (
    <article className="kitap-karti">
      <div>
        <h3>{kitap.baslik}</h3>
        <p className="soluk">{kitap.yazar}</p>
        <p className="soluk">
          <span className="rozet">{kitap.kategori}</span> · {kitap.yayinYili}
        </p>
        <p className="soluk">ISBN: {kitap.isbn}</p>
      </div>
      <div>
        <Link
          to={`/kitaplar/${kitap.id}`}
          className="dugme dugme-ikincil dugme-kucuk"
        >
          Detay ve Nüshalar
        </Link>
      </div>
    </article>
  );
}