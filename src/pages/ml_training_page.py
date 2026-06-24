"""Página de treinamento do modelo de RETENÇÃO da empresa."""

import os
import tempfile
import streamlit as st
import pandas as pd
from src.database.session import SessionLocal
from src.auth.session_state import get_company_id
from src.ml.selector import ModelSelector
from src.ml.trainer import (
    train_from_csv, validate_csv, normalize_columns,
    REQUIRED_ACCESSIBLE, OPTIONAL_ACCESSIBLE,
)

_PRIVACY_NOTICE = (
    "Os dados enviados serão usados para treinar o modelo de retenção da sua "
    "empresa e gerar a análise de risco do seu time. Ficam armazenados de forma "
    "privada, vinculados apenas à sua conta, e não são compartilhados nem usados "
    "para treinar modelos de outras empresas."
)


def render_ml_training_page() -> None:
    st.markdown("## 🤖 Modelo de Retenção da Empresa")
    st.caption(
        "Treine um modelo com o histórico de funcionários da sua empresa para "
        "identificar quem está em risco de sair."
    )
    st.divider()

    company_id = get_company_id()
    db = SessionLocal()
    try:
        selector = ModelSelector(db, company_id)
        status = selector.get_training_status(db)

        c1, c2, c3 = st.columns(3)
        c1.metric("Entrevistas concluídas", status["completed_interviews"])
        c2.metric("Meta (treino por entrevistas)", status["required"])
        c3.metric("Modelo ativo",
                  f"v{status['model_version']}" if status["has_company_model"] else "Global")

        if status["has_company_model"]:
            st.success(
                f"✅ Modelo de retenção ativo — versão {status['model_version']}"
                + (f" | acurácia {status['model_accuracy']:.1%}"
                   if status["model_accuracy"] is not None else "")
            )
        else:
            st.info(
                "Ainda não há modelo de retenção treinado. Envie o histórico de "
                "funcionários abaixo para criar o seu."
            )

        st.divider()
        st.markdown("### 📁 Treinar com o Histórico de Funcionários (CSV / Excel)")
        st.markdown(
            "Envie uma planilha com **funcionários atuais e ex-funcionários**, "
            "marcando quem saiu. O modelo aprende com quem já saiu para apontar "
            "quem corre risco hoje."
        )

        cc1, cc2 = st.columns(2)
        with cc1:
            st.markdown("**Colunas obrigatórias**")
            st.code("Saiu, " + ", ".join(REQUIRED_ACCESSIBLE))
            st.caption("`Saiu`: 0 = ainda na empresa · 1 = desligado. Inclua **ambos**.")
        with cc2:
            st.markdown("**Colunas opcionais** (melhoram o modelo se existirem)")
            st.code(", ".join(OPTIONAL_ACCESSIBLE))
            st.caption("Aceitamos nomes em PT e EN (ex.: `Idade`/`Age`, `Salario`/`MonthlyIncome`).")

        st.caption(f"Mínimo de 50 linhas. 🔒 {_PRIVACY_NOTICE}")

        uploaded = st.file_uploader("Selecione o CSV", type=["csv"])
        if uploaded:
            df_preview = normalize_columns(pd.read_csv(uploaded))
            uploaded.seek(0)

            errors = validate_csv(df_preview)
            if errors:
                for e in errors:
                    st.error(e)
            else:
                ativos = int((df_preview["Saiu"] == 0).sum())
                saidos = int((df_preview["Saiu"] == 1).sum())
                st.success(
                    f"✅ Planilha válida — {len(df_preview)} registros "
                    f"({ativos} ativos · {saidos} desligados)"
                )
                st.dataframe(df_preview.head(5), use_container_width=True)

                if st.button("🚀 Iniciar Treinamento", use_container_width=True):
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="wb") as tmp:
                        tmp.write(uploaded.read())
                        tmp_path = tmp.name

                    with st.spinner("⏳ Treinando o modelo de retenção... pode levar até alguns minutos."):
                        try:
                            metrics = train_from_csv(db, company_id, tmp_path)
                            st.success(
                                f"✅ Treinamento concluído com **{metrics['model_name']}**! "
                                f"Acurácia: **{metrics['accuracy']:.1%}** | "
                                f"Precisão: **{metrics['precision']:.1%}** | "
                                f"Recall: **{metrics['recall']:.1%}** | "
                                f"F1: **{metrics['f1']:.1%}** | "
                                f"AUC: **{metrics['auc']:.2f}** | "
                                f"Amostras: {metrics['n_samples']}"
                            )
                            st.caption(
                                "Features usadas: " + ", ".join(metrics["feature_cols"])
                            )
                            st.info("Veja os funcionários em risco no **📈 Dashboard Analytics**.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(f"Dados inválidos: {exc}")
                        except Exception as exc:
                            st.error(f"Erro no treinamento: {exc}")
                        finally:
                            os.unlink(tmp_path)

        st.divider()
        st.markdown("### 📊 Alternativa — Treinar por Entrevistas")
        st.caption(
            f"Com {status['required']} entrevistas concluídas, o sistema também "
            "poderá treinar usando dados reais de candidatos avaliados."
        )
        st.progress(
            status["progress_pct"] / 100,
            text=f"{status['completed_interviews']}/{status['required']} entrevistas concluídas",
        )
    finally:
        db.close()
