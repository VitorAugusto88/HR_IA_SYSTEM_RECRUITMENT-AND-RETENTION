"""
Módulo de banco de dados da plataforma TechNova HR.
Contém configuração, modelos e gerenciamento de sessões.
"""

from src.database.session import SessionLocal, engine, Base, create_all_tables
from src.database import crud

__all__ = ["SessionLocal", "engine", "Base", "create_all_tables", "crud"]
