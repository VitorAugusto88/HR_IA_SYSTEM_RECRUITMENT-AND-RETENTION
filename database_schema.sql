-- ============================================================================
-- SCHEMA DO BANCO DE DADOS - TechNova HR Platform
-- ============================================================================
-- Plataforma SaaS de RH com Machine Learning por empresa
-- Criado com SQLAlchemy, este arquivo é apenas para referência
--
-- Para criar as tabelas, execute:
--     python test_database.py
-- ============================================================================

-- ============================================================================
-- TABELA: companies
-- Descração: Empresas cadastradas na plataforma
-- ============================================================================
CREATE TABLE companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    industry VARCHAR(100),
    culture_json JSONB,
    valores_json JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT idx_company_name UNIQUE (name),
    CONSTRAINT idx_company_deleted CHECK (is_deleted IN (true, false))
);

CREATE INDEX idx_companies_deleted ON companies(is_deleted);
CREATE INDEX idx_companies_name ON companies(name);

-- ============================================================================
-- TABELA: users
-- Descrição: Usuários da plataforma (um ou mais por empresa)
-- ============================================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_users_company_id ON users(company_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_deleted ON users(is_deleted);
CREATE UNIQUE INDEX idx_users_email_company ON users(email, company_id) WHERE is_deleted = false;

-- ============================================================================
-- TABELA: job_positions
-- Descrição: Vagas disponíveis por empresa
-- ============================================================================
CREATE TABLE job_positions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    department VARCHAR(100),
    skills_required_json JSONB,
    experiencia_minima INTEGER,
    faixa_salarial VARCHAR(100),
    descricao TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_job_positions_company_id ON job_positions(company_id);
CREATE INDEX idx_job_positions_deleted ON job_positions(is_deleted);

-- ============================================================================
-- TABELA: candidates
-- Descrição: Candidatos entrevistados
-- ============================================================================
CREATE TABLE candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(20),
    age INTEGER,
    experience_years INTEGER,
    education VARCHAR(100),
    previous_companies INTEGER,
    uploaded_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_candidates_company_id ON candidates(company_id);
CREATE INDEX idx_candidates_email ON candidates(email);
CREATE INDEX idx_candidates_deleted ON candidates(is_deleted);

-- ============================================================================
-- TABELA: interviews
-- Descrição: Entrevistas realizadas com candidatos
-- ============================================================================
CREATE TABLE interviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    job_position_id UUID NOT NULL REFERENCES job_positions(id) ON DELETE CASCADE,
    date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) NOT NULL DEFAULT 'em_progresso',
    ai_generated_questions_json JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_interviews_candidate_id ON interviews(candidate_id);
CREATE INDEX idx_interviews_job_position_id ON interviews(job_position_id);
CREATE INDEX idx_interviews_status ON interviews(status);
CREATE INDEX idx_interviews_deleted ON interviews(is_deleted);

-- ============================================================================
-- TABELA: interview_responses
-- Descrição: Respostas individuais de cada pergunta na entrevista
-- ============================================================================
CREATE TABLE interview_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interview_id UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    question_number INTEGER NOT NULL,
    response_text TEXT NOT NULL,
    ai_analysis_json JSONB,
    score FLOAT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_question_number CHECK (question_number >= 1 AND question_number <= 8),
    CONSTRAINT chk_score CHECK (score >= 0 AND score <= 100)
);

CREATE INDEX idx_interview_responses_interview_id ON interview_responses(interview_id);

-- ============================================================================
-- TABELA: ml_models
-- Descrição: Modelos ML treinados por empresa (attrition, clustering, etc)
-- ============================================================================
CREATE TABLE ml_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    model_type VARCHAR(50) NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    trained_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    accuracy FLOAT,
    precision FLOAT,
    recall FLOAT,
    model_path VARCHAR(500) NOT NULL,
    feature_importance_json JSONB,
    training_error_msg VARCHAR(500),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_accuracy CHECK (accuracy >= 0 AND accuracy <= 1),
    CONSTRAINT chk_precision CHECK (precision >= 0 AND precision <= 1),
    CONSTRAINT chk_recall CHECK (recall >= 0 AND recall <= 1)
);

CREATE INDEX idx_ml_models_company_id ON ml_models(company_id);
CREATE INDEX idx_ml_models_is_active ON ml_models(is_active);
CREATE INDEX idx_ml_models_model_type ON ml_models(model_type);

-- ============================================================================
-- TABELA: company_datasets
-- Descrição: Histórico de datasets enviados por cada empresa para treinamento
-- ============================================================================
CREATE TABLE company_datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    upload_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    file_path VARCHAR(500) NOT NULL,
    row_count INTEGER,
    training_status VARCHAR(50) NOT NULL DEFAULT 'pendente',
    training_error_msg VARCHAR(500),
    training_completed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_company_datasets_company_id ON company_datasets(company_id);
CREATE INDEX idx_company_datasets_training_status ON company_datasets(training_status);

-- ============================================================================
-- TABELA: ml_predictions
-- Descrição: Previsões de ML para cada candidato (attrition risk, fit, etc)
-- ============================================================================
CREATE TABLE ml_predictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    ml_model_id UUID NOT NULL REFERENCES ml_models(id) ON DELETE CASCADE,
    attrition_risk FLOAT,
    cultural_fit_score FLOAT,
    tech_score FLOAT,
    behavioral_profile VARCHAR(100),
    predicted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_attrition_risk CHECK (attrition_risk >= 0 AND attrition_risk <= 100),
    CONSTRAINT chk_cultural_fit_score CHECK (cultural_fit_score >= 0 AND cultural_fit_score <= 100),
    CONSTRAINT chk_tech_score CHECK (tech_score >= 0 AND tech_score <= 100)
);

CREATE INDEX idx_ml_predictions_candidate_id ON ml_predictions(candidate_id);
CREATE INDEX idx_ml_predictions_ml_model_id ON ml_predictions(ml_model_id);

-- ============================================================================
-- COMENTÁRIOS EXPLICATIVOS
-- ============================================================================

-- Multi-tenancy: Todas as tabelas têm company_id, exceto Company e User
-- Isolamento: Queries devem filtrar por company_id

-- UUID4: Usado para IDs primários (mais seguro que sequences)

-- Soft deletes: Campo is_deleted permite recuperação de dados

-- JSON fields: culture_json, valores_json, skills_required_json, etc
--  permitem flexibilidade sem alterar schema

-- Foreign Keys com ON DELETE CASCADE: Deletar uma empresa deleta
--  todos seus dados dependentes

-- Índices: Criados em company_id, deleted, status para performance

-- Constraints: Validações de ranges para scores, versões, etc
