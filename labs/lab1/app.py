"""Ход работы, шаги 3–5: текстовые элементы и виджеты ввода (примеры 1 и 2)."""
import streamlit as st

st.caption("Практическая работа 1 · Знакомство со Streamlit")
st.title("Моё первое приложение")
st.header("Заголовок второго уровня")
st.write("Команда st.write выводит текст, числа, списки и таблицы.")
st.markdown("**Жирный**, *курсив*, `код` и [ссылка](https://streamlit.io)")
st.code("print('Hello, Streamlit!')", language="python")

st.divider()

name = st.text_input("Ваше имя")
age = st.number_input("Возраст", min_value=10, max_value=100, value=20, step=1)
level = st.slider("Уровень знания Python", 0, 10, 5)
lang = st.selectbox("Любимый язык", ["Python", "Java", "C++", "JavaScript"])
likes = st.checkbox("Мне нравится Streamlit")

if st.button("Показать"):
    st.success(f"Привет, {name}. Возраст: {age}, уровень Python: {level}, язык: {lang}")
    if likes:
        st.balloons()
