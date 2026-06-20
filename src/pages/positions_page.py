"""Gerenciamento de vagas: criar, listar e excluir."""

import streamlit as st
from src.database.session import SessionLocal
from src.database.crud import get_positions_by_company, create_position, delete_position
from src.auth.session_state import get_company_id

NIVEIS = ["Junior", "Pleno", "Sênior", "Lead", "Diretor"]


def render_positions_page() -> None:
    st.markdown("## 📋 Vagas")
    st.divider()

    company_id = get_company_id()
    db = SessionLocal()
    try:
        positions = get_positions_by_company(db, company_id)

        if not positions:
            st.info("Nenhuma vaga cadastrada ainda.")
        else:
            for pos in positions:
                with st.expander(
                    f"**{pos.title}** — {pos.department or '—'} | {pos.nivel or '—'} | {pos.faixa_salarial or '—'}"
                ):
                    if pos.descricao:
                        st.markdown(f"_{pos.descricao}_")
                    c1, c2 = st.columns(2)
                    if pos.skills_required_json:
                        c1.markdown(f"**Técnicas:** {', '.join(pos.skills_required_json)}")
                    if pos.habilidades_comportamentais_json:
                        c2.markdown(f"**Comportamentais:** {', '.join(pos.habilidades_comportamentais_json)}")
                    if pos.position_weights_json:
                        st.caption(f"Pesos: {pos.position_weights_json}")
                    if st.button("🗑️ Excluir", key=f"del_{pos.id}"):
                        delete_position(db, pos.id, company_id)
                        st.success("Vaga excluída.")
                        st.rerun()

        st.divider()
        st.markdown("### ➕ Nova Vaga")
        _render_create_form(db, company_id)
    finally:
        db.close()


def _render_create_form(db, company_id: str) -> None:
    with st.form("new_position_form"):
        c1, c2 = st.columns(2)
        title = c1.text_input("Título *")
        department = c2.text_input("Departamento")
        nivel = c1.selectbox("Nível", NIVEIS, index=1)
        exp_min = c2.number_input("Exp. mínima (anos)", 0, 20, 2)
        faixa = st.text_input("Faixa Salarial", placeholder="R$ 8.000 - R$ 14.000")
        descricao = st.text_area("Descrição", height=80)

        st.markdown("**Habilidades Técnicas** (uma por linha)")
        skills_text = st.text_area("Técnicas", height=80, label_visibility="collapsed",
                                    placeholder="Python\nSQL\nDocker")
        st.markdown("**Habilidades Comportamentais** (uma por linha)")
        behav_text = st.text_area("Comportamentais", height=80, label_visibility="collapsed",
                                   placeholder="Comunicação\nTrabalho em equipe")

        st.markdown("**Pesos de Avaliação** (devem somar 1.0)")
        wc1, wc2, wc3, wc4, wc5 = st.columns(5)
        w_tech  = wc1.number_input("Técnico",      0.0, 1.0, 0.35, 0.05)
        w_comm  = wc2.number_input("Comunicação",  0.0, 1.0, 0.15, 0.05)
        w_team  = wc3.number_input("Equipe",       0.0, 1.0, 0.15, 0.05)
        w_soft  = wc4.number_input("Soft Skills",  0.0, 1.0, 0.15, 0.05)
        w_grow  = wc5.number_input("Crescimento",  0.0, 1.0, 0.20, 0.05)

        submitted = st.form_submit_button("✅ Criar Vaga", use_container_width=True)

    if submitted:
        if not title.strip():
            st.error("Título obrigatório.")
            return
        weights = {
            "technical_skills": round(w_tech, 2),
            "communication":    round(w_comm, 2),
            "teamwork":         round(w_team, 2),
            "soft_skills":      round(w_soft, 2),
            "growth_potential": round(w_grow, 2),
        }
        if abs(sum(weights.values()) - 1.0) > 0.01:
            st.error(f"Pesos devem somar 1.0 (atual: {sum(weights.values()):.2f}).")
            return

        create_position(
            db, company_id,
            title=title.strip(),
            department=department.strip() or None,
            nivel=nivel,
            skills_required=[s.strip() for s in skills_text.splitlines() if s.strip()],
            behavioral_skills=[b.strip() for b in behav_text.splitlines() if b.strip()],
            experiencia_minima=int(exp_min),
            faixa_salarial=faixa.strip() or None,
            descricao=descricao.strip() or None,
            position_weights=weights,
        )
        st.success(f"✅ Vaga **{title}** criada!")
        st.rerun()
