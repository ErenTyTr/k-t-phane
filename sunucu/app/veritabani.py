from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.ayarlar import ayarlar

engine = create_engine(
    ayarlar.veritabani_url,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def sqlite_yabanci_anahtarlari_ac(dbapi_connection, connection_record) -> None:
    if ayarlar.veritabani_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


OturumOlustur = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = OturumOlustur()
    try:
        yield db
    finally:
        db.close()