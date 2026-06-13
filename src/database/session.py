"""
Gerenciamento de sessão e conexão com banco de dados PostgreSQL.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from src.database.config import DATABASE_URL, SQLALCHEMY_ECHO, SQLALCHEMY_POOL_SIZE, SQLALCHEMY_POOL_RECYCLE, SQLALCHEMY_POOL_PRE_PING

# Classe base para todos os modelos ORM
Base = declarative_base()

# Criar engine com configurações apropriadas
engine = create_engine(
    DATABASE_URL,
    echo=SQLALCHEMY_ECHO,
    pool_size=SQLALCHEMY_POOL_SIZE,
    pool_recycle=SQLALCHEMY_POOL_RECYCLE,
    pool_pre_ping=SQLALCHEMY_POOL_PRE_PING,
)

# Factory de sessões
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db():
    """
    Dependency para injetar sessão do BD em rotas.
    Uso em FastAPI:
        def some_route(db: Session = Depends(get_db)):
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_all_tables():
    """
    Cria todas as tabelas no banco de dados.
    Chamado uma única vez no startup.
    """
    Base.metadata.create_all(bind=engine)


def drop_all_tables():
    """
    CUIDADO: Deleta todas as tabelas do banco.
    Usar apenas em desenvolvimento/testes.
    """
    Base.metadata.drop_all(bind=engine)
