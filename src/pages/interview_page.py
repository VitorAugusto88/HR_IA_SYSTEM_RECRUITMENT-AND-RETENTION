"""Fluxo de entrevista com persistência em banco SQLite."""

import streamlit as st
from datetime import datetime
from src.database.session import SessionLocal
from src.database import crud
from src.auth.session_state import get_company_id
from src.config import COMPANY_CULTURE  # fallback se empresa não configurou cultura

GREEN = "#059669"
DARK = "#111827"


def _get_culture(db, company_id: str) -> dict:
    company = crud.get_company_by_id(db, company_id)
    if company and company.culture_json and company.culture_json.get("missao"):
        return {
            "nome": company.name,
            "missao": company.culture_json.get("missao", ""),
            "valores": company.valores_json or [],
            "ambiente": company.culture_json.get("ambiente", ""),
            "estilo_lideranca": company.culture_json.get("estilo_lideranca", ""),
            "tom_comunicacao": company.culture_json.get("tom_comunicacao", ""),
            "perfil_ideal": company.culture_json.get("perfil_ideal", {}),
            "beneficios": company.culture_json.get("beneficios", []),
        }
    return COMPANY_CULTURE


def _pos_to_dict(pos) -> dict:
    return {
        "titulo": pos.title,
        "departamento": pos.department or "Technology",
        "nivel": pos.nivel or "Pleno",
        "habilidades_tecnicas": pos.skills_required_json or [],
        "habilidades_comportamentais": pos.habilidades_comportamentais_json or [],
        "experiencia_minima_anos": pos.experiencia_minima or 2,
        "faixa_salarial": pos.faixa_salarial or "A definir",
        "descricao": pos.descricao or "",
    }


def render_interview_page() -> None:
    company_id = get_company_id()
    db = SessionLocal()
    try:
        _interview(db, company_id)
    finally:
        db.close()


def _interview(db, company_id: str) -> None:
    if not st.session_state.get("api_key_set"):
        st.error("⚠️ Configure sua Anthropic API Key na sidebar.")
        return

    pos_id = st.session_state.get("selected_position_id")
    if not pos_id:
        st.warning("Selecione uma vaga na página inicial.")
        if st.button("Ir para Início"):
            st.session_state["page"] = "home"
            st.rerun()
        return

    pos_orm = crud.get_position_by_id(db, pos_id, company_id)
    if not pos_orm:
        st.error("Vaga não encontrada.")
        return

    pos = _pos_to_dict(pos_orm)
    culture = _get_culture(db, company_id)

    st.markdown(f"## 🎙️ Entrevista: {pos['titulo']}")
    st.markdown(f"**{pos['departamento']}** | **{pos['nivel']}** | {pos['faixa_salarial']}")
    st.divider()

    # ── Dados do candidato ─────────────────────────────────────────────────
    if not st.session_state.get("candidate_info", {}).get("nome"):
        st.markdown("### 👤 Dados do Candidato")
        with st.form("cand_form"):
            c1, c2 = st.columns(2)
            nome = c1.text_input("Nome completo")
            idade = c1.number_input("Idade", 18, 65, 30)
            exp = c2.number_input("Anos de Experiência", 0, 40, 3)
            emp = c2.number_input("Empresas Anteriores", 0, 15, 2)
            escol_opt = ["Ensino Médio", "Graduação", "Pós-Graduação", "Mestrado", "Doutorado"]
            escol = c1.selectbox("Escolaridade", escol_opt, index=1)
            escol_map = {e: i + 1 for i, e in enumerate(escol_opt)}
            if st.form_submit_button("✅ Continuar"):
                if not nome.strip():
                    st.error("Informe o nome.")
                    return
                candidate_orm = crud.create_candidate(
                    db, company_id, nome.strip(),
                    age=int(idade), experience_years=int(exp),
                    education=escol, previous_companies=int(emp),
                )
                interview_orm = crud.create_interview(db, candidate_orm.id, pos_id)
                st.session_state["candidate_info"] = {
                    "nome": nome.strip(), "idade": idade, "experiencia": exp,
                    "empresas": emp, "escolaridade": escol_map[escol],
                    "escolaridade_str": escol,
                }
                st.session_state["current_interview_id"] = interview_orm.id
                st.rerun()
        return

    cand = st.session_state["candidate_info"]
    st.markdown(
        f'<div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;'
        f'padding:.6rem 1rem;display:inline-block">'
        f'👤 <b>{cand["nome"]}</b> — {cand["idade"]} anos | '
        f'{cand["experiencia"]} anos exp.</div>',
        unsafe_allow_html=True,
    )
    st.markdown("")

    # ── Gerar perguntas ────────────────────────────────────────────────────
    if not st.session_state["questions"]:
        with st.spinner("🤖 Gerando perguntas com IA..."):
            from src.nlp_engine import get_client, generate_interview_questions
            client = get_client(st.session_state["api_key"])
            questions = generate_interview_questions(client, pos, culture, num_questions=8)
            st.session_state["questions"] = questions
            iv_id = st.session_state.get("current_interview_id")
            if iv_id:
                crud.save_interview_questions(db, iv_id, questions)
        st.rerun()

    questions = st.session_state["questions"]
    total = len(questions)
    answered = len(st.session_state["answers"])
    st.progress(answered / total, text=f"{answered}/{total} perguntas respondidas")

    if not st.session_state["interview_complete"]:
        _question_flow(db, questions, total)
    else:
        if st.session_state["nlp_analysis"] is None:
            _run_analysis(db, company_id, pos, pos_orm, cand, culture, questions)
        _render_results(pos, pos_orm)


def _question_flow(db, questions: list, total: int) -> None:
    if st.session_state.get("followup_mode") and st.session_state.get("followup_question"):
        fq = st.session_state["followup_question"]
        st.markdown(
            f'<div style="background:#f9fafb;border:1px solid #e5e7eb;border-left:4px solid '
            f'#2563eb;padding:1.2rem 1.5rem;border-radius:0 10px 10px 0;margin:1rem 0">'
            f'<span style="font-size:.78rem;font-weight:700;color:#2563eb">FOLLOW-UP</span>'
            f'<div style="font-size:1.05rem;margin-top:.5rem">{fq}</div></div>',
            unsafe_allow_html=True,
        )
        with st.form("followup_ans"):
            resp = st.text_area("Resposta:", height=120)
            c1, c2 = st.columns(2)
            ok   = c1.form_submit_button("➡️ Continuar", use_container_width=True)
            skip = c2.form_submit_button("⏭️ Pular",     use_container_width=True)
            if ok and resp.strip():
                idx = st.session_state["current_question_idx"] - 1
                prev = st.session_state["answers"].get(idx, "")
                st.session_state["answers"][idx] = prev + f"\n[Follow-up]: {resp.strip()}"
                st.session_state["followup_mode"] = False
                st.session_state["followup_question"] = None
                st.rerun()
            elif skip:
                st.session_state["followup_mode"] = False
                st.session_state["followup_question"] = None
                st.rerun()
    else:
        idx = st.session_state["current_question_idx"]
        if idx < total:
            q = questions[idx]
            st.markdown(
                f'<div style="background:#f9fafb;border:1px solid #e5e7eb;border-left:4px solid '
                f'#059669;padding:1.2rem 1.5rem;border-radius:0 10px 10px 0;margin:1rem 0">'
                f'<span style="font-size:.78rem;font-weight:700;color:#059669">'
                f'PERGUNTA {idx+1} DE {total}</span>'
                f'<span style="background:#d1fae5;color:#064e3b;font-size:.72rem;'
                f'font-weight:600;padding:2px 10px;border-radius:12px;margin-left:8px">'
                f'{q["categoria"]}</span>'
                f'<div style="font-size:1.05rem;margin-top:.5rem">{q["pergunta"]}</div></div>',
                unsafe_allow_html=True,
            )
            with st.form(f"ans_{idx}"):
                resp = st.text_area("Resposta:", height=150)
                c1, c2, c3 = st.columns(3)
                ok     = c1.form_submit_button("➡️ Próxima",  use_container_width=True)
                do_fup = c2.form_submit_button("🔍 Follow-up", use_container_width=True)
                skip   = c3.form_submit_button("⏭️ Pular",    use_container_width=True)

                if (ok or do_fup) and resp.strip():
                    st.session_state["answers"][idx] = resp.strip()
                    st.session_state["current_question_idx"] = idx + 1
                    if idx + 1 >= total:
                        st.session_state["interview_complete"] = True
                    elif do_fup:
                        st.session_state["followup_mode"] = True
                        st.session_state["followup_pending"] = {
                            "area": q["categoria"],
                            "last_qa": {"pergunta": q["pergunta"], "resposta": resp.strip()},
                        }
                    st.rerun()
                elif skip:
                    st.session_state["answers"][idx] = "(Pulada)"
                    st.session_state["current_question_idx"] = idx + 1
                    if idx + 1 >= total:
                        st.session_state["interview_complete"] = True
                    st.rerun()

    if st.session_state.get("followup_pending"):
        pending = st.session_state.pop("followup_pending")
        with st.spinner("🤖 Gerando follow-up..."):
            from src.nlp_engine import get_client, generate_followup_question
            client = get_client(st.session_state["api_key"])
            fq = generate_followup_question(
                client,
                area_to_explore=pending["area"],
                previous_qa=[pending["last_qa"]],
            )
            st.session_state["followup_question"] = fq
        st.rerun()

    answered = len(st.session_state["answers"])
    if answered > 0:
        with st.expander(f"📋 Respostas anteriores ({answered})"):
            for i in range(answered):
                st.markdown(f"**P{i+1}:** {st.session_state['questions'][i]['pergunta']}")
                st.markdown(f"↳ {st.session_state['answers'].get(i, '')}")
                st.divider()

    if answered >= 4 and not st.session_state["interview_complete"]:
        if st.button("⏹️ Finalizar Antecipadamente"):
            st.session_state["interview_complete"] = True
            st.rerun()


def _run_analysis(db, company_id: str, pos: dict, pos_orm,
                  cand: dict, culture: dict, questions: list) -> None:
    with st.spinner("🧠 Analisando respostas com IA..."):
        from src.nlp_engine import get_client, analyze_candidate_responses
        from src.ml_predictor import HRPredictor

        client = get_client(st.session_state["api_key"])
        qa = [
            {"pergunta": q["pergunta"], "categoria": q["categoria"],
             "resposta": st.session_state["answers"][i]}
            for i, q in enumerate(questions)
            if i in st.session_state["answers"]
        ]
        nlp_result = analyze_candidate_responses(client, pos, culture, qa)
        st.session_state["nlp_analysis"] = nlp_result

        # O modelo da empresa é de RETENÇÃO (features de funcionário, não de
        # candidato). A avaliação do candidato usa sempre o modelo global.
        predictor = HRPredictor()
        weights = pos_orm.position_weights_json or None
        predictions = predictor.full_prediction(nlp_result, pos, cand,
                                                 position_weights=weights)
        st.session_state["predictions"] = predictions

        iv_id = st.session_state.get("current_interview_id")
        if iv_id:
            crud.save_interview_results(
                db, iv_id,
                nlp=nlp_result,
                compat=predictions["compatibility"],
                cluster=predictions["cluster"],
                report={"recommendation": nlp_result.get("recomendacao", ""),
                        "justification": nlp_result.get("justificativa_recomendacao", ""),
                        "predictions": predictions},
            )

        entry = {
            "nome": cand["nome"], "vaga": pos["titulo"],
            "pos_key": str(pos_orm.id),
            "nlp_analysis": nlp_result, "predictions": predictions,
            "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
        }
        existing = [c for c in st.session_state["all_candidates"]
                    if c["nome"] == cand["nome"] and c["pos_key"] == str(pos_orm.id)]
        if existing:
            st.session_state["all_candidates"][
                st.session_state["all_candidates"].index(existing[0])
            ] = entry
        else:
            st.session_state["all_candidates"].append(entry)
    st.rerun()


def _render_results(pos: dict, pos_orm) -> None:
    from app import render_results
    render_results(pos, str(pos_orm.id))
