"""
Interface de RH com IA — TechNova Solutions  (versão melhorada)
Melhorias: comparação de candidatos, follow-up dinâmico, explicação de fatores,
           exportação de relatório, mais vagas, UX aprimorada.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys, os, json, io
from datetime import datetime
from io import BytesIO

sys.path.insert(0, os.path.dirname(__file__))

from src.ml_predictor import compare_candidates

GREEN = "#059669"
GREEN_DARK = "#064e3b"
GREEN_LIGHT = "#d1fae5"
RED = "#dc2626"
DARK = "#111827"
GRAY = "#6b7280"
BLUE = "#2563eb"

st.set_page_config(
    page_title="TechNova HR",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
  .stApp { background:#fff; }
  .stApp,.stApp p,.stApp span,.stApp label,.stApp li,.stApp div { color:#111827 !important; }
  h1,h2,h3,h4 { color:#111827 !important; font-weight:700 !important; }
  section[data-testid="stSidebar"] { background:#f9fafb; border-right:1px solid #e5e7eb; }
  section[data-testid="stSidebar"] p,section[data-testid="stSidebar"] span,
  section[data-testid="stSidebar"] label,section[data-testid="stSidebar"] h2,
  section[data-testid="stSidebar"] h3 { color:#111827 !important; }
  .stButton>button { background:#059669 !important; color:#fff !important; border:none !important; border-radius:8px !important; font-weight:600 !important; }
  .stButton>button:hover { background:#047857 !important; }
  .stFormSubmitButton>button { background:#059669 !important; color:#fff !important; border:none !important; border-radius:8px !important; font-weight:600 !important; }
  div[data-testid="stMetric"] { background:#fff; border:1px solid #e5e7eb; border-radius:10px; padding:.8rem; }
  div[data-testid="stMetric"] label { color:#6b7280 !important; font-size:.85rem !important; }
  div[data-testid="stMetric"] div[data-testid="stMetricValue"] { color:#111827 !important; font-weight:700 !important; }
  .stProgress>div>div { background:#059669 !important; }
  .header-bar { background:#059669; padding:2rem; border-radius:12px; margin-bottom:1.5rem; }
  .header-bar h1 { color:#fff !important; font-size:1.8rem; margin:0; }
  .header-bar p { color:rgba(255,255,255,.9) !important; margin:.3rem 0 0; font-size:1rem; }
  .q-card { background:#f9fafb; border:1px solid #e5e7eb; border-left:4px solid #059669; padding:1.2rem 1.5rem; border-radius:0 10px 10px 0; margin:1rem 0; }
  .q-label { font-size:.78rem; font-weight:700; color:#059669 !important; text-transform:uppercase; letter-spacing:.04em; }
  .q-tag { display:inline-block; background:#d1fae5; color:#064e3b !important; font-size:.72rem; font-weight:600; padding:2px 10px; border-radius:12px; margin-left:8px; }
  .q-followup { display:inline-block; background:#dbeafe; color:#1e40af !important; font-size:.72rem; font-weight:600; padding:2px 10px; border-radius:12px; margin-left:8px; }
  .q-text { font-size:1.05rem; color:#111827 !important; line-height:1.6; margin-top:.5rem; }
  .q-eval { font-size:.8rem; color:#6b7280 !important; margin-top:.4rem; }
  .step { background:#f9fafb; border:1px solid #e5e7eb; border-radius:10px; padding:1.2rem; text-align:center; }
  .step .num { display:inline-flex; align-items:center; justify-content:center; width:32px; height:32px; border-radius:50%; background:#059669; color:#fff !important; font-weight:700; font-size:.9rem; margin-bottom:.6rem; }
  .step h4 { color:#111827 !important; font-size:.95rem; margin:.4rem 0; }
  .step p { color:#6b7280 !important; font-size:.85rem; line-height:1.5; }
  .cand-badge { background:#f9fafb; border:1px solid #e5e7eb; border-radius:8px; padding:.6rem 1rem; font-size:.9rem; color:#111827 !important; display:inline-block; }
  .rec-ok   { background:#d1fae5; border:1px solid #059669; border-radius:10px; padding:1rem 1.2rem; color:#064e3b !important; }
  .rec-warn { background:#fef3c7; border:1px solid #d97706; border-radius:10px; padding:1rem 1.2rem; color:#92400e !important; }
  .rec-fail { background:#fee2e2; border:1px solid #dc2626; border-radius:10px; padding:1rem 1.2rem; color:#991b1b !important; }
  .factor-bar { height:8px; border-radius:4px; background:#e5e7eb; margin-top:4px; }
  .factor-fill { height:8px; border-radius:4px; background:#059669; }
  .rank-gold   { color:#d97706 !important; font-weight:700; }
  .rank-silver { color:#6b7280 !important; font-weight:700; }
  .rank-bronze { color:#b45309 !important; font-weight:700; }
  .stTextArea textarea { border:1px solid #d1d5db; border-radius:8px; color:#111827 !important; }
  .stTextArea textarea:focus { border-color:#059669; box-shadow:0 0 0 2px rgba(5,150,105,.12); }
</style>
""",
    unsafe_allow_html=True,
)


def init_session_state():
    defaults = {
        "page": "home",
        "selected_position_id": None,
        "current_interview_id": None,
        "questions": [],
        "answers": {},
        "current_question_idx": 0,
        "interview_complete": False,
        "nlp_analysis": None,
        "predictions": None,
        "candidate_info": {},
        "api_key_set": False,
        "followup_mode": False,
        "followup_question": None,
        "all_candidates": [],  # lista de candidatos finalizados para comparação
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render_sidebar():
    with st.sidebar:
        st.markdown("## 🧠 TechNova HR")
        st.caption("Recrutamento com IA & ML")
        st.divider()

        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            value=os.environ.get("ANTHROPIC_API_KEY", ""),
        )
        if api_key:
            st.session_state["api_key"] = api_key
            st.session_state["api_key_set"] = True
            st.success("✅ API Key configurada")
        else:
            st.warning("⚠️ Insira sua Anthropic API Key")

        st.divider()
        pages = {
            "home": "🏠 Início",
            "settings": "⚙️ Minha Empresa",
            "positions": "📋 Vagas",
            "interview": "🎙️ Nova Entrevista",
            "candidates": "👥 Candidatos",
            "compare": "📊 Comparar Candidatos",
            "dashboard": "📈 Dashboard Analytics",
            "ml_training": "🤖 Modelo ML",
        }
        for key, label in pages.items():
            if st.button(label, use_container_width=True, key=f"nav_{key}"):
                st.session_state["page"] = key
                st.session_state.pop("selected_candidate_interview_id", None)
                st.rerun()

        st.divider()
        from src.auth.session_state import get_current_user, logout as do_logout
        user = get_current_user()
        if user:
            st.caption(f"👤 {user.full_name or user.email}")
            st.caption(f"🏢 Logado")
        if st.button("🚪 Sair", use_container_width=True, key="nav_logout"):
            do_logout()
            st.rerun()

        if st.session_state["all_candidates"]:
            st.divider()
            st.caption(
                f"👥 {len(st.session_state['all_candidates'])} candidato(s) avaliado(s)"
            )


def render_home():
    from src.database.session import SessionLocal
    from src.database.crud import get_positions_by_company, count_completed_interviews
    from src.auth.session_state import get_company_id

    st.markdown(
        '<div class="header-bar"><h1>🧠 TechNova HR — Sistema de Recrutamento com IA</h1>'
        "<p>Machine Learning + NLP para seleção mais inteligente e justa</p></div>",
        unsafe_allow_html=True,
    )

    company_id = get_company_id()
    db = SessionLocal()
    try:
        positions = get_positions_by_company(db, company_id)
        candidates_count = count_completed_interviews(db, company_id)
    finally:
        db.close()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Vagas Abertas", len(positions))
    c2.metric("Modelo Base", "Global + Empresa")
    c3.metric("NLP Engine", "Claude API")
    c4.metric("Clusters", "K dinâmico")
    c5.metric("Candidatos", candidates_count)

    st.divider()
    st.markdown("### Como funciona")
    cols = st.columns(4)
    steps = [
        ("1", "Cadastre a Vaga", "Defina pesos de avaliação por cargo."),
        ("2", "Entreviste", "IA gera perguntas + follow-ups dinâmicos."),
        ("3", "Analise os Resultados", "ML prevê compatibilidade, fit cultural e potencial."),
        ("4", "Compare Candidatos", "Ranking automático entre todos os entrevistados."),
    ]
    for col, (num, title, desc) in zip(cols, steps):
        col.markdown(
            f'<div class="step"><div class="num">{num}</div><h4>{title}</h4><p>{desc}</p></div>',
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("### Vagas Disponíveis")

    if not positions:
        st.info("Nenhuma vaga cadastrada. Vá em **📋 Vagas** para criar as primeiras.")
        return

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
            if st.button("🎙️ Iniciar Entrevista", key=f"start_{pos.id}"):
                st.session_state.update(
                    selected_position_id=str(pos.id),
                    page="interview",
                    questions=[], answers={}, current_question_idx=0,
                    interview_complete=False, nlp_analysis=None,
                    predictions=None, candidate_info={},
                    followup_mode=False, followup_question=None,
                    current_interview_id=None,
                )
                st.rerun()


def render_results(pos, pos_key):
    nlp = st.session_state["nlp_analysis"]
    pred = st.session_state["predictions"]
    cand = st.session_state["candidate_info"]

    st.markdown(f"## ✅ Resultado: {cand['nome']}")
    st.markdown(f"**{pos['titulo']}** | {pos['departamento']}")
    st.divider()

    # Recomendação
    rec = nlp.get("recomendacao", "N/A")
    css = {
        "APROVADO": "rec-ok",
        "APROVADO_COM_RESSALVAS": "rec-warn",
        "REPROVADO": "rec-fail",
    }.get(rec, "rec-warn")
    icons = {"APROVADO": "✅", "APROVADO_COM_RESSALVAS": "⚠️", "REPROVADO": "❌"}
    st.markdown(
        f'<div class="{css}"><b>{icons.get(rec,"")} Recomendação: {rec.replace("_"," ")}</b>'
        f'<br>{nlp.get("justificativa_recomendacao","")}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("")

    # Métricas
    compat = pred["compatibility"]
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Compat. Vaga",
        f"{compat['compatibilidade_vaga']:.0f}%",
        delta="Aprovado" if compat["compatibilidade_vaga"] >= 70 else "Abaixo da meta",
    )
    c2.metric(
        "Fit Cultural",
        f"{compat['compatibilidade_cultura']:.0f}%",
        delta="Aprovado" if compat["compatibilidade_cultura"] >= 65 else "Atenção",
    )
    c3.metric(
        "Potencial",
        f"{compat['potencial_crescimento']:.0f}%",
        delta="Alto" if compat["potencial_crescimento"] >= 75 else "Regular",
    )

    st.divider()
    c1, c2 = st.columns(2)

    with c1:
        sc = nlp["scores"]
        cats = [
            "Soft Skills",
            "Técnico",
            "Liderança",
            "Comunicação",
            "Adaptabilidade",
            "Inovação",
            "Equipe",
            "Fit Cultural",
        ]
        vals = [
            sc.get(k, 5)
            for k in [
                "soft_skills",
                "technical_skills",
                "leadership",
                "communication",
                "adaptability",
                "innovation",
                "teamwork",
                "culture_fit",
            ]
        ]
        fig = go.Figure()
        fig.add_trace(
            go.Scatterpolar(
                r=vals + [vals[0]],
                theta=cats + [cats[0]],
                fill="toself",
                fillcolor="rgba(5,150,105,.12)",
                line=dict(color=GREEN, width=2),
                name="Candidato",
            )
        )
        fig.add_trace(
            go.Scatterpolar(
                r=[7] * 9,
                theta=cats + [cats[0]],
                line=dict(color="#d1d5db", width=1, dash="dash"),
                name="Meta 7.0",
            )
        )
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 10]), bgcolor="white"),
            height=400,
            paper_bgcolor="white",
            font=dict(color=DARK),
            legend=dict(font=dict(size=11)),
            title="Radar de Competências",
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig = make_subplots(rows=1, cols=3, specs=[[{"type": "indicator"}] * 3])
        for row, col, val, title, bar_color in [
            (1, 1, compat["compatibilidade_vaga"], "Compat. Vaga", GREEN),
            (1, 2, compat["compatibilidade_cultura"], "Fit Cultural", "#10b981"),
            (1, 3, compat["potencial_crescimento"], "Potencial", GREEN_DARK),
        ]:
            steps = [
                {"range": [0, 50], "color": "#fecaca"},
                {"range": [50, 70], "color": "#fef9c3"},
                {"range": [70, 100], "color": "#d1fae5"},
            ]
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=val,
                    title={"text": title, "font": {"size": 13, "color": DARK}},
                    number={"font": {"color": GREEN_DARK}},
                    gauge={
                        "axis": {"range": [0, 100]},
                        "bar": {"color": bar_color},
                        "bgcolor": "white",
                        "steps": steps,
                    },
                ),
                row=row,
                col=col,
            )
        fig.update_layout(
            height=400,
            paper_bgcolor="white",
            font=dict(color=DARK),
            title="Gauges de Desempenho",
        )
        st.plotly_chart(fig, use_container_width=True)

    # ——— Seção nova: Explicação dos Fatores ———
    st.divider()
    st.markdown("### 🔍 Fatores que Mais Influenciaram a Compatibilidade com a Vaga")
    explanation = pred.get("explanation", {})
    contributions = explanation.get("contributions", [])
    if contributions:
        cols = st.columns(len(contributions))
        for col, factor in zip(cols, contributions):
            score = factor["score"]
            color = GREEN if score >= 7 else ("#f59e0b" if score >= 5 else RED)
            pct = int(score * 10)
            col.markdown(
                f"<div style='text-align:center'>"
                f"<div style='font-size:.75rem;color:#6b7280;font-weight:600'>{factor['fator']}</div>"
                f"<div style='font-size:1.3rem;font-weight:700;color:{color}'>{score}</div>"
                f"<div style='font-size:.7rem;color:#9ca3af'>peso {factor['peso']:.0%}</div>"
                f"<div class='factor-bar'><div class='factor-fill' style='width:{pct}%;background:{color}'></div></div>"
                f"</div>",
                unsafe_allow_html=True,
            )
        st.caption(
            f"💪 Maior força: **{explanation.get('top_strength','N/A')}** | "
            f"⚠️ Ponto crítico: **{explanation.get('top_weakness','N/A')}**"
        )

    st.divider()
    c1, c2 = st.columns(2)
    cluster = pred["cluster"]
    with c1:
        st.markdown("### 🎯 Perfil (Clustering K-Means)")
        st.markdown(f"**Cluster:** {cluster['perfil']} (#{cluster['cluster']})")
        st.markdown(f"**Fit Score:** {cluster['fit_score']:.2f}")
        for perfil, dist in cluster["distancias"].items():
            st.progress(max(0.0, min(1.0, 1 - dist / 10)), text=f"{perfil}: {dist:.2f}")

    with c2:
        st.markdown("### 📝 Avaliação NLP")
        st.markdown(nlp.get("resumo_avaliacao", ""))
        st.markdown("**Pontos Fortes:**")
        for p in nlp.get("pontos_fortes", []):
            st.markdown(f"✅ {p}")
        st.markdown("**Pontos de Atenção:**")
        for p in nlp.get("pontos_atencao", []):
            st.markdown(f"⚠️ {p}")

    # ——— Exportar relatório ———
    st.divider()
    st.markdown("### 📄 Exportar Relatório")
    report_text = generate_text_report(cand, pos, nlp, pred)
    st.download_button(
        label="⬇️ Baixar Relatório (.txt)",
        data=report_text,
        file_name=f"relatorio_{cand['nome'].replace(' ','_')}_{pos_key}.txt",
        mime="text/plain",
    )

    st.divider()
    c1, c2, c3 = st.columns(3)
    if c1.button("🎙️ Nova Entrevista", use_container_width=True):
        st.session_state.update(
            selected_position_id=None,
            questions=[],
            answers={},
            current_question_idx=0,
            interview_complete=False,
            nlp_analysis=None,
            predictions=None,
            candidate_info={},
            page="home",
            followup_mode=False,
            followup_question=None,
            current_interview_id=None,
        )
        st.rerun()
    if c2.button("📊 Comparar Candidatos", use_container_width=True):
        st.session_state["page"] = "compare"
        st.rerun()
    if c3.button("📈 Dashboard", use_container_width=True):
        st.session_state["page"] = "dashboard"
        st.rerun()


def generate_text_report(cand, pos, nlp, pred) -> str:
    """Gera um relatório textual estruturado do candidato."""
    compat = pred["compatibility"]
    cluster = pred["cluster"]
    exp = pred.get("explanation", {})
    lines = [
        "=" * 60,
        "RELATÓRIO DE ENTREVISTA — TECHNOVA HR",
        "=" * 60,
        f"Data:       {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Candidato:  {cand['nome']}",
        f"Idade:      {cand['idade']} anos",
        f"Experiência: {cand['experiencia']} anos ({cand['empresas']} empresa(s))",
        f"Escolaridade: {cand.get('escolaridade_str','')}",
        "",
        f"Vaga:       {pos['titulo']}",
        f"Departamento: {pos['departamento']} | Nível: {pos['nivel']}",
        f"Faixa Sal:  {pos['faixa_salarial']}",
        "",
        "─" * 60,
        "RECOMENDAÇÃO",
        "─" * 60,
        f"Resultado: {nlp.get('recomendacao','N/A')}",
        f"Justificativa: {nlp.get('justificativa_recomendacao','')}",
        "",
        "─" * 60,
        "SCORES DE COMPATIBILIDADE",
        "─" * 60,
        f"Compatibilidade com a Vaga: {compat['compatibilidade_vaga']:.1f}%",
        f"Fit Cultural:               {compat['compatibilidade_cultura']:.1f}%",
        f"Potencial de Crescimento:   {compat['potencial_crescimento']:.1f}%",
        f"Perfil Cluster:             {cluster['perfil']}",
        "",
        "─" * 60,
        "COMPETÊNCIAS AVALIADAS (NLP)",
        "─" * 60,
    ]
    sc = nlp.get("scores", {})
    label_map = {
        "soft_skills": "Soft Skills",
        "technical_skills": "Técnico",
        "leadership": "Liderança",
        "communication": "Comunicação",
        "adaptability": "Adaptabilidade",
        "innovation": "Inovação",
        "teamwork": "Trabalho em Equipe",
        "culture_fit": "Fit Cultural",
        "engagement_potential": "Engajamento",
        "growth_potential": "Potencial de Crescimento",
    }
    for k, label in label_map.items():
        if k in sc:
            lines.append(f"  {label:30s}: {sc[k]:.1f}/10")

    lines += [
        "",
        "─" * 60,
        "PONTOS FORTES",
        "─" * 60,
    ]
    for p in nlp.get("pontos_fortes", []):
        lines.append(f"  + {p}")

    lines += [
        "",
        "─" * 60,
        "PONTOS DE ATENÇÃO",
        "─" * 60,
    ]
    for p in nlp.get("pontos_atencao", []):
        lines.append(f"  ! {p}")

    lines += [
        "",
        "─" * 60,
        "RESUMO DA AVALIAÇÃO",
        "─" * 60,
        nlp.get("resumo_avaliacao", ""),
        "",
        "─" * 60,
        "FATOR DE MAIOR IMPACTO NA COMPATIBILIDADE",
        "─" * 60,
        f"  Força principal: {exp.get('top_strength','N/A')}",
        f"  Ponto crítico:   {exp.get('top_weakness','N/A')}",
        "",
        "=" * 60,
        "Relatório gerado automaticamente pelo TechNova HR System",
        "=" * 60,
    ]
    return "\n".join(lines)


def render_compare():
    from src.database.session import SessionLocal
    from src.database.crud import get_interviews_by_company
    from src.auth.session_state import get_company_id
    from src.pages.candidates_page import predictions_from_interview

    st.markdown("## 📊 Comparação de Candidatos")
    st.divider()

    db = SessionLocal()
    try:
        rows = [
            r for r in get_interviews_by_company(db, get_company_id())
            if r["status"] == "concluida" and r.get("nlp_analysis")
        ]
    finally:
        db.close()

    all_cands = [
        {
            "nome": r["candidate_name"],
            "vaga": r["position_title"],
            "pos_key": r["interview_id"],
            "nlp_analysis": r["nlp_analysis"],
            "predictions": predictions_from_interview(r),
            "data": r["date"],
        }
        for r in rows
    ]
    if not all_cands:
        st.info(
            "Nenhum candidato entrevistado ainda. Realize entrevistas para ver o ranking aqui."
        )
        if st.button("🎙️ Iniciar Entrevista"):
            st.session_state["page"] = "home"
            st.rerun()
        return

    # Filtro por vaga
    vagas_avaliadas = list({c["vaga"] for c in all_cands})
    vaga_sel = st.selectbox("Filtrar por vaga:", ["Todas"] + vagas_avaliadas)

    filtrados = (
        all_cands
        if vaga_sel == "Todas"
        else [c for c in all_cands if c["vaga"] == vaga_sel]
    )

    if len(filtrados) < 1:
        st.warning("Nenhum candidato para essa vaga.")
        return

    st.markdown(f"### 🏆 Ranking — {len(filtrados)} candidato(s)")
    df = compare_candidates(filtrados)

    # Exibir tabela com medalhas
    rank_icons = {1: "🥇", 2: "🥈", 3: "🥉"}
    rec_colors = {"APROVADO": "🟢", "APROVADO_COM_RESSALVAS": "🟡", "REPROVADO": "🔴"}

    for i, row in df.iterrows():
        icon = rank_icons.get(i, f"#{i}")
        rec = row.get("Recomendacao", row.get("Recomendação", "N/A"))
        col1, col2, col3, col4, col5, col6 = st.columns([1, 3, 2, 2, 2, 2])
        col1.markdown(f"### {icon}")
        col2.markdown(f"**{row['Nome']}**  \n{row.get('Perfil Cluster','')}")
        col3.metric("Score Composto", f"{row['Score Composto']:.1f}%")
        col4.metric("Compat. Vaga", f"{row['Compat. Vaga (%)']:.1f}%")
        col5.metric("Fit Cultural", f"{row['Fit Cultural (%)']:.1f}%")
        col6.markdown(f"{rec_colors.get(rec,'⚪')} **{rec.replace('_',' ')}**")
        st.divider()

    # Gráfico de barras comparativo
    st.markdown("### 📊 Visualização Comparativa")
    names = df["Nome"].tolist()
    fig = go.Figure()
    for metric, color in [
        ("Compat. Vaga (%)", GREEN),
        ("Fit Cultural (%)", "#10b981"),
        ("Potencial (%)", "#6ee7b7"),
    ]:
        fig.add_trace(
            go.Bar(
                name=metric,
                x=names,
                y=df[metric].tolist(),
                marker_color=color,
                text=df[metric].apply(lambda v: f"{v:.0f}%"),
                textposition="outside",
            )
        )
    fig.update_layout(
        barmode="group",
        height=400,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=DARK),
        yaxis=dict(range=[0, 110]),
        title="Comparativo de Scores por Candidato",
    )
    st.plotly_chart(fig, use_container_width=True)

   
    df_export = df.copy()
    df_export = df_export.sort_values(by="Score Composto", ascending=False)
    df_export.insert(0, "Posicao", range(1, len(df_export) + 1))

# Converter para formato correto de porcentagem (0.10 = 10%)
    for col in [
        "Score Composto",
        "Compat. Vaga (%)",
        "Fit Cultural (%)",
        "Potencial (%)",
    ]:
        if col in df_export.columns:
         df_export[col] = df_export[col] / 100

# =========================
# GERAR EXCEL EM MEMÓRIA
# =========================
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_export.to_excel(writer, index=False, sheet_name="Ranking")

        ws = writer.sheets["Ranking"]

    # Formatar colunas como %
        for col_idx, col_name in enumerate(df_export.columns, 1):
            if col_name in [
                "Score Composto",
                "Compat. Vaga (%)",
                "Fit Cultural (%)",
                "Potencial (%)",
            ]:
                for row in range(2, len(df_export) + 2):
                    ws.cell(row=row, column=col_idx).number_format = "0.0%"

# =========================
# DOWNLOAD
# =========================
    st.download_button(
        "⬇️ Exportar Ranking (.xlsx)",
        data=output.getvalue(),
        file_name="ranking_candidatos.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def render_dashboard():
    st.markdown("## 📈 Dashboard Analytics")
    st.divider()

    from src.database.session import SessionLocal
    from src.auth.session_state import get_company_id
    from src.ml.selector import ModelSelector
    from src.ml.retention import score_active_employees

    db = SessionLocal()
    try:
        company_id = get_company_id()
        has_model = ModelSelector(db, company_id).has_company_model()
        result = score_active_employees(db, company_id) if has_model else None
    finally:
        db.close()

    if result is not None:
        _render_retention_dashboard(company_id, result)
    else:
        st.info(
            "📌 Exibindo **dados de exemplo** (base global) para ilustrar como a "
            "análise do seu time aparecerá. Treine seu modelo em **🤖 Modelo de "
            "Retenção da Empresa** para ver a retenção real dos seus funcionários."
        )
        _render_global_example()


def _render_retention_dashboard(company_id: str, result: dict) -> None:
    from src.ml.selector import ModelSelector
    from src.ml.trainer import normalize_columns

    summary = result["summary"]
    employees = result["employees"]

    out = ModelSelector.company_models_dir(company_id)
    df = normalize_columns(pd.read_csv(out / "dataset.csv"))
    desligados = int((df["Saiu"] == 1).sum()) if "Saiu" in df.columns else 0

    st.markdown("### 👥 Retenção do Time")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Funcionários ativos", summary["total_ativos"])
    c2.metric("Em risco alto", summary["por_faixa"]["alto"])
    c3.metric("Risco médio do time", f"{summary['risco_medio']:.0%}")
    c4.metric("Desligados (histórico)", desligados)

    st.caption(
        "⚠️ Estimativa estatística de apoio à decisão, não determinística. Use como "
        "sinal para conversas de desenvolvimento e retenção, não como julgamento."
    )

    st.divider()
    st.markdown("### 🚨 Funcionários em Risco")
    faixa_icon = {"alto": "🔴", "medio": "🟡", "baixo": "🟢"}
    if employees:
        display_rows = []
        for e in employees:
            row = {"Funcionário": e["nome"],
                   "Risco": f"{e['risco']:.0%}",
                   "Faixa": f"{faixa_icon.get(e['faixa'],'')} {e['faixa'].capitalize()}"}
            for extra in ("Salario", "TempoEmpresaAnos", "Idade", "Faltas12m"):
                if extra in e:
                    row[extra] = e[extra]
            display_rows.append(row)
        st.dataframe(pd.DataFrame(display_rows), use_container_width=True, height=380)
    else:
        st.info("Nenhum funcionário ativo encontrado na planilha.")

    tpl = dict(paper_bgcolor="white", plot_bgcolor="white", font=dict(color=DARK))

    st.divider()
    c1, c2 = st.columns(2)

    # Distribuição por faixa de risco
    faixa_df = pd.DataFrame(
        {"Faixa": ["Alto", "Médio", "Baixo"],
         "Funcionários": [summary["por_faixa"]["alto"],
                          summary["por_faixa"]["medio"],
                          summary["por_faixa"]["baixo"]]}
    )
    fig = px.bar(faixa_df, x="Faixa", y="Funcionários",
                 title="Funcionários ativos por faixa de risco",
                 color="Faixa",
                 color_discrete_map={"Alto": RED, "Médio": "#f59e0b", "Baixo": GREEN})
    fig.update_layout(showlegend=False, **tpl)
    c1.plotly_chart(fig, use_container_width=True)

    # Attrition histórico por departamento (se a coluna existir)
    if "Departamento" in df.columns and "Saiu" in df.columns:
        abd = df.groupby("Departamento")["Saiu"].mean().reset_index()
        fig = px.bar(abd, x="Departamento", y="Saiu",
                     title="Taxa de saída (histórico) por departamento",
                     color="Saiu", color_continuous_scale=["#d1fae5", "#dc2626"])
        fig.update_layout(yaxis_tickformat=".0%", **tpl)
        c2.plotly_chart(fig, use_container_width=True)
    elif "Salario" in df.columns:
        fig = px.box(df, x="Saiu", y="Salario",
                     title="Salário: quem ficou (0) vs quem saiu (1)",
                     color="Saiu", color_discrete_map={0: GREEN, 1: RED})
        fig.update_layout(**tpl)
        c2.plotly_chart(fig, use_container_width=True)

    with st.expander("📋 Histórico enviado (dados brutos)"):
        st.dataframe(df, use_container_width=True, height=400)


def _render_global_example():
    try:
        df = pd.read_csv("data/hr_dataset.csv")
    except FileNotFoundError:
        st.error(
            "Dataset não encontrado. Execute `python src/generate_dataset.py` primeiro."
        )
        return

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Funcionários", f"{len(df):,}")
    c2.metric("Attrition", f"{df['Attrition'].mean():.1%}")
    c3.metric("Salário Médio", f"R$ {df['MonthlyIncome'].mean():,.0f}")
    c4.metric("Satisfação", f"{df['JobSatisfaction'].mean():.1f}/4")
    c5.metric("Culture Fit", f"{df['CultureFitScore'].mean():.1f}/10")

    st.divider()
    c1, c2 = st.columns(2)
    dept_filter = c1.multiselect(
        "Departamento",
        df["Department"].unique(),
        default=list(df["Department"].unique()),
    )
    att_filter = c2.selectbox("Attrition", ["Todos", "Ficaram", "Sairam"])

    dff = df[df["Department"].isin(dept_filter)]
    if att_filter == "Ficaram":
        dff = dff[dff["Attrition"] == 0]
    elif att_filter == "Sairam":
        dff = dff[dff["Attrition"] == 1]

    tpl = dict(paper_bgcolor="white", plot_bgcolor="white", font=dict(color=DARK))
    gp = ["#059669", "#10b981", "#6ee7b7", "#047857"]

    c1, c2 = st.columns(2)
    fig = px.histogram(
        dff,
        x="Age",
        color="Department",
        barmode="overlay",
        opacity=0.7,
        title="Distribuição de Idade por Departamento",
        color_discrete_sequence=gp,
    )
    fig.update_layout(**tpl)
    c1.plotly_chart(fig, use_container_width=True)

    fig = px.box(
        dff,
        x="Department",
        y="MonthlyIncome",
        color="Department",
        title="Salário por Departamento",
        color_discrete_sequence=gp,
    )
    fig.update_layout(**tpl)
    c2.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    abd = dff.groupby("Department")["Attrition"].mean().reset_index()
    fig = px.bar(
        abd,
        x="Department",
        y="Attrition",
        title="Taxa de Attrition por Departamento",
        color="Attrition",
        color_continuous_scale=["#d1fae5", "#059669"],
    )
    fig.update_layout(yaxis_tickformat=".0%", **tpl)
    c1.plotly_chart(fig, use_container_width=True)

    fig = px.scatter(
        dff,
        x="CultureFitScore",
        y="EngagementScore",
        color="Attrition",
        size="MonthlyIncome",
        title="Culture Fit vs Engajamento",
        opacity=0.6,
        color_discrete_map={0: GREEN, 1: RED},
    )
    fig.update_layout(**tpl)
    c2.plotly_chart(fig, use_container_width=True)

    # Novo gráfico: distribuição de scores customizados
    st.divider()
    st.markdown("### Distribuição de Scores de Competências")
    score_cols = [
        "SoftSkillsScore",
        "TechnicalSkillsScore",
        "LeadershipScore",
        "CommunicationScore",
        "AdaptabilityScore",
        "CultureFitScore",
    ]
    score_labels = [
        "Soft Skills",
        "Técnico",
        "Liderança",
        "Comunicação",
        "Adaptabilidade",
        "Fit Cultural",
    ]
    fig = go.Figure()
    for col, label in zip(score_cols, score_labels):
        if col in dff.columns:
            fig.add_trace(
                go.Box(y=dff[col], name=label, marker_color=GREEN, boxmean=True)
            )
    fig.update_layout(
        height=400,
        showlegend=False,
        title="Distribuição dos Scores da Base de RH",
        **tpl,
    )
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("📋 Dados Brutos"):
        st.dataframe(dff, use_container_width=True, height=400)


def main():
    from src.database.init_db import init_database
    from src.auth.session_state import is_logged_in, get_current_user
    from src.pages.auth_page import render_auth_page

    init_database()
    init_session_state()

    if not is_logged_in():
        render_auth_page()
        return

    render_sidebar()
    from src.pages.company_settings_page import render_company_settings
    from src.pages.positions_page import render_positions_page
    from src.pages.interview_page import render_interview_page
    from src.pages.candidates_page import render_candidates_page
    from src.pages.ml_training_page import render_ml_training_page
    page_fn = {
        "home": render_home,
        "settings": render_company_settings,
        "positions": render_positions_page,
        "interview": render_interview_page,
        "candidates": render_candidates_page,
        "compare": render_compare,
        "dashboard": render_dashboard,
        "ml_training": render_ml_training_page,
    }
    page_fn.get(st.session_state["page"], render_home)()


if __name__ == "__main__":
    main()
