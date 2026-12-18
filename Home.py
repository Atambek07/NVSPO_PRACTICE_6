"""Мини-проект «Персональный дашборд». Точка входа: streamlit run Home.py"""
import streamlit as st

from auth import require_login

st.set_page_config(page_title="Персональный дашборд", page_icon=":material/space_dashboard:", layout="wide")


def home() -> None:
    st.caption("Практическая работа 6 · Мини-проект")
    st.title("Персональный дашборд студента")
    st.write(
        "Мини-проект по практической работе № 6: многостраничное приложение, "
        "открытый API, база данных SQLite и модель машинного обучения."
    )
    st.markdown(
        """
| Страница | Что делает | Технологии |
|---|---|---|
| **Погода** | прогноз по городам Кыргызстана | Open-Meteo API, `requests`, `st.cache_data(ttl)` |
| **Заметки** | добавление, просмотр, удаление заметок | SQLite, параметризованные запросы |
| **Аналитика** | страны мира 1990–2024, данные Всемирного банка | Plotly, фильтры (ЛР № 3–4) |
| **Модель** | классификация ирисов | scikit-learn, `st.cache_resource` (ЛР № 5) |
"""
    )
    st.info("Навигация — в боковой панели слева. Страницы сгруппированы по разделам.")


pg = st.navigation(
    {
        "Главная": [st.Page(home, title="О проекте", icon=":material/info:", default=True)],
        "Данные": [
            st.Page("pages/1_Weather.py", title="Погода", icon=":material/partly_cloudy_day:"),
            st.Page("pages/2_Notes.py", title="Заметки", icon=":material/edit_note:"),
        ],
        "Анализ": [
            st.Page("pages/3_Analytics.py", title="Аналитика", icon=":material/insights:"),
            st.Page("pages/4_Model.py", title="Модель", icon=":material/local_florist:"),
        ],
    }
)
require_login()  # одна проверка перед запуском любой страницы
pg.run()
