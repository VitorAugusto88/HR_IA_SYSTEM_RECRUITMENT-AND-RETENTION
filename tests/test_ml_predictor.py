from pathlib import Path
from src.ml_predictor import HRPredictor

GLOBAL = Path("models")

def test_default_models_dir_is_global():
    p = HRPredictor()
    assert p.models_dir == GLOBAL

def test_custom_models_dir_accepted():
    p = HRPredictor(models_dir=GLOBAL)
    assert p.models_dir == GLOBAL

def test_full_prediction_accepts_position_weights():
    p = HRPredictor()
    nlp = {
        "scores": {
            "soft_skills": 7.5, "technical_skills": 8.0, "leadership": 6.0,
            "communication": 7.0, "adaptability": 7.5, "innovation": 6.5,
            "teamwork": 8.0, "culture_fit": 7.0,
            "job_satisfaction_potential": 3, "work_life_balance_expectation": 3,
            "engagement_potential": 7.5, "growth_potential": 8.0,
        },
        "recomendacao": "APROVADO",
    }
    pos = {"titulo": "Dev", "departamento": "Technology",
           "nivel": "Pleno", "experiencia_minima_anos": 3}
    cand = {"idade": 28, "experiencia": 3, "empresas": 2, "escolaridade": 3}
    weights = {"technical_skills": 0.40, "communication": 0.15,
               "teamwork": 0.15, "soft_skills": 0.10, "growth_potential": 0.20}

    result = p.full_prediction(nlp, pos, cand, position_weights=weights)
    assert "attrition" in result
    assert "cluster" in result
    assert "compatibility" in result
    assert "explanation" in result
