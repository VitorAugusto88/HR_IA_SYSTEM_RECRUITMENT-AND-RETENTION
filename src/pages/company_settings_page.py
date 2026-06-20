"""Configurações de cultura e perfil da empresa."""

import streamlit as st
from src.database.session import SessionLocal
from src.database.crud import get_company_by_id, update_company_culture
from src.auth.session_state import get_company_id


def render_company_settings() -> None:
    st.markdown("## ⚙️ Configurações da Empresa")
    st.divider()

    db = SessionLocal()
    try:
        company = get_company_by_id(db, get_company_id())
        if not company:
            st.error("Empresa não encontrada.")
            return

        st.markdown(f"### {company.name}")
        culture = company.culture_json or {}
        valores = company.valores_json or []

        with st.form("culture_form"):
            st.markdown("#### Identidade Cultural")
            missao = st.text_area("Missão", value=culture.get("missao", ""), height=80)
            c1, c2 = st.columns(2)
            ambiente = c1.text_input("Modelo de trabalho",
                                      value=culture.get("ambiente", ""),
                                      placeholder="Ex: Híbrido (3 dias presencial)")
            lideranca = c2.text_input("Estilo de liderança",
                                       value=culture.get("estilo_lideranca", ""),
                                       placeholder="Ex: Liderança servidora")
            comunicacao = st.text_input("Tom de comunicação",
                                         value=culture.get("tom_comunicacao", ""),
                                         placeholder="Ex: Informal mas profissional")
            st.markdown("#### Valores (um por linha)")
            valores_text = st.text_area("Valores", value="\n".join(valores), height=120,
                                         placeholder="Inovação contínua\nColaboração")
            saved = st.form_submit_button("💾 Salvar", use_container_width=True)

        if saved:
            new_culture = {
                "missao": missao.strip(),
                "ambiente": ambiente.strip(),
                "estilo_lideranca": lideranca.strip(),
                "tom_comunicacao": comunicacao.strip(),
            }
            new_valores = [v.strip() for v in valores_text.splitlines() if v.strip()]
            update_company_culture(db, get_company_id(), new_culture, new_valores)
            st.success("✅ Configurações salvas!")
            st.rerun()
    finally:
        db.close()
