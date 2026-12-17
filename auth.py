"""Вход по паролю из st.secrets; вызывается в Home.py до запуска любой страницы."""
import hmac
import time

import streamlit as st


def _secret_password() -> str:
    try:
        return str(st.secrets.get("APP_PASSWORD", ""))
    except FileNotFoundError:  # secrets.toml отсутствует
        return ""


def require_login() -> None:
    """Показывает форму входа и останавливает страницу, пока пароль не введён.

    Вызывается в Home.py до pg.run(): при st.navigation любая страница (в том числе
    открытая прямой ссылкой /notes) исполняется только через Home.py, поэтому обойти
    проверку нельзя. Если пароль в секретах не задан, защита отключена.
    """
    expected = _secret_password()
    if not expected or st.session_state.get("authenticated"):
        return

    st.caption("Персональный дашборд")
    st.title("Вход")
    with st.form("login"):
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Войти")
    if submitted:
        if hmac.compare_digest(password.encode(), expected.encode()):
            st.session_state.authenticated = True
            st.rerun()
        time.sleep(1)  # пауза после ошибки замедляет перебор паролей
        st.error("Неверный пароль")
    st.stop()
