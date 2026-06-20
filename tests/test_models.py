import pytest, uuid
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.database.models import (
    Company, User, JobPosition, Candidate,
    Interview, InterviewResponse, MLModel, CompanyDataset,
)

@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()

def test_create_company(db):
    c = Company(id=uuid.uuid4(), name="Acme", industry="Tech")
    db.add(c); db.commit(); db.refresh(c)
    assert c.name == "Acme"
    assert c.is_deleted == False

def test_create_user_linked_to_company(db):
    c = Company(id=uuid.uuid4(), name="Corp")
    db.add(c); db.commit()
    u = User(id=uuid.uuid4(), company_id=c.id, email="a@b.com", password_hash="hash")
    db.add(u); db.commit(); db.refresh(u)
    assert u.company_id == c.id

def test_job_position_has_nivel_and_weights(db):
    c = Company(id=uuid.uuid4(), name="Corp")
    db.add(c); db.commit()
    pos = JobPosition(
        id=uuid.uuid4(), company_id=c.id, title="Dev Pleno",
        nivel="Pleno",
        habilidades_comportamentais_json=["Comunicação"],
        position_weights_json={"technical_skills": 0.40},
    )
    db.add(pos); db.commit(); db.refresh(pos)
    assert pos.nivel == "Pleno"
    assert pos.habilidades_comportamentais_json == ["Comunicação"]

def test_interview_has_result_fields(db):
    c = Company(id=uuid.uuid4(), name="Corp")
    db.add(c); db.commit()
    pos = JobPosition(id=uuid.uuid4(), company_id=c.id, title="Dev")
    cand = Candidate(id=uuid.uuid4(), company_id=c.id, name="João")
    db.add_all([pos, cand]); db.commit()
    iv = Interview(
        id=uuid.uuid4(), candidate_id=cand.id, job_position_id=pos.id,
        nlp_analysis_json={"scores": {"soft_skills": 8.0}},
        compatibility_scores_json={"compatibilidade_vaga": 75.0},
        cluster_result_json={"perfil": "Alto Potencial"},
        report_json={"recommendation": "APROVADO"},
    )
    db.add(iv); db.commit(); db.refresh(iv)
    assert iv.nlp_analysis_json["scores"]["soft_skills"] == 8.0
    assert iv.status == "em_progresso"
