"""
Modelos SQLAlchemy para TechNova HR Platform.
Estrutura de multi-tenancy com isolamento por company_id.

Tabelas:
- Company: Empresas cadastradas
- User: Usuários de cada empresa
- JobPosition: Vagas disponíveis
- Candidate: Candidatos entrevistados
- Interview: Entrevistas realizadas
- InterviewResponse: Respostas individuais de cada pergunta
- MLModel: Modelos ML treinados por empresa
- CompanyDataset: Histórico de datasets enviados
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.orm import relationship

from src.database.session import Base


class GUID(TypeDecorator):
    """
    UUID portável armazenado como TEXT (36 chars) no SQLite.
    Aceita tanto `uuid.UUID` quanto `str` na escrita e sempre devolve `str`,
    mantendo consistência entre a camada ORM e a camada CRUD.
    """
    impl = CHAR(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return str(value)


class Company(Base):
    """Empresas cadastradas na plataforma."""
    __tablename__ = "companies"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False, index=True)
    industry = Column(String(100), nullable=True)
    culture_json = Column(JSON, nullable=True)  # Missão, valores, ambiente, etc.
    valores_json = Column(JSON, nullable=True)  # Lista de valores da empresa
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_deleted = Column(Boolean, default=False, index=True)

    users = relationship("User", back_populates="company", cascade="all, delete-orphan")
    job_positions = relationship("JobPosition", back_populates="company", cascade="all, delete-orphan")
    candidates = relationship("Candidate", back_populates="company", cascade="all, delete-orphan")
    ml_models = relationship("MLModel", back_populates="company", cascade="all, delete-orphan")
    datasets = relationship("CompanyDataset", back_populates="company", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Company(id={self.id}, name={self.name})>"


class User(Base):
    """Usuários da plataforma (um ou mais por empresa)."""
    __tablename__ = "users"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_deleted = Column(Boolean, default=False, index=True)

    company = relationship("Company", back_populates="users")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, company_id={self.company_id})>"


class JobPosition(Base):
    """Vagas disponíveis por empresa."""
    __tablename__ = "job_positions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    department = Column(String(100), nullable=True)
    nivel = Column(String(50), nullable=True)  # Ex: "Júnior", "Pleno", "Sênior"
    skills_required_json = Column(JSON, nullable=True)  # Habilidades técnicas
    habilidades_comportamentais_json = Column(JSON, nullable=True)  # Soft skills esperadas
    position_weights_json = Column(JSON, nullable=True)  # Pesos por dimensão para scoring
    experiencia_minima = Column(Integer, nullable=True)  # Em anos
    faixa_salarial = Column(String(100), nullable=True)
    descricao = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_deleted = Column(Boolean, default=False, index=True)

    company = relationship("Company", back_populates="job_positions")
    interviews = relationship("Interview", back_populates="job_position", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<JobPosition(id={self.id}, title={self.title}, company_id={self.company_id})>"


class Candidate(Base):
    """Candidatos entrevistados."""
    __tablename__ = "candidates"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    age = Column(Integer, nullable=True)
    experience_years = Column(Integer, nullable=True)
    education = Column(String(100), nullable=True)  # Ex: "Graduação", "Mestrado"
    previous_companies = Column(Integer, nullable=True)  # Quantidade de empresas anteriores
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_deleted = Column(Boolean, default=False, index=True)

    company = relationship("Company", back_populates="candidates")
    interviews = relationship("Interview", back_populates="candidate", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Candidate(id={self.id}, name={self.name}, company_id={self.company_id})>"


class Interview(Base):
    """Entrevistas realizadas com candidatos."""
    __tablename__ = "interviews"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    candidate_id = Column(GUID, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    job_position_id = Column(GUID, ForeignKey("job_positions.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="em_progresso")  # em_progresso, concluida
    ai_generated_questions_json = Column(JSON, nullable=True)  # Perguntas geradas por IA
    nlp_analysis_json = Column(JSON, nullable=True)  # Scores das dimensões + recomendação
    compatibility_scores_json = Column(JSON, nullable=True)  # Compatibilidade vaga/cultura/etc
    cluster_result_json = Column(JSON, nullable=True)  # Resultado do clustering (perfil)
    report_json = Column(JSON, nullable=True)  # Relatório final consolidado
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_deleted = Column(Boolean, default=False, index=True)

    candidate = relationship("Candidate", back_populates="interviews")
    job_position = relationship("JobPosition", back_populates="interviews")
    responses = relationship("InterviewResponse", back_populates="interview", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Interview(id={self.id}, candidate_id={self.candidate_id}, status={self.status})>"


class InterviewResponse(Base):
    """Respostas individuais de cada pergunta na entrevista."""
    __tablename__ = "interview_responses"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    interview_id = Column(GUID, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    question_number = Column(Integer, nullable=False)
    response_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    interview = relationship("Interview", back_populates="responses")

    def __repr__(self) -> str:
        return f"<InterviewResponse(interview_id={self.interview_id}, question={self.question_number})>"


class MLModel(Base):
    """Modelos ML treinados por empresa (attrition, clustering, etc)."""
    __tablename__ = "ml_models"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)  # "attrition", "kmeans", "pca"
    version = Column(Integer, default=1, nullable=False)  # Incrementa a cada treinamento
    trained_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    model_path = Column(String(500), nullable=False)  # Caminho do arquivo .joblib
    is_active = Column(Boolean, default=True, nullable=False, index=True)  # Modelo em uso?
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    company = relationship("Company", back_populates="ml_models")

    def __repr__(self) -> str:
        return f"<MLModel(id={self.id}, company_id={self.company_id}, model_type={self.model_type}, v{self.version})>"


class CompanyDataset(Base):
    """Histórico de datasets enviados por cada empresa para treinamento."""
    __tablename__ = "company_datasets"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)  # Caminho do CSV
    row_count = Column(Integer, nullable=True)  # Quantidade de linhas do CSV
    training_status = Column(String(50), nullable=False, default="pendente")  # pendente, sucesso, erro
    training_error_msg = Column(String(500), nullable=True)  # Mensagem de erro se houver
    training_completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    company = relationship("Company", back_populates="datasets")

    def __repr__(self) -> str:
        return f"<CompanyDataset(id={self.id}, company_id={self.company_id}, status={self.training_status})>"
