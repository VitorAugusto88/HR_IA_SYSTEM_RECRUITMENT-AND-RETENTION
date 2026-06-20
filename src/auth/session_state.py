"""Leitura e escrita da sessão do Streamlit. Sem lógica de banco."""

import streamlit as st
from src.database.models import User


def set_logged_in(user: User) -> None:
    st.session_state["auth_user"] = user
    st.session_state["auth_company_id"] = user.company_id


def get_current_user() -> User | None:
    return st.session_state.get("auth_user")


def get_company_id() -> str | None:
    return st.session_state.get("auth_company_id")


def is_logged_in() -> bool:
    return get_current_user() is not None


def logout() -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]
