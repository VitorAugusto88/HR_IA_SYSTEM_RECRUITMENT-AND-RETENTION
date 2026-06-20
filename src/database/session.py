"""
Engine SQLAlchemy, fábrica de sessões e base declarativa (SQLite).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.database.config import DATABASE_URL, SQLALCHEMY_ECHO

# Classe base para todos os modelos ORM.
Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=SQLALCHEMY_ECHO,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def create_all_tables():
    """Cria todas as tabelas no banco. Idempotente."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Gera uma sessão e garante o fechamento ao final do uso."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
