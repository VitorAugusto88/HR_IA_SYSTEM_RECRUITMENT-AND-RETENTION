"""Configurações da empresa: identidade cultural, valores, perfil ideal e benefícios."""

import streamlit as st
import plotly.graph_objects as go
from src.database.session import SessionLocal
from src.database.crud import get_company_by_id, update_company_culture
from src.auth.session_state import get_company_id

_GREEN = "#059669"
_DARK = "#1f2937"

# Dimensões do "Perfil Ideal" — usadas nas sliders e no radar (1–10).
PERFIL_DIMENSIONS = [
    "Adaptabilidade",
    "Autonomia",
    "Colaboração",
    "Inovação",
    "Crescimento",
    "Foco em Resultados",
]


def _radar(perfil: dict) -> go.Figure:
    labels = list(perfil.keys())
    vals = list(perfil.values())
    fig = go.Figure(
        go.Scatterpolar(
            r=vals + [vals[0]],
            theta=labels + [labels[0]],
            fill="toself",
            fillcolor="rgba(5,150,105,.12)",
            line=dict(color=_GREEN, width=2),
        )
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 10]), bgcolor="white"),
        height=400,
        paper_bgcolor="white",
        font=dict(color=_DARK),
        title="Perfil Cultural Ideal",
    )
    return fig


def render_company_settings() -> None:
    st.markdown("## ⚙️ Minha Empresa")
    st.caption("Identidade cultural, valores, perfil ideal e benefícios da sua empresa. "
               "Esses dados alimentam as perguntas e a avaliação da IA.")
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
        perfil_atual = culture.get("perfil_ideal", {}) or {}
        beneficios = culture.get("beneficios", []) or []

        with st.form("company_form"):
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
                                        placeholder="Inovação contínua\nColaboração",
                                        label_visibility="collapsed")

            st.markdown("#### Perfil Ideal (intensidade de 1 a 10)")
            st.caption("Defina o quanto cada dimensão é valorizada na sua empresa.")
            perfil_scores = {}
            cols = st.columns(2)
            for i, dim in enumerate(PERFIL_DIMENSIONS):
                perfil_scores[dim] = cols[i % 2].slider(
                    dim, min_value=1, max_value=10,
                    value=int(perfil_atual.get(dim, 7)),
                )

            st.markdown("#### Benefícios (um por linha)")
            beneficios_text = st.text_area("Benefícios", value="\n".join(beneficios),
                                           height=120,
                                           placeholder="Plano de saúde\nVale-refeição\nHome office",
                                           label_visibility="collapsed")

            saved = st.form_submit_button("💾 Salvar", use_container_width=True)

        if saved:
            new_culture = {
                "missao": missao.strip(),
                "ambiente": ambiente.strip(),
                "estilo_lideranca": lideranca.strip(),
                "tom_comunicacao": comunicacao.strip(),
                "perfil_ideal": perfil_scores,
                "beneficios": [b.strip() for b in beneficios_text.splitlines() if b.strip()],
            }
            new_valores = [v.strip() for v in valores_text.splitlines() if v.strip()]
            update_company_culture(db, get_company_id(), new_culture, new_valores)
            st.success("✅ Configurações salvas!")
            st.rerun()

        # ── Visão consolidada ────────────────────────────────────────────────
        st.divider()
        st.markdown("### 📌 Resumo da Cultura")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Missão")
            st.info(culture.get("missao") or "_Não informada_")
            st.markdown("#### Valores")
            if valores:
                for v in valores:
                    st.markdown(f"- {v}")
            else:
                st.caption("_Nenhum valor cadastrado_")
            st.markdown(
                f"#### Ambiente\n"
                f"**Modelo:** {culture.get('ambiente') or '—'}  \n"
                f"**Liderança:** {culture.get('estilo_lideranca') or '—'}  \n"
                f"**Comunicação:** {culture.get('tom_comunicacao') or '—'}"
            )
            st.markdown("#### Benefícios")
            if beneficios:
                for b in beneficios:
                    st.markdown(f"- {b}")
            else:
                st.caption("_Nenhum benefício cadastrado_")
        with col2:
            if perfil_atual:
                st.plotly_chart(_radar(perfil_atual), use_container_width=True)
            else:
                st.info("Defina o **Perfil Ideal** acima e salve para ver o radar cultural.")
    finally:
        db.close()
