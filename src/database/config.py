"""
Configuração de banco de dados para TechNova HR.
SQLite exclusivo — multi-tenancy com isolamento por company_id.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Arquivo único na raiz do projeto.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./technova_hr.db")

# Log de SQL em desenvolvimento (SQLALCHEMY_ECHO=True).
SQLALCHEMY_ECHO = os.getenv("SQLALCHEMY_ECHO", "False").lower() == "true"
