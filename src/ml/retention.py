"""Pontua os funcionários ativos da empresa com o modelo de retenção treinado."""

import joblib
import numpy as np
import pandas as pd

from src.database.crud import get_active_model
from src.ml.selector import ModelSelector
from src.ml.trainer import normalize_columns


def _to_native(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    return v


def score_active_employees(db, company_id) -> dict | None:
    """
    Retorna {employees, summary} com o risco de saída de cada funcionário ATIVO
    (Saiu == 0) da empresa, ou None se não houver modelo/dataset da empresa.
    """
    model_row = get_active_model(db, company_id, "attrition")
    if not model_row:
        return None
    out = ModelSelector.company_models_dir(company_id)
    csv = out / "dataset.csv"
    if not csv.exists():
        return None

    df = normalize_columns(pd.read_csv(csv))
    if "Saiu" not in df.columns:
        return None

    feature_cols = joblib.load(out / "feature_cols.joblib")
    le_dict      = joblib.load(out / "label_encoders.joblib")
    threshold    = float(joblib.load(out / "attrition_threshold.joblib"))
    model        = joblib.load(out / "attrition_model.joblib")

    ativos = df[df["Saiu"] == 0].copy().reset_index(drop=True)
    if ativos.empty:
        return {"employees": [],
                "summary": {"total_ativos": 0,
                            "por_faixa": {"alto": 0, "medio": 0, "baixo": 0},
                            "risco_medio": 0.0}}

    X = ativos.reindex(columns=feature_cols).copy()
    for col, le in le_dict.items():
        if col in X.columns:
            classes = set(le.classes_)
            X[col] = X[col].astype(str).map(
                lambda v: le.transform([v])[0] if v in classes else 0)
    X = X.apply(pd.to_numeric, errors="coerce")
    X = X.fillna(X.median(numeric_only=True)).fillna(0)

    proba = model.predict_proba(X)[:, 1]

    hi = max(threshold, 0.5)
    lo = threshold * 0.6

    def faixa(p):
        return "alto" if p >= hi else ("medio" if p >= lo else "baixo")

    nomes = (ativos["Nome"].astype(str).tolist()
             if "Nome" in ativos.columns
             else [f"Funcionário #{i + 1}" for i in range(len(ativos))])

    employees = sorted(
        [
            {
                "indice": int(i),
                "nome": nomes[i],
                "risco": float(p),
                "faixa": faixa(p),
                **{c: _to_native(ativos[c][i]) for c in feature_cols
                   if c in ativos.columns},
            }
            for i, p in enumerate(proba)
        ],
        key=lambda e: e["risco"], reverse=True,
    )

    por_faixa = {f: sum(1 for e in employees if e["faixa"] == f)
                 for f in ["alto", "medio", "baixo"]}
    return {
        "employees": employees,
        "summary": {
            "total_ativos": len(employees),
            "por_faixa": por_faixa,
            "risco_medio": float(proba.mean()),
        },
    }
