import pytest
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.database import crud
from src.ml.trainer import (
    normalize_columns, validate_csv, resolve_feature_columns, build_training_df,
    REQUIRED_ACCESSIBLE, OPTIONAL_ACCESSIBLE, LABEL_ALIASES,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()


def _df(n=60, label="Saiu", **extra):
    np.random.seed(0)
    base = {
        label:              np.random.randint(0, 2, n),
        "Salario":          np.random.randint(2000, 20000, n),
        "TempoEmpresaAnos": np.random.randint(0, 20, n),
        "Idade":            np.random.randint(22, 60, n),
    }
    base.update(extra)
    return pd.DataFrame(base)


# ── Task 4.5: schema acessível ───────────────────────────────────────────────

def test_normalize_maps_pt_and_en_names():
    df = pd.DataFrame({"idade": [30], "monthly_income": [5000],
                       "tempo de empresa": [3], "attrition": [0]})
    out = normalize_columns(df)
    assert {"Idade", "Salario", "TempoEmpresaAnos", "Saiu"} <= set(out.columns)


def test_validate_ok():
    assert validate_csv(normalize_columns(_df())) == []


def test_validate_missing_label():
    df = _df().drop(columns=["Saiu"])
    errors = validate_csv(normalize_columns(df))
    assert any("desfecho" in e.lower() or "saiu" in e.lower() for e in errors)


def test_validate_too_few_rows():
    errors = validate_csv(normalize_columns(_df(n=10)))
    assert any("linha" in e.lower() for e in errors)


def test_validate_single_class():
    df = _df()
    df["Saiu"] = 0
    errors = validate_csv(normalize_columns(df))
    assert any("classe" in e.lower() for e in errors)


def test_validate_missing_required_accessible():
    df = _df().drop(columns=["Salario"])
    errors = validate_csv(normalize_columns(df))
    assert any("Salario" in e for e in errors)


def test_resolve_includes_optional_when_present():
    df = normalize_columns(_df(Faltas12m=np.random.randint(0, 10, 60)))
    feats = resolve_feature_columns(df)
    assert "Faltas12m" in feats and "Salario" in feats and "Saiu" not in feats


# ── Task 4.6: treino espelhando o notebook ───────────────────────────────────

def test_train_from_csv_creates_company_model(db, tmp_path, monkeypatch):
    from src.ml import trainer
    from src.ml.selector import ModelSelector

    monkeypatch.setattr(ModelSelector, "company_models_dir",
                        staticmethod(lambda cid: tmp_path / cid))
    company = crud.create_company(db, "Corp")
    df = _df(n=120, Departamento=np.random.choice(["Vendas", "TI"], 120),
             Faltas12m=np.random.randint(0, 12, 120))
    csv = tmp_path / "in.csv"
    df.to_csv(csv, index=False)

    metrics = trainer.train_from_csv(db, company.id, str(csv), n_trials=2)

    assert {"accuracy", "precision", "recall", "f1", "auc", "threshold",
            "model_name", "n_samples", "feature_cols"} <= set(metrics)
    out = tmp_path / company.id
    for art in ["attrition_model.joblib", "attrition_threshold.joblib",
                "feature_cols.joblib", "label_encoders.joblib",
                "kmeans_model.joblib", "scaler_cluster.joblib",
                "cluster_features.joblib", "pca_model.joblib",
                "cluster_names.joblib", "dataset.csv"]:
        assert (out / art).exists(), art
    assert ModelSelector(db, company.id).has_company_model()


def test_train_from_csv_rejects_invalid(db, tmp_path, monkeypatch):
    from src.ml import trainer
    from src.ml.selector import ModelSelector
    monkeypatch.setattr(ModelSelector, "company_models_dir",
                        staticmethod(lambda cid: tmp_path / cid))
    company = crud.create_company(db, "Corp")
    df = _df(n=10)  # poucas linhas
    csv = tmp_path / "in.csv"
    df.to_csv(csv, index=False)
    with pytest.raises(ValueError):
        trainer.train_from_csv(db, company.id, str(csv), n_trials=2)


# ── build_training_df permanece (caminho por entrevistas) ────────────────────

def test_build_training_df_from_interview_rows(db):
    company = crud.create_company(db, "Corp")
    pos = crud.create_position(db, company.id, "Dev", "Tech")
    for i in range(3):
        cand = crud.create_candidate(db, company.id, f"C{i}", age=25 + i,
                                      experience_years=i + 1, previous_companies=i)
        iv = crud.create_interview(db, cand.id, pos.id)
        crud.save_interview_results(db, iv.id,
            nlp={"scores": {"soft_skills": 7.0, "technical_skills": 8.0,
                             "culture_fit": 7.0, "adaptability": 6.5,
                             "teamwork": 7.0, "communication": 7.0,
                             "innovation": 6.0, "engagement_potential": 7.0,
                             "growth_potential": 8.0, "leadership": 6.0,
                             "job_satisfaction_potential": 3,
                             "work_life_balance_expectation": 3}},
            compat={}, cluster={}, report={})
    rows = crud.get_completed_interviews_with_scores(db, company.id)
    df = build_training_df(rows)
    assert len(df) == 3
    assert "SoftSkillsScore" in df.columns
    assert "Age" in df.columns
