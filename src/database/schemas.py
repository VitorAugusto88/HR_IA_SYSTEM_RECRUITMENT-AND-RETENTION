"""
Schemas Pydantic para validação e serialização de dados.
Usados para request/response validation em APIs FastAPI.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field
import uuid


# ============================================================================
# COMPANY SCHEMAS
# ============================================================================

class CompanyBase(BaseModel):
    """Base para operações com Company."""
    name: str = Field(..., min_length=1, max_length=255)
    industry: Optional[str] = Field(None, max_length=100)
    culture_json: Optional[Dict[str, Any]] = None
    valores_json: Optional[List[str]] = None


class CompanyCreate(CompanyBase):
    """Criação de nova Company."""
    pass


class CompanyUpdate(BaseModel):
    """Atualização de Company."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    industry: Optional[str] = Field(None, max_length=100)
    culture_json: Optional[Dict[str, Any]] = None
    valores_json: Optional[List[str]] = None


class CompanyRead(CompanyBase):
    """Leitura/resposta de Company."""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# USER SCHEMAS
# ============================================================================

class UserBase(BaseModel):
    """Base para operações com User."""
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=255)


class UserCreate(UserBase):
    """Criação de novo User."""
    password: str = Field(..., min_length=8)
    company_id: uuid.UUID


class UserLogin(BaseModel):
    """Login de User."""
    email: EmailStr
    password: str


class UserRead(UserBase):
    """Leitura/resposta de User."""
    id: uuid.UUID
    company_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# JOB POSITION SCHEMAS
# ============================================================================

class JobPositionBase(BaseModel):
    """Base para operações com JobPosition."""
    title: str = Field(..., min_length=1, max_length=255)
    department: Optional[str] = Field(None, max_length=100)
    skills_required_json: Optional[List[str]] = None
    experiencia_minima: Optional[int] = None
    faixa_salarial: Optional[str] = None
    descricao: Optional[str] = None


class JobPositionCreate(JobPositionBase):
    """Criação de nova JobPosition."""
    company_id: uuid.UUID


class JobPositionRead(JobPositionBase):
    """Leitura/resposta de JobPosition."""
    id: uuid.UUID
    company_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# CANDIDATE SCHEMAS
# ============================================================================

class CandidateBase(BaseModel):
    """Base para operações com Candidate."""
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    age: Optional[int] = None
    experience_years: Optional[int] = None
    education: Optional[str] = Field(None, max_length=100)
    previous_companies: Optional[int] = None


class CandidateCreate(CandidateBase):
    """Criação de novo Candidate."""
    company_id: uuid.UUID


class CandidateRead(CandidateBase):
    """Leitura/resposta de Candidate."""
    id: uuid.UUID
    company_id: uuid.UUID
    uploaded_date: datetime

    class Config:
        from_attributes = True


# ============================================================================
# INTERVIEW SCHEMAS
# ============================================================================

class InterviewBase(BaseModel):
    """Base para operações com Interview."""
    status: str = Field(default="em_progresso")
    ai_generated_questions_json: Optional[List[str]] = None


class InterviewCreate(BaseModel):
    """Criação de nova Interview."""
    candidate_id: uuid.UUID
    job_position_id: uuid.UUID


class InterviewRead(InterviewBase):
    """Leitura/resposta de Interview."""
    id: uuid.UUID
    candidate_id: uuid.UUID
    job_position_id: uuid.UUID
    date: datetime
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# INTERVIEW RESPONSE SCHEMAS
# ============================================================================

class InterviewResponseBase(BaseModel):
    """Base para operações com InterviewResponse."""
    question_number: int = Field(..., ge=1, le=8)
    response_text: str = Field(..., min_length=1)
    ai_analysis_json: Optional[Dict[str, Any]] = None
    score: Optional[float] = Field(None, ge=0, le=100)


class InterviewResponseCreate(InterviewResponseBase):
    """Criação de nova InterviewResponse."""
    interview_id: uuid.UUID


class InterviewResponseRead(InterviewResponseBase):
    """Leitura/resposta de InterviewResponse."""
    id: uuid.UUID
    interview_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# ML MODEL SCHEMAS
# ============================================================================

class MLModelBase(BaseModel):
    """Base para operações com MLModel."""
    model_type: str = Field(..., max_length=50)  # "attrition", "kmeans", "pca"
    accuracy: Optional[float] = Field(None, ge=0, le=1)
    precision: Optional[float] = Field(None, ge=0, le=1)
    recall: Optional[float] = Field(None, ge=0, le=1)
    model_path: str = Field(..., max_length=500)
    feature_importance_json: Optional[Dict[str, Any]] = None


class MLModelCreate(MLModelBase):
    """Criação de novo MLModel."""
    company_id: uuid.UUID


class MLModelRead(MLModelBase):
    """Leitura/resposta de MLModel."""
    id: uuid.UUID
    company_id: uuid.UUID
    version: int
    trained_date: datetime
    is_active: bool

    class Config:
        from_attributes = True


# ============================================================================
# COMPANY DATASET SCHEMAS
# ============================================================================

class CompanyDatasetBase(BaseModel):
    """Base para operações com CompanyDataset."""
    file_path: str = Field(..., max_length=500)
    row_count: Optional[int] = None
    training_status: str = Field(default="pendente")


class CompanyDatasetCreate(BaseModel):
    """Criação de novo CompanyDataset."""
    company_id: uuid.UUID
    file_path: str = Field(..., max_length=500)


class CompanyDatasetRead(CompanyDatasetBase):
    """Leitura/resposta de CompanyDataset."""
    id: uuid.UUID
    company_id: uuid.UUID
    upload_date: datetime
    training_completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# ML PREDICTION SCHEMAS
# ============================================================================

class MLPredictionBase(BaseModel):
    """Base para operações com MLPrediction."""
    attrition_risk: Optional[float] = Field(None, ge=0, le=100)
    cultural_fit_score: Optional[float] = Field(None, ge=0, le=100)
    tech_score: Optional[float] = Field(None, ge=0, le=100)
    behavioral_profile: Optional[str] = None


class MLPredictionCreate(MLPredictionBase):
    """Criação de nova MLPrediction."""
    candidate_id: uuid.UUID
    ml_model_id: uuid.UUID


class MLPredictionRead(MLPredictionBase):
    """Leitura/resposta de MLPrediction."""
    id: uuid.UUID
    candidate_id: uuid.UUID
    ml_model_id: uuid.UUID
    predicted_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True
