import { useCallback, useEffect, useState } from 'react';

export interface YukleDurumu<T> {
  veri: T | null;
  yukleniyor: boolean;
  hata: string | null;
  yenile: () => void;
}

export function useYukle<T>(
  getir: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: readonly unknown[],
): YukleDurumu<T> {
  const [veri, setVeri] = useState<T | null>(null);
  const [yukleniyor, setYukleniyor] = useState<boolean>(true);
  const [hata, setHata] = useState<string | null>(null);
  const [sayac, setSayac] = useState<number>(0);

  const yenile = useCallback(() => {
    setSayac((s) => s + 1);
  }, []);

  useEffect(() => {
    const kontrolcu = new AbortController();
    let iptal = false;

    setYukleniyor(true);
    setHata(null);

    getir(kontrolcu.signal)
      .then((sonuc) => {
        if (!iptal) {
          setVeri(sonuc);
          setYukleniyor(false);
        }
      })
      .catch((err: unknown) => {
        if (iptal) return;
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setHata(err instanceof Error ? err.message : 'Veri yüklenemedi');
        setYukleniyor(false);
      });

    return () => {
      iptal = true;
      kontrolcu.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...bagimliliklar, sayac]);

  return { veri, yukleniyor, hata, yenile };
}