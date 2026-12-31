import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import { benKimimIstegi, girisYapIstegi, kayitOlIstegi } from '../api';
import type { Kullanici } from '../tipler';

const TOKEN_ANAHTARI = 'kutuphane-token';

interface AuthContextDegeri {
  kullanici: Kullanici | null;
  token: string | null;
  hazirlaniyor: boolean;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<Kullanici>;
  kayitOl: (kullaniciAdi: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
}

const AuthContext = createContext<AuthContextDegeri | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_ANAHTARI),
  );
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [hazirlaniyor, setHazirlaniyor] = useState<boolean>(() =>
    Boolean(localStorage.getItem(TOKEN_ANAHTARI)),
  );

  useEffect(() => {
    if (!token) {
      setKullanici(null);
      setHazirlaniyor(false);
      return;
    }

    const kontrolcu = new AbortController();
    let iptal = false;

    benKimimIstegi(token, kontrolcu.signal)
      .then((veri) => {
        if (!iptal) {
          setKullanici(veri);
          setHazirlaniyor(false);
        }
      })
      .catch((err: unknown) => {
        if (iptal) return;
        if (err instanceof DOMException && err.name === 'AbortError') return;
        localStorage.removeItem(TOKEN_ANAHTARI);
        setToken(null);
        setKullanici(null);
        setHazirlaniyor(false);
      });

    return () => {
      iptal = true;
      kontrolcu.abort();
    };
  }, [token]);

  const girisYap = useCallback(
    async (kullaniciAdi: string, sifre: string): Promise<Kullanici> => {
      const yanit = await girisYapIstegi(kullaniciAdi, sifre);
      const kisi = await benKimimIstegi(yanit.access_token);
      localStorage.setItem(TOKEN_ANAHTARI, yanit.access_token);
      setToken(yanit.access_token);
      setKullanici(kisi);
      setHazirlaniyor(false);
      return kisi;
    },
    [],
  );

  const kayitOl = useCallback(
    async (kullaniciAdi: string, sifre: string): Promise<void> => {
      await kayitOlIstegi(kullaniciAdi, sifre);
    },
    [],
  );

  const cikisYap = useCallback(() => {
    localStorage.removeItem(TOKEN_ANAHTARI);
    setToken(null);
    setKullanici(null);
    setHazirlaniyor(false);
  }, []);

  return (
    <AuthContext.Provider
      value={{ kullanici, token, hazirlaniyor, girisYap, kayitOl, cikisYap }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextDegeri {
  const deger = useContext(AuthContext);
  if (!deger) {
    throw new Error('useAuth yalnızca AuthProvider içinde kullanılabilir');
  }
  return deger;
} 