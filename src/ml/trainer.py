"""
Treina o modelo de RETENÇÃO da empresa a partir de um CSV de funcionários.

O CSV deve conter o histórico de colaboradores com uma coluna de desfecho
(`Saiu`/`Attrition`, 0 = ficou, 1 = saiu) e colunas acessíveis (salário, tempo
de empresa, idade, etc.). A metodologia de treino espelha o notebook
`notebooks/02_analise_exploratoria.ipynb`:

- SMOTE dentro de um ImbPipeline (sem vazamento entre treino e validação)
- Optuna (busca bayesiana) para o XGBoost, avaliado out-of-fold
- Comparação de 4 modelos, escolha do melhor por CV F1 (OOF)
- Threshold operacional calibrado pela curva Precision-Recall
- KMeans com K escolhido pelo Silhouette Score + PCA(2) + nomes dinâmicos
"""

import unicodedata
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sqlalchemy.orm import Session

from sklearn.model_selection import (train_test_split, cross_val_predict,
                                     StratifiedKFold)
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, average_precision_score,
                             precision_recall_curve, silhouette_score)
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline

from src.database.crud import register_model, register_dataset, update_dataset_status
from src.ml.selector import ModelSelector

RANDOM_STATE = 42

# ── Schema acessível ─────────────────────────────────────────────────────────

# Coluna de desfecho (target) — aceita vários nomes; sempre vira "Saiu".
LABEL_ALIASES = ["saiu", "attrition", "desligado", "turnover", "left"]

# Mapeamento nome-no-arquivo (normalizado) -> nome canônico.
_COLUMN_MAP = {
    "idade": "Idade", "age": "Idade",
    "salario": "Salario", "monthlyincome": "Salario",
    "remuneracao": "Salario", "salariomensal": "Salario",
    "tempoempresaanos": "TempoEmpresaAnos", "tempodeempresa": "TempoEmpresaAnos",
    "yearsatcompany": "TempoEmpresaAnos", "tempocasa": "TempoEmpresaAnos",
    "tempoempresa": "TempoEmpresaAnos",
    "faltas12m": "Faltas12m", "faltas": "Faltas12m", "absenteismo": "Faltas12m",
    "horasextras": "HorasExtras", "overtime": "HorasExtras",
    "tempodesdeultimapromocaoanos": "AnosDesdeUltimaPromocao",
    "anosdesdeultimapromocao": "AnosDesdeUltimaPromocao",
    "yearssincelastpromotion": "AnosDesdeUltimaPromocao",
    "notadesempenho": "NotaDesempenho", "performancerating": "NotaDesempenho",
    "avaliacaodesempenho": "NotaDesempenho",
    "departamento": "Departamento", "department": "Departamento",
    "cargo": "Cargo", "nivel": "Nivel", "joblevel": "Nivel",
    "satisfacaotrabalho": "SatisfacaoTrabalho", "jobsatisfaction": "SatisfacaoTrabalho",
    "tipocontrato": "TipoContrato", "contrato": "TipoContrato",
    "nome": "Nome", "name": "Nome", "funcionario": "Nome",
}

REQUIRED_ACCESSIBLE = ["Salario", "TempoEmpresaAnos", "Idade"]
OPTIONAL_ACCESSIBLE = ["Faltas12m", "HorasExtras", "AnosDesdeUltimaPromocao",
                       "NotaDesempenho", "Departamento", "Cargo", "Nivel",
                       "SatisfacaoTrabalho", "TipoContrato"]
_MIN_ROWS = 50
_GLOBAL_MODELS = Path("models")


def _key(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return s.lower().replace(" ", "").replace("_", "").replace("-", "").strip()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renomeia colunas para nomes canônicos; o desfecho vira 'Saiu'."""
    label_keys = {_key(a) for a in LABEL_ALIASES}
    rename = {}
    for col in df.columns:
        k = _key(col)
        if k in label_keys:
            rename[col] = "Saiu"
        elif k in _COLUMN_MAP:
            rename[col] = _COLUMN_MAP[k]
    return df.rename(columns=rename)


def validate_csv(df: pd.DataFrame) -> list[str]:
    """Valida o DataFrame JÁ normalizado (passe por normalize_columns antes)."""
    errors = []
    if "Saiu" not in df.columns:
        errors.append("Coluna de desfecho ausente: inclua 'Saiu' (0=ficou, 1=saiu).")
    if len(df) < _MIN_ROWS:
        errors.append(
            f"O arquivo deve ter pelo menos {_MIN_ROWS} linhas (encontrado: {len(df)})."
        )
    missing = [c for c in REQUIRED_ACCESSIBLE if c not in df.columns]
    if missing:
        errors.append(f"Colunas obrigatórias ausentes: {', '.join(missing)}")
    if "Saiu" in df.columns and df["Saiu"].nunique() < 2:
        errors.append(
            "A coluna 'Saiu' precisa conter as duas classes "
            "(funcionários que ficaram E que saíram)."
        )
    return errors


def resolve_feature_columns(df: pd.DataFrame) -> list[str]:
    """Features = obrigatórias presentes + opcionais presentes (sem o target/Nome)."""
    return ([c for c in REQUIRED_ACCESSIBLE if c in df.columns]
            + [c for c in OPTIONAL_ACCESSIBLE if c in df.columns])


# ── Treino por entrevistas (mantido da Task 4.3) ─────────────────────────────

def build_training_df(interview_rows: list[dict]) -> pd.DataFrame:
    """Constrói DataFrame a partir de entrevistas concluídas (caminho alternativo)."""
    educ_map = {"Ensino Médio": 1, "Graduação": 2, "Pós-Graduação": 3,
                "Mestrado": 4, "Doutorado": 5}
    records = []
    for row in interview_rows:
        s = row["nlp_scores"]
        records.append({
            "Age":                row.get("candidate_age", 30),
            "TotalWorkingYears":  row.get("candidate_experience", 3),
            "NumCompaniesWorked": row.get("candidate_previous_companies", 2),
            "Education":          educ_map.get(row.get("candidate_education", "Graduação"), 2),
            "SoftSkillsScore":     s.get("soft_skills", 7),
            "TechnicalSkillsScore":s.get("technical_skills", 7),
            "LeadershipScore":     s.get("leadership", 6),
            "CommunicationScore":  s.get("communication", 7),
            "AdaptabilityScore":   s.get("adaptability", 6.5),
            "InnovationScore":     s.get("innovation", 6),
            "TeamworkScore":       s.get("teamwork", 7),
            "CultureFitScore":     s.get("culture_fit", 7),
            "EngagementScore":     s.get("engagement_potential", 7),
            "GrowthPotential":     s.get("growth_potential", 7),
            "JobSatisfaction":     int(s.get("job_satisfaction_potential", 3)),
            "WorkLifeBalance":     int(s.get("work_life_balance_expectation", 3)),
        })
    return pd.DataFrame(records)


# ── Treino de retenção via CSV (espelha o notebook) ──────────────────────────

def train_from_csv(db: Session, company_id: str, csv_path: str,
                   n_trials: int = 20) -> dict:
    """
    Treina o modelo de retenção a partir do CSV. Lança ValueError se inválido.
    Retorna métricas: accuracy, precision, recall, f1, auc, threshold,
    model_name, n_samples, feature_cols.
    """
    raw = pd.read_csv(csv_path)
    df = normalize_columns(raw)
    errors = validate_csv(df)
    if errors:
        raise ValueError("; ".join(errors))

    dataset = register_dataset(db, company_id, csv_path, row_count=len(df))
    update_dataset_status(db, dataset.id, "em_treinamento")
    try:
        metrics = _train(db, company_id, df, raw, n_trials)
        update_dataset_status(db, dataset.id, "sucesso")
        return metrics
    except Exception as exc:
        update_dataset_status(db, dataset.id, "erro", str(exc))
        raise


def _safe_smote(y) -> SMOTE:
    """SMOTE com k_neighbors ajustado à classe minoritária (robustez a desbalanceio)."""
    minority = int(pd.Series(y).value_counts().min())
    k = max(1, min(5, minority - 1))
    return SMOTE(random_state=RANDOM_STATE, k_neighbors=k)


def _build_pipeline(model, y, use_scaler=False) -> ImbPipeline:
    steps = []
    if use_scaler:
        steps.append(("scaler", StandardScaler()))
    steps.append(("smote", _safe_smote(y)))
    steps.append(("model", model))
    return ImbPipeline(steps)


def _find_best_threshold(y_true, y_proba) -> tuple[float, float]:
    prec, rec, thresholds = precision_recall_curve(y_true, y_proba)
    f1_curve = 2 * prec * rec / (prec + rec + 1e-9)
    best_idx = int(np.argmax(f1_curve[:-1]))
    return float(thresholds[best_idx]), float(f1_curve[:-1][best_idx])


def _train(db: Session, company_id: str, df: pd.DataFrame,
           raw: pd.DataFrame, n_trials: int) -> dict:
    out = ModelSelector.company_models_dir(company_id)
    out.mkdir(parents=True, exist_ok=True)

    feature_cols = resolve_feature_columns(df)

    # 1. Encoding de categóricas + imputação (espelha célula 21)
    le_dict = {}
    work = df[feature_cols + ["Saiu"]].copy()
    for col in work[feature_cols].select_dtypes(include=["object", "string"]).columns:
        le = LabelEncoder()
        work[col] = le.fit_transform(work[col].astype(str))
        le_dict[col] = le
    medians = work[feature_cols].median(numeric_only=True)
    work[feature_cols] = work[feature_cols].fillna(medians)

    X = work[feature_cols]
    y = work["Saiu"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    # 2. Optuna no XGBoost — avaliação out-of-fold honesta (célula 24)
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial):
        params = {
            "n_estimators":     trial.suggest_int("n_estimators", 100, 400),
            "max_depth":        trial.suggest_int("max_depth", 3, 8),
            "learning_rate":    trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "subsample":        trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
            "gamma":            trial.suggest_float("gamma", 0, 5),
            "reg_alpha":        trial.suggest_float("reg_alpha", 0, 1),
            "reg_lambda":       trial.suggest_float("reg_lambda", 0.5, 2),
            "eval_metric": "logloss", "verbosity": 0, "random_state": RANDOM_STATE,
        }
        pipe = _build_pipeline(XGBClassifier(**params), y_train)
        oof = cross_val_predict(pipe, X_train, y_train, cv=cv,
                                method="predict_proba", n_jobs=1)[:, 1]
        _, f1c = _find_best_threshold(y_train, oof)
        return f1c

    study = optuna.create_study(direction="maximize")
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    best_xgb = {**study.best_params, "eval_metric": "logloss",
                "verbosity": 0, "random_state": RANDOM_STATE}

    # 3. Comparar os 4 modelos com o mesmo protocolo (célula 26)
    model_specs = {
        "Logistic Regression": (LogisticRegression(max_iter=1000, C=0.5,
                                                    random_state=RANDOM_STATE), True),
        "Random Forest": (RandomForestClassifier(n_estimators=300, max_depth=12,
                                                 min_samples_leaf=2,
                                                 random_state=RANDOM_STATE), False),
        "Gradient Boosting": (GradientBoostingClassifier(n_estimators=300, max_depth=5,
                                                         learning_rate=0.05, subsample=0.8,
                                                         random_state=RANDOM_STATE), False),
        "XGBoost (Optuna)": (XGBClassifier(**best_xgb), False),
    }

    results = {}
    for name, (model, use_scaler) in model_specs.items():
        pipe = _build_pipeline(model, y_train, use_scaler=use_scaler)
        oof = cross_val_predict(pipe, X_train, y_train, cv=cv,
                                method="predict_proba", n_jobs=1)[:, 1]
        best_thr, cv_f1 = _find_best_threshold(y_train, oof)

        pipe.fit(X_train, y_train)
        y_proba = pipe.predict_proba(X_test)[:, 1]
        y_pred = (y_proba >= best_thr).astype(int)
        results[name] = {
            "pipeline": pipe, "threshold": best_thr, "cv_f1": cv_f1,
            "accuracy":  float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred, zero_division=0)),
            "recall":    float(recall_score(y_test, y_pred, zero_division=0)),
            "f1":        float(f1_score(y_test, y_pred, zero_division=0)),
            "auc":       float(roc_auc_score(y_test, y_proba)),
            "ap":        float(average_precision_score(y_test, y_proba)),
        }

    best_name = max(results, key=lambda n: results[n]["cv_f1"])
    best = results[best_name]

    # 4. Clustering: K pelo Silhouette + PCA(2) + nomes dinâmicos (células 33/35)
    numeric_feats = [c for c in feature_cols if c not in le_dict]
    cluster_feats = numeric_feats or feature_cols
    scaler_cluster = StandardScaler()
    Xc = scaler_cluster.fit_transform(work[cluster_feats].fillna(0))

    k_max = min(10, max(2, len(work) // 10))
    sils = {}
    for k in range(2, k_max + 1):
        labels = KMeans(n_clusters=k, random_state=RANDOM_STATE,
                        n_init=10).fit_predict(Xc)
        if len(set(labels)) > 1:
            sils[k] = silhouette_score(Xc, labels)
    best_k = max(sils, key=sils.get) if sils else 2

    kmeans = KMeans(n_clusters=best_k, random_state=RANDOM_STATE, n_init=10)
    cluster_labels = kmeans.fit_predict(Xc)
    pca = PCA(n_components=2, random_state=RANDOM_STATE).fit(Xc)

    # Nomeação relativa: ranqueia clusters pela média padronizada das features
    comp = pd.DataFrame(Xc, columns=cluster_feats)
    comp["__c"] = cluster_labels
    ranked = comp.groupby("__c").mean().sum(axis=1).sort_values(ascending=False)
    cluster_names = {}
    ranked_idx = list(ranked.index)
    for i, c in enumerate(ranked_idx):
        if i == 0:
            cluster_names[int(c)] = "Alto Potencial"
        elif i == len(ranked_idx) - 1:
            cluster_names[int(c)] = "Em Desenvolvimento"
        else:
            cluster_names[int(c)] = "Intermediário"

    # 5. Persistência (célula 38) na pasta da empresa
    joblib.dump(best["pipeline"],  out / "attrition_model.joblib")
    joblib.dump(best["threshold"], out / "attrition_threshold.joblib")
    joblib.dump(feature_cols,      out / "feature_cols.joblib")
    joblib.dump(le_dict,           out / "label_encoders.joblib")
    joblib.dump(kmeans,            out / "kmeans_model.joblib")
    joblib.dump(scaler_cluster,    out / "scaler_cluster.joblib")
    joblib.dump(cluster_feats,     out / "cluster_features.joblib")
    joblib.dump(pca,               out / "pca_model.joblib")
    joblib.dump(cluster_names,     out / "cluster_names.joblib")
    raw.to_csv(out / "dataset.csv", index=False)

    register_model(db, company_id, "attrition",
                   model_path=str(out / "attrition_model.joblib"),
                   accuracy=best["accuracy"], precision=best["precision"],
                   recall=best["recall"])

    return {"accuracy": best["accuracy"], "precision": best["precision"],
            "recall": best["recall"], "f1": best["f1"], "auc": best["auc"],
            "threshold": best["threshold"], "model_name": best_name,
            "n_samples": len(df), "feature_cols": feature_cols}
