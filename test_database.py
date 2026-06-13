"""
Script de teste para validar a estrutura do banco de dados.
Cria todas as tabelas e testa operações básicas.

Executar com:
    python test_database.py
"""

import sys
import os
from pathlib import Path

# Adicionar o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent))

from src.database.session import create_all_tables, drop_all_tables, SessionLocal
from src.database.models import (
    Company, User, JobPosition, Candidate, Interview, 
    InterviewResponse, MLModel, CompanyDataset, MLPrediction
)
from sqlalchemy import text
import uuid
from datetime import datetime


def test_database_connection():
    """Testa conexão com o banco de dados."""
    print("\n" + "="*60)
    print("TESTE 1: Conexão com Banco de Dados")
    print("="*60)
    
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        print("✅ Conexão com banco de dados OK!")
        return True
    except Exception as e:
        print(f"❌ Erro na conexão: {e}")
        print("   Verifique se a configuração do DATABASE_URL no .env está correta.")
        return False


def test_create_tables():
    """Testa criação de tabelas."""
    print("\n" + "="*60)
    print("TESTE 2: Criação de Tabelas")
    print("="*60)
    
    try:
        create_all_tables()
        print("✅ Tabelas criadas com sucesso!")
        return True
    except Exception as e:
        print(f"❌ Erro ao criar tabelas: {e}")
        return False


def test_create_company():
    """Testa criação de uma empresa."""
    print("\n" + "="*60)
    print("TESTE 3: Criação de Empresa")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        company = Company(
            name="TechCorp",
            industry="Tecnologia",
            culture_json={
                "missao": "Transformar o mundo com tecnologia",
                "valores": ["Inovação", "Qualidade", "Integridade"],
                "ambiente": "Híbrido"
            },
            valores_json=["Inovação", "Qualidade", "Integridade"]
        )
        
        db.add(company)
        db.commit()
        db.refresh(company)
        
        print(f"✅ Empresa criada com sucesso!")
        print(f"   ID: {company.id}")
        print(f"   Nome: {company.name}")
        
        company_id = company.id
        db.close()
        return True, company_id
        
    except Exception as e:
        print(f"❌ Erro ao criar empresa: {e}")
        db.close()
        return False, None


def test_create_user(company_id):
    """Testa criação de usuário."""
    print("\n" + "="*60)
    print("TESTE 4: Criação de Usuário")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        user = User(
            company_id=company_id,
            email="admin@techcorp.com",
            password_hash="hashed_password_123",  # Em produção, usar bcrypt
            full_name="Admin User"
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✅ Usuário criado com sucesso!")
        print(f"   ID: {user.id}")
        print(f"   Email: {user.email}")
        print(f"   Empresa: {user.company_id}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar usuário: {e}")
        db.close()
        return False


def test_create_job_position(company_id):
    """Testa criação de vaga."""
    print("\n" + "="*60)
    print("TESTE 5: Criação de Vaga (Job Position)")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        job = JobPosition(
            company_id=company_id,
            title="Engenheiro de Software Pleno",
            department="Tecnologia",
            skills_required_json=["Python", "Docker", "PostgreSQL"],
            experiencia_minima=3,
            faixa_salarial="R$ 8.000 - R$ 14.000",
            descricao="Desenvolvedor responsável por backend"
        )
        
        db.add(job)
        db.commit()
        db.refresh(job)
        
        print(f"✅ Vaga criada com sucesso!")
        print(f"   ID: {job.id}")
        print(f"   Título: {job.title}")
        print(f"   Departamento: {job.department}")
        
        job_id = job.id
        db.close()
        return True, job_id
        
    except Exception as e:
        print(f"❌ Erro ao criar vaga: {e}")
        db.close()
        return False, None


def test_create_candidate(company_id):
    """Testa criação de candidato."""
    print("\n" + "="*60)
    print("TESTE 6: Criação de Candidato")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        candidate = Candidate(
            company_id=company_id,
            name="João da Silva",
            email="joao@email.com",
            phone="+5511999999999",
            age=28,
            experience_years=5,
            education="Graduação",
            previous_companies=3
        )
        
        db.add(candidate)
        db.commit()
        db.refresh(candidate)
        
        print(f"✅ Candidato criado com sucesso!")
        print(f"   ID: {candidate.id}")
        print(f"   Nome: {candidate.name}")
        print(f"   Experiência: {candidate.experience_years} anos")
        
        candidate_id = candidate.id
        db.close()
        return True, candidate_id
        
    except Exception as e:
        print(f"❌ Erro ao criar candidato: {e}")
        db.close()
        return False, None


def test_create_interview(candidate_id, job_id):
    """Testa criação de entrevista."""
    print("\n" + "="*60)
    print("TESTE 7: Criação de Entrevista")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        interview = Interview(
            candidate_id=candidate_id,
            job_position_id=job_id,
            status="em_progresso",
            ai_generated_questions_json=[
                "Qual é sua experiência com Python?",
                "Como você aborda resolução de problemas?",
                "Descreva um projeto desafiador que você liderou",
                "Como você trabalha em equipe?"
            ]
        )
        
        db.add(interview)
        db.commit()
        db.refresh(interview)
        
        print(f"✅ Entrevista criada com sucesso!")
        print(f"   ID: {interview.id}")
        print(f"   Candidato: {interview.candidate_id}")
        print(f"   Status: {interview.status}")
        
        interview_id = interview.id
        db.close()
        return True, interview_id
        
    except Exception as e:
        print(f"❌ Erro ao criar entrevista: {e}")
        db.close()
        return False, None


def test_create_interview_response(interview_id):
    """Testa criação de resposta de entrevista."""
    print("\n" + "="*60)
    print("TESTE 8: Criação de Resposta de Entrevista")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        response = InterviewResponse(
            interview_id=interview_id,
            question_number=1,
            response_text="Tenho mais de 5 anos de experiência com Python, trabalhei com Django, FastAPI e Pandas.",
            ai_analysis_json={
                "clarity": 8,
                "relevance": 9,
                "depth": 7,
                "confidence": 8
            },
            score=8.0
        )
        
        db.add(response)
        db.commit()
        db.refresh(response)
        
        print(f"✅ Resposta de entrevista criada com sucesso!")
        print(f"   ID: {response.id}")
        print(f"   Pergunta: {response.question_number}")
        print(f"   Score: {response.score}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar resposta: {e}")
        db.close()
        return False


def test_create_ml_model(company_id):
    """Testa criação de modelo ML."""
    print("\n" + "="*60)
    print("TESTE 9: Criação de Modelo ML")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        ml_model = MLModel(
            company_id=company_id,
            model_type="attrition",
            version=1,
            accuracy=0.87,
            precision=0.85,
            recall=0.89,
            model_path="models/techcorp/attrition_model_v1.joblib",
            feature_importance_json={
                "age": 0.15,
                "experience_years": 0.25,
                "salary_satisfaction": 0.30,
                "work_life_balance": 0.30
            },
            is_active=True
        )
        
        db.add(ml_model)
        db.commit()
        db.refresh(ml_model)
        
        print(f"✅ Modelo ML criado com sucesso!")
        print(f"   ID: {ml_model.id}")
        print(f"   Tipo: {ml_model.model_type}")
        print(f"   Acurácia: {ml_model.accuracy:.2%}")
        print(f"   Versão: {ml_model.version}")
        
        model_id = ml_model.id
        db.close()
        return True, model_id
        
    except Exception as e:
        print(f"❌ Erro ao criar modelo ML: {e}")
        db.close()
        return False, None


def test_create_ml_prediction(candidate_id, model_id):
    """Testa criação de previsão ML."""
    print("\n" + "="*60)
    print("TESTE 10: Criação de Previsão ML")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        prediction = MLPrediction(
            candidate_id=candidate_id,
            ml_model_id=model_id,
            attrition_risk=25.5,
            cultural_fit_score=8.2,
            tech_score=8.7,
            behavioral_profile="Perfil Inovador"
        )
        
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        
        print(f"✅ Previsão ML criada com sucesso!")
        print(f"   ID: {prediction.id}")
        print(f"   Risco de Attrition: {prediction.attrition_risk:.1f}%")
        print(f"   Fit Cultural: {prediction.cultural_fit_score:.1f}")
        print(f"   Score Técnico: {prediction.tech_score:.1f}")
        print(f"   Perfil: {prediction.behavioral_profile}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar previsão: {e}")
        db.close()
        return False


def test_query_relationships():
    """Testa queries com relacionamentos."""
    print("\n" + "="*60)
    print("TESTE 11: Queries com Relacionamentos")
    print("="*60)
    
    try:
        db = SessionLocal()
        
        # Query 1: Listar todas as empresas com seus usuários
        companies = db.query(Company).all()
        print(f"✅ Empresas no banco:")
        for company in companies:
            print(f"   - {company.name} ({len(company.users)} usuários, {len(company.candidates)} candidatos)")
        
        # Query 2: Listar candidatos de uma empresa
        if companies:
            company = companies[0]
            candidates = db.query(Candidate).filter(Candidate.company_id == company.id).all()
            print(f"\n✅ Candidatos de {company.name}:")
            for candidate in candidates:
                print(f"   - {candidate.name} ({candidate.experience_years} anos de experiência)")
        
        # Query 3: Listar entrevistas com respostas
        interviews = db.query(Interview).all()
        print(f"\n✅ Entrevistas no banco:")
        for interview in interviews:
            print(f"   - Entrevista {interview.id}: {len(interview.responses)} respostas")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Erro ao fazer queries: {e}")
        db.close()
        return False


def cleanup():
    """Limpa o banco de dados (apenas para testes)."""
    print("\n" + "="*60)
    print("LIMPEZA: Deletando todas as tabelas")
    print("="*60)
    
    try:
        drop_all_tables()
        print("✅ Tabelas deletadas com sucesso!")
        return True
    except Exception as e:
        print(f"❌ Erro ao deletar tabelas: {e}")
        return False


def main():
    """Executa todos os testes."""
    print("\n")
    print("🚀 INICIANDO TESTES DO BANCO DE DADOS")
    print("="*60)
    
    # TESTE 1: Conexão
    if not test_database_connection():
        print("\n❌ Não foi possível conectar ao banco. Encerrando testes.")
        return
    
    # TESTE 2: Criar tabelas
    if not test_create_tables():
        return
    
    # TESTE 3: Criar empresa
    success, company_id = test_create_company()
    if not success or company_id is None:
        return
    
    # TESTE 4: Criar usuário
    if not test_create_user(company_id):
        return
    
    # TESTE 5: Criar vaga
    success, job_id = test_create_job_position(company_id)
    if not success or job_id is None:
        return
    
    # TESTE 6: Criar candidato
    success, candidate_id = test_create_candidate(company_id)
    if not success or candidate_id is None:
        return
    
    # TESTE 7: Criar entrevista
    success, interview_id = test_create_interview(candidate_id, job_id)
    if not success or interview_id is None:
        return
    
    # TESTE 8: Criar resposta de entrevista
    if not test_create_interview_response(interview_id):
        return
    
    # TESTE 9: Criar modelo ML
    success, model_id = test_create_ml_model(company_id)
    if not success or model_id is None:
        return
    
    # TESTE 10: Criar previsão ML
    if not test_create_ml_prediction(candidate_id, model_id):
        return
    
    # TESTE 11: Queries com relacionamentos
    if not test_query_relationships():
        return
    
    # Limpeza
    print("\n")
    cleanup_choice = input("Deseja deletar as tabelas? (s/n): ").strip().lower()
    if cleanup_choice == 's':
        cleanup()
    
    print("\n" + "="*60)
    print("✅ TODOS OS TESTES PASSARAM COM SUCESSO!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
