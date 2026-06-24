import pytest
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.database import crud
from src.ml import trainer
from src.ml.selector import ModelSelector
from src.ml.retention import score_active_employees


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()


def _df(n=120):
    np.random.seed(1)
    return pd.DataFrame({
        "Nome":             [f"Func {i}" for i in range(n)],
        "Saiu":             np.random.randint(0, 2, n),
        "Salario":          np.random.randint(2000, 20000, n),
        "TempoEmpresaAnos": np.random.randint(0, 20, n),
        "Idade":            np.random.randint(22, 60, n),
        "Faltas12m":        np.random.randint(0, 12, n),
    })


def test_score_returns_none_without_company_model(db):
    company = crud.create_company(db, "NoModel")
    assert score_active_employees(db, company.id) is None


def test_score_active_employees(db, tmp_path, monkeypatch):
    monkeypatch.setattr(ModelSelector, "company_models_dir",
                        staticmethod(lambda cid: tmp_path / cid))
    company = crud.create_company(db, "Corp")
    df = _df(120)
    csv = tmp_path / "in.csv"
    df.to_csv(csv, index=False)
    trainer.train_from_csv(db, company.id, str(csv), n_trials=2)

    result = score_active_employees(db, company.id)
    assert result is not None
    assert "employees" in result and "summary" in result
    assert all(0.0 <= e["risco"] <= 1.0 for e in result["employees"])
    assert result["summary"]["total_ativos"] == int((df["Saiu"] == 0).sum())
    assert {"alto", "medio", "baixo"} <= set(result["summary"]["por_faixa"])
    # ordenado por risco desc
    riscos = [e["risco"] for e in result["employees"]]
    assert riscos == sorted(riscos, reverse=True)
