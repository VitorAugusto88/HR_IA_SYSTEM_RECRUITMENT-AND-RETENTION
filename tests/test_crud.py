import pytest, uuid
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.database import crud

@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()

def test_create_and_get_company(db):
    c = crud.create_company(db, "Acme", "Tech")
    assert crud.get_company_by_id(db, c.id).name == "Acme"

def test_create_user_and_get_by_email(db):
    c = crud.create_company(db, "Corp")
    u = crud.create_user(db, c.id, "a@b.com", "hash", "Ana")
    assert crud.get_user_by_email(db, "a@b.com").id == u.id

def test_email_is_unique(db):
    c1 = crud.create_company(db, "C1")
    c2 = crud.create_company(db, "C2")
    crud.create_user(db, c1.id, "dup@x.com", "h1")
    with pytest.raises(Exception):
        crud.create_user(db, c2.id, "dup@x.com", "h2")

def test_create_and_list_positions(db):
    c = crud.create_company(db, "Corp")
    crud.create_position(db, c.id, "Dev", "Tech", nivel="Pleno",
                         skills_required=["Python"], behavioral_skills=["Comunicação"],
                         experiencia_minima=3, faixa_salarial="R$ 8k",
                         position_weights={"technical_skills": 0.40})
    positions = crud.get_positions_by_company(db, c.id)
    assert len(positions) == 1
    assert positions[0].nivel == "Pleno"

def test_positions_isolated_by_company(db):
    c1 = crud.create_company(db, "C1")
    c2 = crud.create_company(db, "C2")
    crud.create_position(db, c1.id, "Dev", "Tech")
    crud.create_position(db, c2.id, "Designer", "UX")
    assert len(crud.get_positions_by_company(db, c1.id)) == 1
    assert len(crud.get_positions_by_company(db, c2.id)) == 1

def test_create_interview_and_save_results(db):
    c = crud.create_company(db, "Corp")
    pos = crud.create_position(db, c.id, "Dev", "Tech")
    cand = crud.create_candidate(db, c.id, "João", age=28, experience_years=3)
    iv = crud.create_interview(db, cand.id, pos.id)
    assert iv.status == "em_progresso"

    updated = crud.save_interview_results(
        db, iv.id,
        nlp={"scores": {"soft_skills": 8.0}, "recomendacao": "APROVADO"},
        compat={"compatibilidade_vaga": 85.0},
        cluster={"perfil": "Alto Potencial"},
        report={"recommendation": "APROVADO"},
    )
    assert updated.status == "concluida"
    assert updated.nlp_analysis_json["recomendacao"] == "APROVADO"

def test_count_completed_interviews(db):
    c = crud.create_company(db, "Corp")
    pos = crud.create_position(db, c.id, "Dev", "Tech")
    cand = crud.create_candidate(db, c.id, "Maria")
    iv = crud.create_interview(db, cand.id, pos.id)
    assert crud.count_completed_interviews(db, c.id) == 0
    crud.save_interview_results(db, iv.id, nlp={}, compat={}, cluster={}, report={})
    assert crud.count_completed_interviews(db, c.id) == 1

def test_register_and_get_active_model(db):
    c = crud.create_company(db, "Corp")
    m = crud.register_model(db, c.id, "attrition", "/models/c/attrition.joblib", accuracy=0.82)
    active = crud.get_active_model(db, c.id, "attrition")
    assert active.id == m.id
    assert active.accuracy == 0.82

def test_register_model_deactivates_previous(db):
    c = crud.create_company(db, "Corp")
    crud.register_model(db, c.id, "attrition", "/v1.joblib", accuracy=0.78)
    crud.register_model(db, c.id, "attrition", "/v2.joblib", accuracy=0.84)
    active = crud.get_active_model(db, c.id, "attrition")
    assert active.version == 2
    assert active.model_path == "/v2.joblib"
