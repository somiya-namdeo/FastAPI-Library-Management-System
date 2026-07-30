from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

database_url = settings.DATABASE_URL.strip()

# SQLite fallback logic
if not database_url:
    database_url = "sqlite:///./library.db"
    # sqlite needs check_same_thread: False
    connect_args = {"check_same_thread": False}
    engine = create_engine(database_url, connect_args=connect_args)
else:
    # Supabase/Heroku URL normalization (SQLAlchemy requires postgresql:// instead of postgres://)
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    connect_args = {}
    engine = create_engine(database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Dependency to get db session in FastApi routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
