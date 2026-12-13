"""SQLite database setup and session dependency."""
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool
from .config import settings

def resolve_database_url(database_url: str):
    """Resolve relative SQLite paths beside the backend, not the shell cwd."""
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return url

    database_path = Path(url.database)
    if not database_path.is_absolute():
        database_path = (Path(__file__).resolve().parents[1] / database_path).resolve()
    return url.set(database=str(database_path))


database_url = resolve_database_url(settings.database_url)
engine_options = {"connect_args": {"check_same_thread": False}} if database_url.get_backend_name() == "sqlite" else {}
if database_url.database in {None, ":memory:"}:
    engine_options["poolclass"] = StaticPool
engine = create_engine(database_url, **engine_options)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
