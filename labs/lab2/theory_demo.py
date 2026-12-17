"""Шаг 1: примеры из теории — макет и счётчик в session_state."""
import streamlit as st

st.set_page_config(page_title="Лаба 2", page_icon=":material/dashboard:", layout="wide")

with st.sidebar:
    st.header("Настройки")
    mode = st.radio("Режим", ["Простой", "Расширенный"])

col1, col2, col3 = st.columns([2, 1, 1])
col1.subheader("Основная колонка")
col2.metric("Задач", 5, delta=2)
with col3:
    st.write("Третья колонка, режим:", mode)

tab1, tab2 = st.tabs(["Список", "Счётчик"])
with tab1:
    st.write("Содержимое первой вкладки")
    with st.expander("Подробнее"):
        st.write("Скрытый по умолчанию текст")

if "count" not in st.session_state:
    st.session_state.count = 0


def increment():
    st.session_state.count += 1


with tab2:
    st.button("Увеличить", on_click=increment)
    st.write("Значение:", st.session_state.count)
