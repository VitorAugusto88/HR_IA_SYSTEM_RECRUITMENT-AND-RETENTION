import pytest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.session import Base
from src.database import crud
from src.ml.selector import ModelSelector, MIN_INTERVIEWS_FOR_COMPANY_MODEL

@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()

@pytest.fixture
def company(db):
    return crud.create_company(db, "TestCorp")

def test_no_company_model_by_default(db, company):
    assert not ModelSelector(db, company.id).has_company_model()

def test_training_status_zero_interviews(db, company):
    status = ModelSelector(db, company.id).get_training_status(db)
    assert status["completed_interviews"] == 0
    assert status["ready"] == False
    assert status["progress_pct"] == 0.0

def test_training_status_ready_when_enough(db, company):
    pos = crud.create_position(db, company.id, "Dev", "Tech")
    for i in range(MIN_INTERVIEWS_FOR_COMPANY_MODEL):
        cand = crud.create_candidate(db, company.id, f"C{i}")
        iv = crud.create_interview(db, cand.id, pos.id)
        crud.save_interview_results(db, iv.id, nlp={}, compat={}, cluster={}, report={})
    status = ModelSelector(db, company.id).get_training_status(db)
    assert status["ready"] == True
    assert status["progress_pct"] == 100.0

def test_has_company_model_after_register(db, company, tmp_path):
    path = str(tmp_path / "attrition_model.joblib")
    crud.register_model(db, company.id, "attrition", path)
    assert ModelSelector(db, company.id).has_company_model()

@patch("src.ml.selector.HRPredictor")
def test_get_predictor_global_when_no_model(MockPredictor, db, company):
    ModelSelector(db, company.id).get_predictor()
    MockPredictor.assert_called_once_with()

@patch("src.ml.selector.HRPredictor")
def test_get_predictor_company_dir_when_model_exists(MockPredictor, db, company, tmp_path):
    path = str(tmp_path / "attrition_model.joblib")
    crud.register_model(db, company.id, "attrition", path)
    ModelSelector(db, company.id).get_predictor()
    MockPredictor.assert_called_once_with(models_dir=tmp_path)
