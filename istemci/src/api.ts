import type {
  Kitap,
  KitapDetay,
  KitapGirdi,
  Kullanici,
  Nusha,
  NushaGirdi,
  Odunc,
  Rezervasyon,
  TokenYaniti,
} from './tipler';

const API_ADRESI = 'http://127.0.0.1:8000';

export class ApiHatasi extends Error {
  durum: number;

  constructor(mesaj: string, durum: number) {
    super(mesaj);
    this.durum = durum;
  }
}

function hataMetniCikar(veri: unknown, durum: number): string {
  if (typeof veri === 'object' && veri !== null && 'detail' in veri) {
    const detay = (veri as { detail: unknown }).detail;
    if (typeof detay === 'string') {
      return detay;
    }
    if (Array.isArray(detay) && detay.length > 0) {
      const ilk = detay[0];
      if (typeof ilk === 'object' && ilk !== null && 'msg' in ilk) {
        const mesaj = (ilk as { msg: unknown }).msg;
        if (typeof mesaj === 'string') {
          return mesaj;
        }
      }
    }
  }
  return `İstek başarısız (HTTP ${durum})`;
}

interface IstekSecenekleri {
  metot?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  govde?: unknown;
  token?: string | null;
  signal?: AbortSignal;
}

async function istekGonder<T>(
  yol: string,
  secenekler: IstekSecenekleri = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  if (secenekler.token) {
    headers['Authorization'] = `Bearer ${secenekler.token}`;
  }

  let body: string | undefined;
  if (secenekler.govde !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(secenekler.govde);
  }

  const yanit = await fetch(`${API_ADRESI}${yol}`, {
    method: secenekler.metot ?? 'GET',
    headers,
    body,
    signal: secenekler.signal,
  });

  if (!yanit.ok) {
    let veri: unknown = null;
    try {
      veri = await yanit.json();
    } catch {
      veri = null;
    }
    throw new ApiHatasi(hataMetniCikar(veri, yanit.status), yanit.status);
  }

  if (yanit.status === 204) {
    return undefined as T;
  }

  return (await yanit.json()) as T;
}

// --- KİMLİK DOĞRULAMA ---
export function kayitOlIstegi(
  kullaniciAdi: string,
  sifre: string,
): Promise<Kullanici> {
  return istekGonder<Kullanici>('/auth/kayit', {
    metot: 'POST',
    govde: { kullaniciAdi, sifre },
  });
}

export async function girisYapIstegi(
  kullaniciAdi: string,
  sifre: string,
): Promise<TokenYaniti> {
  const form = new URLSearchParams({
    username: kullaniciAdi,
    password: sifre,
  });

  const yanit = await fetch(`${API_ADRESI}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form.toString(),
  });

  if (!yanit.ok) {
    let veri: unknown = null;
    try {
      veri = await yanit.json();
    } catch {
      veri = null;
    }
    throw new ApiHatasi(hataMetniCikar(veri, yanit.status), yanit.status);
  }

  return (await yanit.json()) as TokenYaniti;
}

export function benKimimIstegi(
  token: string,
  signal?: AbortSignal,
): Promise<Kullanici> {
  return istekGonder<Kullanici>('/auth/ben', { token, signal });
}

export function uyeleriGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Kullanici[]> {
  return istekGonder<Kullanici[]>('/uyeler', { token, signal });
}

// --- KİTAPLAR VE NÜSHALAR ---
export function kitaplariGetir(
  secim: { kategori?: string; q?: string; sayfa?: number; boyut?: number },
  signal?: AbortSignal,
): Promise<Kitap[]> {
  const parametreler = new URLSearchParams();
  if (secim.kategori) {
    parametreler.set('kategori', secim.kategori);
  }
  if (secim.q && secim.q.trim()) {
    parametreler.set('q', secim.q.trim());
  }
  parametreler.set('sayfa', String(secim.sayfa ?? 1));
  parametreler.set('boyut', String(secim.boyut ?? 5));
  return istekGonder<Kitap[]>(`/kitaplar?${parametreler.toString()}`, {
    signal,
  });
}

export function kitapDetayGetir(
  kitapId: number,
  signal?: AbortSignal,
): Promise<KitapDetay> {
  return istekGonder<KitapDetay>(`/kitaplar/${kitapId}`, { signal });
}

export function kitapEkle(token: string, veri: KitapGirdi): Promise<Kitap> {
  return istekGonder<Kitap>('/kitaplar', {
    metot: 'POST',
    govde: veri,
    token,
  });
}

export function kitapSil(token: string, kitapId: number): Promise<void> {
  return istekGonder<void>(`/kitaplar/${kitapId}`, {
    metot: 'DELETE',
    token,
  });
}

export function nushaEkle(
  token: string,
  kitapId: number,
  veri: NushaGirdi,
): Promise<Nusha> {
  return istekGonder<Nusha>(`/kitaplar/${kitapId}/nushalar`, {
    metot: 'POST',
    govde: veri,
    token,
  });
}

// --- ÖDÜNÇ VE İADE ---
export function benimOdunclerimGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  return istekGonder<Odunc[]>('/oduncler/benim', { token, signal });
}

export function oduncleriGetir(
  token: string,
  gecikmis: boolean,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  const parametreler = new URLSearchParams({ gecikmis: String(gecikmis) });
  return istekGonder<Odunc[]>(`/oduncler?${parametreler.toString()}`, {
    token,
    signal,
  });
}

export function oduncVerIstegi(
  token: string,
  nushaId: number,
  kullaniciId: number,
): Promise<Odunc> {
  return istekGonder<Odunc>('/oduncler', {
    metot: 'POST',
    govde: { nushaId, kullaniciId },
    token,
  });
}

export function iadeAlIstegi(token: string, oduncId: number): Promise<Odunc> {
  return istekGonder<Odunc>(`/oduncler/${oduncId}/iade`, {
    metot: 'POST',
    token,
  });
}

// --- REZERVASYONLAR ---
export function benimRezervasyonlarimGetir(
  token: string,
  signal?: AbortSignal,
): Promise<Rezervasyon[]> {
  return istekGonder<Rezervasyon[]>('/rezervasyonlar/benim', { token, signal });
}

export function rezervasyonEkleIstegi(
  token: string,
  kitapId: number,
): Promise<Rezervasyon> {
  return istekGonder<Rezervasyon>('/rezervasyonlar', {
    metot: 'POST',
    govde: { kitapId },
    token,
  });
}

export function rezervasyonIptalIstegi(
  token: string,
  rezId: number,
): Promise<void> {
  return istekGonder<void>(`/rezervasyonlar/${rezId}`, {
    metot: 'DELETE',
    token,
  });
}