"""Tela de login e cadastro de nova empresa."""

import streamlit as st
from src.database.session import SessionLocal
from src.auth.service import register_company_and_admin, login
from src.auth.session_state import set_logged_in


def render_auth_page() -> None:
    st.markdown(
        '<div style="background:#059669;padding:2rem;border-radius:12px;margin-bottom:1.5rem">'
        '<h1 style="color:#fff;margin:0">🧠 TechNova HR</h1>'
        '<p style="color:rgba(255,255,255,.9);margin:.3rem 0 0">Recrutamento com IA & ML</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    tab_login, tab_register = st.tabs(["Entrar", "Cadastrar Empresa"])
    with tab_login:
        _render_login()
    with tab_register:
        _render_register()


def _render_login() -> None:
    st.markdown("### Acessar plataforma")
    with st.form("login_form"):
        email = st.text_input("E-mail")
        password = st.text_input("Senha", type="password")
        submitted = st.form_submit_button("Entrar", use_container_width=True)

    if submitted:
        if not email or not password:
            st.error("Preencha e-mail e senha.")
            return
        db = SessionLocal()
        try:
            user = login(db, email.strip().lower(), password)
            if user:
                set_logged_in(user)
                st.rerun()
            else:
                st.error("E-mail ou senha incorretos.")
        finally:
            db.close()


def _render_register() -> None:
    st.markdown("### Cadastrar nova empresa")
    with st.form("register_form"):
        company_name = st.text_input("Nome da empresa *")
        industry = st.text_input("Setor (ex: Tecnologia, Saúde)")
        st.divider()
        full_name = st.text_input("Seu nome completo *")
        email = st.text_input("E-mail do administrador *")
        password = st.text_input("Senha (mín. 8 caracteres) *", type="password")
        password2 = st.text_input("Confirmar senha *", type="password")
        submitted = st.form_submit_button("Criar conta", use_container_width=True)

    if submitted:
        errors = []
        if not company_name.strip():
            errors.append("Nome da empresa obrigatório.")
        if not full_name.strip():
            errors.append("Nome do administrador obrigatório.")
        if not email.strip():
            errors.append("E-mail obrigatório.")
        if len(password) < 8:
            errors.append("Senha deve ter pelo menos 8 caracteres.")
        if password != password2:
            errors.append("As senhas não coincidem.")
        if errors:
            for e in errors:
                st.error(e)
            return

        db = SessionLocal()
        try:
            company, user = register_company_and_admin(
                db,
                company_name=company_name.strip(),
                industry=industry.strip() or None,
                email=email.strip().lower(),
                password=password,
                full_name=full_name.strip(),
            )
            set_logged_in(user)
            st.success(f"Empresa **{company.name}** criada! Redirecionando...")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        finally:
            db.close()
