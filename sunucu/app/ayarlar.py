from pydantic_settings import BaseSettings, SettingsConfigDict


class Ayarlar(BaseSettings):
    secret_key: str
    algoritma: str = "HS256"
    token_dakika: int = 60
    veritabani_url: str = "sqlite:///./kutuphane.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


ayarlar = Ayarlar()