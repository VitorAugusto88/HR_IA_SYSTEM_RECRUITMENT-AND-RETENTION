"""Página de candidatos: lista entrevistas persistidas e reabre o veredito completo."""

import streamlit as st
from src.database.session import SessionLocal
from src.database.crud import get_interviews_by_company, get_interview_detail
from src.auth.session_state import get_company_id

REC_COLORS = {"APROVADO": "🟢", "APROVADO_COM_RESSALVAS": "🟡", "REPROVADO": "🔴"}


def predictions_from_interview(row: dict) -> dict:
    """
    Reconstrói o dict de predições a partir de uma entrevista persistida.
    Usa report['predictions'] (entrevistas novas, com attrition completo);
    cai em fallback seguro para registros antigos salvos antes do fix.
    """
    report = row.get("report") or {}
    preds = report.get("predictions")
    if preds:
        return preds
    return {
        "compatibility": row.get("compatibility") or {
            "compatibilidade_vaga": 0.0,
            "compatibilidade_cultura": 0.0,
            "potencial_crescimento": 0.0,
        },
        "cluster": row.get("cluster") or {
            "perfil": "N/D", "cluster": -1, "fit_score": 0.0, "distancias": {},
        },
        "attrition": {
            "probabilidade_sair": 0.0, "risco": "N/D",
            "threshold_modelo": 0.5, "predicao_binaria": 0,
        },
        "explanation": {},
    }


def render_candidates_page() -> None:
    company_id = get_company_id()

    selected = st.session_state.get("selected_candidate_interview_id")
    if selected:
        _render_detail(company_id, selected)
        return

    st.markdown("## 👥 Candidatos")
    st.divider()

    db = SessionLocal()
    try:
        rows = get_interviews_by_company(db, company_id)
    finally:
        db.close()

    if not rows:
        st.info("Nenhum candidato entrevistado ainda. Realize entrevistas para vê-los aqui.")
        return

    st.caption(f"{len(rows)} entrevista(s) registrada(s)")
    for row in rows:
        nlp = row.get("nlp_analysis") or {}
        rec = nlp.get("recomendacao", "—")
        concluida = row["status"] == "concluida"
        c1, c2, c3, c4 = st.columns([3, 3, 2, 2])
        c1.markdown(f"**{row['candidate_name']}**")
        c2.markdown(row["position_title"])
        if concluida:
            c3.markdown(f"{REC_COLORS.get(rec, '⚪')} {rec.replace('_', ' ')}")
            if c4.button("Ver veredito", key=f"see_{row['interview_id']}",
                         use_container_width=True):
                st.session_state["selected_candidate_interview_id"] = row["interview_id"]
                st.rerun()
        else:
            c3.markdown("⏳ Em progresso")
        st.divider()


def _render_detail(company_id: str, interview_id: str) -> None:
    if st.button("⬅️ Voltar para Candidatos"):
        st.session_state.pop("selected_candidate_interview_id", None)
        st.rerun()

    db = SessionLocal()
    try:
        detail = get_interview_detail(db, interview_id, company_id)
    finally:
        db.close()

    if not detail or not detail.get("nlp_analysis"):
        st.error("Entrevista não encontrada ou sem análise registrada.")
        return

    # Hidrata o session_state com os dados persistidos e reutiliza a tela final.
    st.session_state["nlp_analysis"] = detail["nlp_analysis"]
    st.session_state["predictions"] = predictions_from_interview(detail)
    st.session_state["candidate_info"] = {
        k: (v if v is not None else "N/D") for k, v in detail["candidate"].items()
    }

    from app import render_results
    render_results(detail["position"], interview_id)
