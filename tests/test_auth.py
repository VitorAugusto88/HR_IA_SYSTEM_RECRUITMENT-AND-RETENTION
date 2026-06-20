import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.auth.service import hash_password, verify_password, register_company_and_admin, login

@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()

def test_hash_is_not_plaintext():
    h = hash_password("minhasenha")
    assert h != "minhasenha"

def test_verify_correct_password():
    h = hash_password("senha1234")
    assert verify_password("senha1234", h) is True

def test_verify_wrong_password():
    h = hash_password("senha1234")
    assert verify_password("errada", h) is False

def test_register_creates_company_and_user(db):
    company, user = register_company_and_admin(
        db, company_name="Acme", industry="Tech",
        email="admin@acme.com", password="senha1234", full_name="Admin"
    )
    assert company.name == "Acme"
    assert user.email == "admin@acme.com"
    assert user.company_id == company.id
    assert user.password_hash != "senha1234"

def test_register_duplicate_email_raises(db):
    register_company_and_admin(db, "C1", "Tech", "dup@x.com", "senha1234", "U1")
    with pytest.raises(ValueError, match="Email já cadastrado"):
        register_company_and_admin(db, "C2", "RH", "dup@x.com", "senha1234", "U2")

def test_login_valid_credentials(db):
    register_company_and_admin(db, "Corp", "Tech", "u@corp.com", "senha1234", "U")
    user = login(db, "u@corp.com", "senha1234")
    assert user is not None
    assert user.email == "u@corp.com"

def test_login_wrong_password_returns_none(db):
    register_company_and_admin(db, "Corp", "Tech", "u@c.com", "senha1234", "U")
    assert login(db, "u@c.com", "errada") is None

def test_login_unknown_email_returns_none(db):
    assert login(db, "nao@existe.com", "qualquer") is None
