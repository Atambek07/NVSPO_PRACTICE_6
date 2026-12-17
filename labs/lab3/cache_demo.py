"""Шаг 7: эксперимент с кешем st.cache_data."""
import time

import plotly.express as px
import streamlit as st


@st.cache_data(ttl=600)  # результат хранится не более 10 минут
def slow_load():
    time.sleep(3)  # имитация долгой загрузки
    return px.data.gapminder()


start = time.perf_counter()
with st.spinner("Загрузка данных..."):
    data = slow_load()
st.caption(f"Данные получены за {time.perf_counter() - start:.2f} с")
st.dataframe(data.head(), hide_index=True)
if st.button("Очистить кеш"):
    st.cache_data.clear()
    st.rerun()
