import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL


if DATABASE_URL:
    database_url = DATABASE_URL
elif os.getenv("POSTGRES_HOST"):
    database_url = URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "aiops"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.environ["POSTGRES_HOST"],
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "aiops"),
    )
else:
    database_url = "sqlite:///./aiops.db"

is_sqlite = (
    database_url.startswith("sqlite")
    if isinstance(database_url, str)
    else database_url.get_backend_name() == "sqlite"
)
connect_args = {"check_same_thread": False} if is_sqlite else {}
engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
