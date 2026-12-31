export type Rol = 'uye' | 'kutuphaneci';

export type NushaDurumu = 'rafta' | 'oduncte' | 'kayip';

export type RezervasyonDurumu = 'bekliyor' | 'hazir' | 'iptal' | 'tamamlandi';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  rol: Rol;
}

export interface TokenYaniti {
  access_token: string;
  token_type: string;
}

export interface Kitap {
  id: number;
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
}

export interface KitapGirdi {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
}

export interface Nusha {
  id: number;
  kitapId: number;
  barkod: string;
  durum: NushaDurumu;
}

export interface NushaGirdi {
  barkod: string;
  durum: NushaDurumu;
}

export interface KitapDetay extends Kitap {
  nushalar: Nusha[];
  raftaSayisi: number;
}

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: 'aktif' | 'iade_edildi';
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string;
  durum: RezervasyonDurumu;
}