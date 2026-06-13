# 🗄️ PARTE 1: Estrutura de Banco de Dados - TechNova HR

**Status**: ✅ Implementado  
**Branch**: `feature/multi-tenant-phase1`

---

## 📋 O que foi criado

### Arquivos Adicionados

1. **`src/database/`** - Novo módulo de banco de dados
   - `__init__.py` - Exports principais
   - `config.py` - Configuração de conexão (PostgreSQL)
   - `session.py` - Engine SQLAlchemy e SessionLocal
   - `models.py` - Modelos ORM (9 tabelas)
   - `schemas.py` - Validação Pydantic (request/response)

2. **`test_database.py`** - Script de testes completo
   - 11 testes diferentes
   - Valida criação de tabelas
   - Testa CRUD de todos os modelos
   - Testa relacionamentos

3. **`database_schema.sql`** - Schema SQL para referência
   - DDL de todas as tabelas
   - Índices e constraints
   - Comentários explicativos

4. **`.env.example`** - Variáveis de ambiente necessárias

5. **`requirements.txt`** - Dependências atualizadas
   - SQLAlchemy 2.0
   - Psycopg2 (driver PostgreSQL)
   - Pydantic 2.5

---

## 🗂️ Estrutura de Tabelas

### Core (Multi-tenancy)
- **Companies** - Empresas cadastradas
- **Users** - Usuários de cada empresa
- **JobPositions** - Vagas por empresa

### Candidatos & Entrevistas
- **Candidates** - Candidatos entrevistados
- **Interviews** - Entrevistas realizadas
- **InterviewResponses** - Respostas individual de cada pergunta

### Machine Learning
- **MLModels** - Modelos treinados POR EMPRESA
- **CompanyDatasets** - Histórico de datasets enviados
- **MLPredictions** - Previsões de attrition/fit para cada candidato

**Diagram de Relacionamentos:**
```
Company (1) → (N) Users
Company (1) → (N) JobPositions
Company (1) → (N) Candidates
Company (1) → (N) MLModels ⭐ CADA EMPRESA TEM SEUS MODELOS
Company (1) → (N) CompanyDatasets

Candidate (1) → (N) Interviews
JobPosition (1) ← (N) Interviews
Interview (1) → (N) InterviewResponses

MLModel (1) → (N) MLPredictions
Candidate (1) → (N) MLPredictions
```

---

## 🔧 Como Configurar

### 1. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar PostgreSQL

#### Se você não tem PostgreSQL instalado:

**Windows (via Chocolatey):**
```powershell
choco install postgresql
```

**Windows (via WSL + Docker):**
```bash
docker run --name postgres_technova -e POSTGRES_PASSWORD=postgres -p 5432:5432 -d postgres:15
```

**macOS:**
```bash
brew install postgresql
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt install postgresql postgresql-contrib
```

#### Criar Banco de Dados

```bash
# Conectar ao PostgreSQL
psql -U postgres

# Dentro do psql:
CREATE DATABASE technova_hr;
\q
```

### 3. Configurar `.env`

```bash
# Copiar arquivo de exemplo
cp .env.example .env

# Editar .env com suas credenciais:
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/technova_hr
SQLALCHEMY_ECHO=False  # True para ver SQL queries em desenvolvimento
JWT_SECRET=seu_super_secret_jwt_key
```

---

## 🧪 Como Testar

### Execute o script de testes:

```bash
# Do diretório raiz do projeto
python test_database.py
```

**O que o teste faz:**

1. ✅ Testa conexão com PostgreSQL
2. ✅ Cria todas as 9 tabelas
3. ✅ Insere uma Company de exemplo
4. ✅ Insere um User
5. ✅ Insere uma JobPosition
6. ✅ Insere um Candidate
7. ✅ Insere uma Interview
8. ✅ Insere uma InterviewResponse
9. ✅ Insere um MLModel
10. ✅ Insere uma MLPrediction
11. ✅ Testa queries com relacionamentos

**Output esperado:**
```
============================================================
🚀 INICIANDO TESTES DO BANCO DE DADOS
============================================================

TESTE 1: Conexão com Banco de Dados
✅ Conexão com banco de dados OK!

TESTE 2: Criação de Tabelas
✅ Tabelas criadas com sucesso!

TESTE 3: Criação de Empresa
✅ Empresa criada com sucesso!
   ID: 550e8400-e29b-41d4-a716-446655440000
   Nome: TechCorp

... (mais 8 testes)

============================================================
✅ TODOS OS TESTES PASSARAM COM SUCESSO!
============================================================
```

---

## 💻 Como Usar na Aplicação

### Exemplo 1: Criar uma Empresa e Usuário

```python
from src.database.session import SessionLocal
from src.database.models import Company, User

db = SessionLocal()

# Criar empresa
company = Company(
    name="MinhaEmpresa",
    industry="Tecnologia",
    culture_json={"missao": "Transformar o mundo", "valores": ["Inovação"]},
    valores=["Inovação", "Qualidade"]
)
db.add(company)
db.commit()
db.refresh(company)

# Criar usuário para essa empresa
user = User(
    company_id=company.id,
    email="admin@minha_empresa.com",
    password_hash="hashed_password",
    full_name="Admin"
)
db.add(user)
db.commit()

db.close()
```

### Exemplo 2: Query de Candidatos de uma Empresa

```python
from src.database.session import SessionLocal
from src.database.models import Candidate
import uuid

db = SessionLocal()
company_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440000")

# Listar candidatos da empresa
candidates = db.query(Candidate).filter(
    Candidate.company_id == company_id
).all()

for candidate in candidates:
    print(f"{candidate.name} - {candidate.experience_years} anos")

db.close()
```

### Exemplo 3: Verificar Modelo ML de uma Empresa

```python
from src.database.session import SessionLocal
from src.database.models import MLModel
import uuid

db = SessionLocal()
company_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440000")

# Obter modelo mais recente da empresa
latest_model = db.query(MLModel).filter(
    MLModel.company_id == company_id,
    MLModel.model_type == "attrition",
    MLModel.is_active == True
).order_by(MLModel.version.desc()).first()

if latest_model:
    print(f"Modelo: {latest_model.model_path}")
    print(f"Acurácia: {latest_model.accuracy:.2%}")
    print(f"Versão: {latest_model.version}")
else:
    print("Nenhum modelo ativo para essa empresa")

db.close()
```

---

## 📊 Próximas Etapas (PARTE 2)

A Fase 1 fornece a **fundação de dados**. Próximo será:

- **PARTE 2**: Autenticação sem roles + Multi-tenancy no Streamlit
- **PARTE 3**: ML por empresa + Persistência de entrevistas

---

## 🐛 Troubleshooting

### Erro: `FATAL: Ident authentication failed for user "postgres"`

**Solução:** Configurar postgres para aceitar password. Editar `pg_hba.conf`:
```
# Mudar de: ident
# Para: md5 ou trust
host    all             all             127.0.0.1/32            md5
```

### Erro: `sqlalchemy.exc.OperationalError: can't connect to server`

**Solução:** Verificar se PostgreSQL está rodando:
```bash
# Windows
net start postgresql-x64-15

# Linux/macOS
brew services start postgresql
# ou
sudo systemctl start postgresql
```

### Erro: `database "technova_hr" does not exist`

**Solução:** Criar o banco:
```bash
createdb -U postgres technova_hr
```

---

## 📝 Notas Técnicas

- **UUID4**: IDs únicas e distribuídas (segurança)
- **Multi-tenancy**: Todas as queries devem filtrar por `company_id`
- **Soft deletes**: Campo `is_deleted` permite recovery
- **JSON fields**: Armazenam dados semi-estruturados (flexibilidade)
- **Índices**: Otimizados para queries por empresa
- **Constraints**: Validações a nível de BD

---

**Status**: ✅ Pronto para PARTE 2  
**Data**: 2026-06-13  
**Branch**: `feature/multi-tenant-phase1`
