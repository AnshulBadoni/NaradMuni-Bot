# database/connection.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from config import settings
from .models import Base

# Create engine - Remove SQLite-specific args for MySQL
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,      # Handle disconnections
    pool_recycle=3600,       # Recycle connections after 1 hour
    echo=False               # Set True for SQL debugging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

@contextmanager
def get_db() -> Session:
    """Database session context manager"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()