"""Hash de senha, registro de empresa e login."""

import bcrypt
from sqlalchemy.orm import Session
from src.database.crud import create_company, create_user, get_user_by_email
from src.database.models import Company, User


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def register_company_and_admin(
    db: Session,
    company_name: str,
    industry: str,
    email: str,
    password: str,
    full_name: str,
) -> tuple[Company, User]:
    """Cria empresa + admin. Lança ValueError se email já existir."""
    if get_user_by_email(db, email):
        raise ValueError("Email já cadastrado")
    company = create_company(db, name=company_name, industry=industry)
    user = create_user(db, company.id, email, hash_password(password), full_name)
    return company, user


def login(db: Session, email: str, password: str) -> User | None:
    """Retorna User se credenciais válidas, None caso contrário."""
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        return None
    return user
