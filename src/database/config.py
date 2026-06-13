"""
Configurações de banco de dados para TechNova HR.
Suporta multi-tenancy com isolamento por company_id.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Configuração de Banco de Dados
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./technova_hr.db"
)

# Validar formato da URL
if not (DATABASE_URL.startswith("postgresql://") or DATABASE_URL.startswith("sqlite:///")):
    raise ValueError(
        "DATABASE_URL deve ser uma conexão PostgreSQL ou SQLite. "
        "Formatos esperados:\n"
        "  - postgresql://user:password@host:port/database\n"
        "  - sqlite:///./database_name.db"
    )

# Configurações SQLAlchemy
SQLALCHEMY_ECHO = os.getenv("SQLALCHEMY_ECHO", "False").lower() == "true"  # Log de SQL em desenvolvimento

# Configurações de sessão
SQLALCHEMY_POOL_SIZE = 5
SQLALCHEMY_POOL_RECYCLE = 3600  # Recicla conexões a cada 1 hora
SQLALCHEMY_POOL_PRE_PING = True  # Valida conexões antes de usar
