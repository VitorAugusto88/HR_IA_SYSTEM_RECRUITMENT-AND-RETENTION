from src.database.session import create_all_tables


def init_database():
    """Cria todas as tabelas SQLite se não existirem. Idempotente."""
    create_all_tables()
