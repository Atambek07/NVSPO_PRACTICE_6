"""Задание 1. Визитка."""
import streamlit as st

st.set_page_config(page_title="Визитка — Абдисаламов Атамбек", page_icon=":material/badge:")

st.caption("Практическая работа 1 · Визитка")
st.title("Абдисаламов Атамбек")
st.header("Обо мне")
st.markdown(
    """
Студент IT-направления, дисциплина **НВСиПО**.

- Изучаю *анализ данных* на Python: pandas, scikit-learn, Streamlit;
- работал с Orange Data Mining и Jupyter;
- люблю автоматизировать рутину.

Документация, по которой учусь: [docs.streamlit.io](https://docs.streamlit.io)
"""
)

st.subheader("Любимый фрагмент кода")
st.code(
    """squares = {n: n ** 2 for n in range(1, 6)}
print(squares)  # {1: 1, 2: 4, 3: 9, 4: 16, 5: 25}""",
    language="python",
)

st.subheader("Интересы")
INTERESTS = {
    "Анализ данных": "Строю дашборды и ищу закономерности в данных.",
    "Машинное обучение": "Классификация, регрессия, кластеризация.",
    "Веб-разработка": "Делаю интерфейсы на Streamlit без HTML и CSS.",
    "Спорт": "Поддерживаю форму, чтобы код писался бодрее.",
}
interest = st.selectbox("Выберите интерес", list(INTERESTS))
st.info(f"**{interest}.** {INTERESTS[interest]}")

if st.checkbox("Связаться со мной"):
    st.success("Пишите в Telegram или на почту университета.")
