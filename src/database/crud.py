"""
Camada de acesso ao banco. Toda operação passa por aqui.
Funções que retornam dados de empresa SEMPRE filtram por company_id.
"""

import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from src.database.models import (
    Company, User, JobPosition, Candidate,
    Interview, InterviewResponse, MLModel, CompanyDataset,
)


# ── Company ────────────────────────────────────────────────────────────────

def create_company(db: Session, name: str, industry: str = None) -> Company:
    c = Company(id=str(uuid.uuid4()), name=name, industry=industry,
                culture_json={}, valores_json=[])
    db.add(c); db.commit(); db.refresh(c)
    return c


def get_company_by_id(db: Session, company_id: str) -> Company | None:
    return db.query(Company).filter(
        Company.id == company_id, Company.is_deleted == False
    ).first()


def update_company_culture(db: Session, company_id: str,
                            culture_json: dict, valores_json: list) -> Company:
    c = get_company_by_id(db, company_id)
    c.culture_json = culture_json
    c.valores_json = valores_json
    c.updated_at = datetime.utcnow()
    db.commit(); db.refresh(c)
    return c


# ── User ───────────────────────────────────────────────────────────────────

def create_user(db: Session, company_id: str, email: str,
                password_hash: str, full_name: str = None) -> User:
    u = User(id=str(uuid.uuid4()), company_id=company_id, email=email,
             password_hash=password_hash, full_name=full_name)
    db.add(u); db.commit(); db.refresh(u)
    return u


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(
        User.email == email, User.is_deleted == False
    ).first()


# ── JobPosition ────────────────────────────────────────────────────────────

def create_position(db: Session, company_id: str, title: str,
                    department: str = None, nivel: str = None,
                    skills_required: list = None, behavioral_skills: list = None,
                    experiencia_minima: int = None, faixa_salarial: str = None,
                    descricao: str = None, position_weights: dict = None) -> JobPosition:
    pos = JobPosition(
        id=str(uuid.uuid4()), company_id=company_id, title=title,
        department=department, nivel=nivel,
        skills_required_json=skills_required or [],
        habilidades_comportamentais_json=behavioral_skills or [],
        position_weights_json=position_weights or {},
        experiencia_minima=experiencia_minima,
        faixa_salarial=faixa_salarial, descricao=descricao,
    )
    db.add(pos); db.commit(); db.refresh(pos)
    return pos


def get_positions_by_company(db: Session, company_id: str) -> list[JobPosition]:
    return db.query(JobPosition).filter(
        JobPosition.company_id == company_id, JobPosition.is_deleted == False
    ).all()


def get_position_by_id(db: Session, position_id: str,
                        company_id: str) -> JobPosition | None:
    return db.query(JobPosition).filter(
        JobPosition.id == position_id,
        JobPosition.company_id == company_id,
        JobPosition.is_deleted == False,
    ).first()


def delete_position(db: Session, position_id: str, company_id: str) -> bool:
    pos = get_position_by_id(db, position_id, company_id)
    if not pos:
        return False
    pos.is_deleted = True
    db.commit()
    return True


# ── Candidate ──────────────────────────────────────────────────────────────

def create_candidate(db: Session, company_id: str, name: str,
                     age: int = None, experience_years: int = None,
                     education: str = None, previous_companies: int = None) -> Candidate:
    cand = Candidate(
        id=str(uuid.uuid4()), company_id=company_id, name=name,
        age=age, experience_years=experience_years,
        education=education, previous_companies=previous_companies,
    )
    db.add(cand); db.commit(); db.refresh(cand)
    return cand


# ── Interview ──────────────────────────────────────────────────────────────

def create_interview(db: Session, candidate_id: str,
                     job_position_id: str) -> Interview:
    iv = Interview(id=str(uuid.uuid4()), candidate_id=candidate_id,
                   job_position_id=job_position_id, status="em_progresso")
    db.add(iv); db.commit(); db.refresh(iv)
    return iv


def save_interview_questions(db: Session, interview_id: str,
                              questions: list) -> Interview:
    iv = db.query(Interview).filter(Interview.id == interview_id).first()
    iv.ai_generated_questions_json = questions
    db.commit(); db.refresh(iv)
    return iv


def save_interview_response(db: Session, interview_id: str,
                             question_number: int, response_text: str) -> InterviewResponse:
    r = InterviewResponse(id=str(uuid.uuid4()), interview_id=interview_id,
                          question_number=question_number, response_text=response_text)
    db.add(r); db.commit(); db.refresh(r)
    return r


def save_interview_results(db: Session, interview_id: str, nlp: dict,
                            compat: dict, cluster: dict, report: dict) -> Interview:
    iv = db.query(Interview).filter(Interview.id == interview_id).first()
    iv.nlp_analysis_json = nlp
    iv.compatibility_scores_json = compat
    iv.cluster_result_json = cluster
    iv.report_json = report
    iv.status = "concluida"
    db.commit(); db.refresh(iv)
    return iv


def get_interviews_by_company(db: Session, company_id: str) -> list[dict]:
    rows = (
        db.query(Interview, Candidate, JobPosition)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .join(JobPosition, Interview.job_position_id == JobPosition.id)
        .filter(Candidate.company_id == company_id, Interview.is_deleted == False)
        .order_by(Interview.created_at.desc())
        .all()
    )
    return [
        {
            "interview_id": iv.id,
            "candidate_name": cand.name,
            "position_title": pos.title,
            "status": iv.status,
            "date": iv.created_at,
            "nlp_analysis": iv.nlp_analysis_json,
            "compatibility": iv.compatibility_scores_json,
            "cluster": iv.cluster_result_json,
            "report": iv.report_json,
            "candidate_age": cand.age,
            "candidate_experience": cand.experience_years,
        }
        for iv, cand, pos in rows
    ]


def count_completed_interviews(db: Session, company_id: str) -> int:
    return (
        db.query(Interview)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .filter(
            Candidate.company_id == company_id,
            Interview.status == "concluida",
            Interview.is_deleted == False,
        )
        .count()
    )


def get_completed_interviews_with_scores(db: Session, company_id: str) -> list[dict]:
    rows = (
        db.query(Interview, Candidate)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .filter(
            Candidate.company_id == company_id,
            Interview.status == "concluida",
            Interview.nlp_analysis_json.isnot(None),
            Interview.is_deleted == False,
        )
        .all()
    )
    return [
        {
            "nlp_scores": iv.nlp_analysis_json.get("scores", {}),
            "candidate_age": cand.age or 30,
            "candidate_experience": cand.experience_years or 3,
            "candidate_education": cand.education or "Graduação",
            "candidate_previous_companies": cand.previous_companies or 2,
        }
        for iv, cand in rows
    ]


def get_interview_detail(db: Session, interview_id: str,
                          company_id: str) -> dict | None:
    """Retorna os dados completos de uma entrevista para reconstruir o veredito."""
    row = (
        db.query(Interview, Candidate, JobPosition)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .join(JobPosition, Interview.job_position_id == JobPosition.id)
        .filter(
            Interview.id == interview_id,
            Candidate.company_id == company_id,
            Interview.is_deleted == False,
        )
        .first()
    )
    if not row:
        return None
    iv, cand, pos = row
    return {
        "interview_id": iv.id,
        "status": iv.status,
        "nlp_analysis": iv.nlp_analysis_json,
        "compatibility": iv.compatibility_scores_json,
        "cluster": iv.cluster_result_json,
        "report": iv.report_json,
        "candidate": {
            "nome": cand.name,
            "idade": cand.age,
            "experiencia": cand.experience_years,
            "empresas": cand.previous_companies,
            "escolaridade_str": cand.education,
        },
        "position": {
            "titulo": pos.title,
            "departamento": pos.department or "—",
            "nivel": pos.nivel or "—",
            "faixa_salarial": pos.faixa_salarial or "A definir",
        },
    }


# ── MLModel ────────────────────────────────────────────────────────────────

def register_model(db: Session, company_id: str, model_type: str,
                   model_path: str, accuracy: float = None,
                   precision: float = None, recall: float = None) -> MLModel:
    db.query(MLModel).filter(
        MLModel.company_id == company_id,
        MLModel.model_type == model_type,
        MLModel.is_active == True,
    ).update({"is_active": False})

    latest = (
        db.query(MLModel)
        .filter(MLModel.company_id == company_id, MLModel.model_type == model_type)
        .order_by(MLModel.version.desc())
        .first()
    )
    version = (latest.version + 1) if latest else 1

    m = MLModel(id=str(uuid.uuid4()), company_id=company_id, model_type=model_type,
                version=version, model_path=model_path, accuracy=accuracy,
                precision=precision, recall=recall, is_active=True)
    db.add(m); db.commit(); db.refresh(m)
    return m


def get_active_model(db: Session, company_id: str,
                     model_type: str) -> MLModel | None:
    return db.query(MLModel).filter(
        MLModel.company_id == company_id,
        MLModel.model_type == model_type,
        MLModel.is_active == True,
    ).first()


# ── CompanyDataset ─────────────────────────────────────────────────────────

def register_dataset(db: Session, company_id: str, file_path: str,
                     row_count: int = None) -> CompanyDataset:
    d = CompanyDataset(id=str(uuid.uuid4()), company_id=company_id,
                       file_path=file_path, row_count=row_count, training_status="pendente")
    db.add(d); db.commit(); db.refresh(d)
    return d


def update_dataset_status(db: Session, dataset_id: str, status: str,
                           error_msg: str = None) -> CompanyDataset:
    d = db.query(CompanyDataset).filter(CompanyDataset.id == dataset_id).first()
    d.training_status = status
    d.training_error_msg = error_msg
    if status in ("sucesso", "erro"):
        d.training_completed_at = datetime.utcnow()
    db.commit(); db.refresh(d)
    return d
