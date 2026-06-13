"""
Módulo de banco de dados da plataforma TechNova HR.
Contém configuração, modelos e gerenciamento de sessões.
"""

from src.database.session import SessionLocal, engine, Base

__all__ = ["SessionLocal", "engine", "Base"]
