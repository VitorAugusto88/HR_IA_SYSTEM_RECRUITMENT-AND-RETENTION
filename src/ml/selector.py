"""Seleciona modelo ML: usa modelo da empresa se existir, senão o global."""

from pathlib import Path
from sqlalchemy.orm import Session
from src.database.crud import get_active_model, count_completed_interviews
from src.ml_predictor import HRPredictor

MIN_INTERVIEWS_FOR_COMPANY_MODEL = 50
_COMPANY_MODELS_BASE = Path("models") / "companies"


class ModelSelector:
    def __init__(self, db: Session, company_id: str):
        self.company_id = company_id
        self._active_model = get_active_model(db, company_id, "attrition")

    def has_company_model(self) -> bool:
        return self._active_model is not None

    def get_predictor(self) -> HRPredictor:
        if not self.has_company_model():
            return HRPredictor()
        return HRPredictor(models_dir=Path(self._active_model.model_path).parent)

    def get_training_status(self, db: Session) -> dict:
        count = count_completed_interviews(db, self.company_id)
        return {
            "completed_interviews": count,
            "required": MIN_INTERVIEWS_FOR_COMPANY_MODEL,
            "ready": count >= MIN_INTERVIEWS_FOR_COMPANY_MODEL,
            "progress_pct": min(100.0, count / MIN_INTERVIEWS_FOR_COMPANY_MODEL * 100),
            "has_company_model": self.has_company_model(),
            "model_version":  self._active_model.version  if self._active_model else None,
            "model_accuracy": self._active_model.accuracy if self._active_model else None,
        }

    @staticmethod
    def company_models_dir(company_id: str) -> Path:
        return _COMPANY_MODELS_BASE / company_id
