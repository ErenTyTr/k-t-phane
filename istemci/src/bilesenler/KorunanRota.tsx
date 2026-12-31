import type { ReactNode } from 'react';
import { Navigate } from 'react-router';
import { useAuth } from '../context/AuthContext';
import type { Rol } from '../tipler';

interface KorunanRotaProps {
  children: ReactNode;
  roller?: Rol[];
}

export function KorunanRota({ children, roller }: KorunanRotaProps) {
  const { kullanici, hazirlaniyor } = useAuth();

  if (hazirlaniyor) {
    return <p className="uyari uyari-bilgi">Oturum kontrol ediliyor...</p>;
  }

  if (!kullanici) {
    return <Navigate to="/giris" replace />;
  }

  if (roller && !roller.includes(kullanici.rol)) {
    return (
      <div className="uyari uyari-hata">
        Bu sayfaya erişim yetkiniz yok.
      </div>
    );
  }

  return <>{children}</>;
}