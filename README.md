# TechNova HR - Projeto demonstrativo de recrutamento com IA e Machine Learning

TechNova HR e um projeto demonstrativo/portfolio que simula uma plataforma de People Analytics e recrutamento inteligente. O sistema combina uma interface web em Streamlit, persistencia em SQLite, fluxos de entrevista com IA generativa e modelos de Machine Learning para apoiar a avaliacao de candidatos e a analise de retencao de colaboradores.

O objetivo do projeto e demonstrar, de forma pratica, como integrar produto, banco de dados, NLP, Machine Learning, testes automatizados e desenvolvimento assistido por inteligencia artificial em uma aplicacao funcional.

## O que o sistema faz

- Permite cadastrar uma empresa e autenticar usuarios administradores.
- Mantem dados isolados por empresa usando `company_id`.
- Permite configurar cultura organizacional, valores, beneficios e perfil ideal.
- Permite criar, listar e excluir vagas com habilidades tecnicas, comportamentais e pesos de avaliacao.
- Gera entrevistas personalizadas com IA a partir da vaga e da cultura da empresa.
- Permite registrar respostas de candidatos e gerar perguntas de follow-up.
- Analisa respostas com NLP e retorna scores, pontos fortes, pontos de atencao e recomendacao.
- Calcula compatibilidade com a vaga, fit cultural, potencial de crescimento e perfil de cluster.
- Lista candidatos entrevistados e permite reabrir o veredito de entrevistas concluidas.
- Compara candidatos por score composto e ranking.
- Treina um modelo de retencao por empresa a partir de um CSV de funcionarios.
- Mostra dashboard de risco de saida dos funcionarios ativos quando ha modelo treinado.

## Uso de IA

O projeto usa a API da Anthropic/Claude para tarefas de NLP no fluxo de entrevista:

- `claude-haiku-4-5-20251001`: geracao de perguntas e follow-ups.
- `claude-sonnet-4-6`: analise das respostas do candidato e producao dos scores.

A IA recebe informacoes da vaga, cultura da empresa e respostas da entrevista, retornando estruturas JSON usadas pelo sistema para compor a avaliacao final.

## Uso de Machine Learning

O projeto contem dois caminhos principais de ML:

- Avaliacao de candidatos: usa artefatos globais em `models/` para predicao de risco, clustering e calculo de compatibilidade.
- Modelo de retencao por empresa: a empresa envia um CSV historico de funcionarios com a coluna `Saiu`, e o sistema treina um modelo privado em `models/companies/<company_id>/`.

O treinamento de retencao inclui:

- Normalizacao de colunas em portugues e ingles.
- Validacao de schema minimo.
- SMOTE dentro do pipeline.
- Comparacao entre Logistic Regression, Random Forest, Gradient Boosting e XGBoost.
- Otimizacao de XGBoost com Optuna.
- Calibracao de threshold por curva Precision-Recall.
- K-Means com escolha de K por Silhouette Score.
- PCA para suporte a visualizacao dos clusters.

Ha um CSV de exemplo em:

```text
data/exemplo_funcionarios.csv
```

Colunas aceitas incluem, por exemplo:

```text
Nome, Idade, Salario, TempoEmpresa, Faltas, HorasExtras, Departamento, Saiu
```

A coluna `Saiu` deve usar:

- `0`: funcionario ativo.
- `1`: funcionario que saiu.

## Tecnologias principais

- Python
- Streamlit
- SQLite
- SQLAlchemy
- Pandas
- NumPy
- Scikit-learn
- XGBoost
- Imbalanced-learn
- Optuna
- Plotly
- Joblib
- Anthropic SDK
- Pytest

## Estrutura do projeto

```text
TECH_NOVA_IA_SYSTEM/
|-- app.py                         # Entrada principal do Streamlit
|-- requirements.txt               # Dependencias do projeto
|-- technova_hr.db                 # Banco SQLite local
|-- data/
|   `-- exemplo_funcionarios.csv   # CSV de exemplo para treino de retencao
|-- models/
|   |-- *.joblib                   # Artefatos globais de ML
|   `-- companies/                 # Modelos treinados por empresa
|-- src/
|   |-- auth/                      # Login, registro e sessao
|   |-- database/                  # Configuracao, modelos ORM e CRUD
|   |-- ml/                        # Treino, selecao e retencao
|   |-- pages/                     # Paginas do Streamlit
|   |-- config.py                  # Cultura/vagas base de exemplo
|   |-- generate_dataset.py        # Gerador de dataset sintetico
|   |-- ml_predictor.py            # Predicoes e ranking de candidatos
|   `-- nlp_engine.py              # Integracao com Claude
|-- tests/                         # Testes automatizados
|-- notebooks/                     # Analises e experimentos de ML
`-- assets/                        # Graficos e imagens gerados
```

## Como executar

### 1. Criar e ativar o ambiente virtual

No Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

No Linux/macOS:

```bash
python -m venv venv
source venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variaveis de ambiente

Crie um arquivo `.env` na raiz do projeto ou copie o `.env.example`.

Exemplo:

```env
DATABASE_URL=sqlite:///./technova_hr.db
SQLALCHEMY_ECHO=False
ANTHROPIC_API_KEY=sua_chave_aqui
```

A chave tambem pode ser informada pela sidebar do app depois que ele estiver rodando.

### 4. Rodar a aplicacao

```bash
streamlit run app.py
```

O Streamlit abrira em:

```text
http://localhost:8501
```

## Como testar manualmente

1. Execute o app com `streamlit run app.py`.
2. Cadastre uma empresa na tela inicial.
3. Configure a cultura da empresa em `Minha Empresa`.
4. Crie uma vaga em `Vagas`.
5. Informe a `Anthropic API Key` na sidebar.
6. Inicie uma entrevista pela pagina inicial.
7. Preencha os dados do candidato.
8. Responda as perguntas geradas pela IA.
9. Finalize a entrevista e visualize o veredito.
10. Acesse `Candidatos` para reabrir entrevistas salvas.
11. Acesse `Modelo ML` e envie `data/exemplo_funcionarios.csv` para treinar o modelo de retencao.
12. Acesse `Dashboard Analytics` para ver os funcionarios ativos por faixa de risco.

## Como rodar os testes automatizados

Com o ambiente virtual ativo e as dependencias instaladas:

```bash
pytest
```

Os testes cobrem:

- Hash e verificacao de senha.
- Cadastro e login.
- Modelos SQLAlchemy.
- CRUD com isolamento por empresa.
- Persistencia de entrevistas e resultados.
- Registro e selecao de modelos ativos.
- Contratos do motor NLP.
- Normalizacao e validacao do CSV de treinamento.
- Treinamento de modelo por empresa.
- Selecao entre modelo global e modelo da empresa.
- Scoring de retencao.
- Predicao e ranking de candidatos.

## Desenvolvimento com IA e TDD

Este projeto foi desenvolvido com apoio de inteligencia artificial durante o processo de implementacao, revisao e documentacao. A IA foi usada como ferramenta de apoio tecnico, auxiliando na estruturacao de codigo, investigacao de bugs, escrita de testes e evolucao incremental do sistema.

O desenvolvimento seguiu o metodo Test-Driven Development (TDD) em partes importantes do projeto: os comportamentos esperados foram transformados em testes automatizados antes ou durante a implementacao, e a evolucao do codigo foi guiada por ciclos de teste, correcao e refatoracao.

Essa abordagem ajudou a manter contratos mais claros para autenticacao, banco de dados, CRUD, Machine Learning e integracao com o motor de NLP.

## Observacoes importantes

- Este e um projeto demonstrativo/portfolio, nao um produto final pronto para uso comercial em producao.
- As avaliacoes de candidatos feitas por IA e ML devem ser tratadas como apoio a decisao, nunca como decisao automatica definitiva.
- O sistema trabalha com dados sensiveis de pessoas; em um ambiente real seria necessario reforcar seguranca, privacidade, auditoria, consentimento e conformidade legal.
- Os modelos em `models/` sao artefatos locais usados para demonstracao.
- O banco padrao e SQLite para simplificar a execucao local.

## Status do projeto

O sistema possui um fluxo funcional completo para demonstracao local:

- Cadastro e login.
- Configuracao de empresa.
- Cadastro de vagas.
- Entrevistas com IA.
- Analise e ranking de candidatos.
- Treinamento de modelo de retencao por CSV.
- Dashboard de risco de saida.
- Testes automatizados com Pytest.

## Nota

- Esse projeto é uma evolução direta do presente no meu repositório
- "HR_SYSTEM_WITH_IA_ANALYSIS_ML" cujo o foco é mais treinamento de modelo e análise de dados
- Vale Conferir!
- Obrigado! 
