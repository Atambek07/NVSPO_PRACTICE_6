"""Все шесть практических работ в одном окне.

Запуск из папки проекта: streamlit run all_labs.py
Каждая работа по-прежнему запускается и отдельно (ПР 6 — streamlit run Home.py).
"""
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent

st.set_page_config(page_title="Практикум Streamlit", page_icon=":material/menu_book:", layout="wide")

LABS = [
    ("1", "Знакомство со Streamlit", "Визитка, калькулятор ИМТ, конвертер величин"),
    ("2", "Виджеты, макет и состояние", "Менеджер задач: session_state, форма, хранение в JSON"),
    ("3", "Работа с данными", "Загрузка CSV, фильтры по типам столбцов, агрегация, кеш"),
    ("4", "Визуализация и дашборды", "Страны мира 1990–2024: Plotly, Altair, анимация, связанные графики"),
    ("5", "Машинное обучение", "Три классификатора, метрики, кросс-валидация, предсказание"),
    ("6", "Мини-проект", "Open-Meteo API, заметки в SQLite, вход по паролю"),
]


def lab_file(rel: str) -> Path:
    """Сначала соседняя папка labN (локальная разработка), иначе копия в labs/ (клон репозитория)."""
    sibling = HERE.parent / rel
    return sibling if sibling.exists() else HERE / "labs" / rel


def overview() -> None:
    st.caption("Практикум НВСиПО · Абдисаламов Атамбек")
    st.title("Веб-приложения на Python со Streamlit")
    st.write("Шесть практических работ в одном окне. Выберите работу в меню слева.")
    for row in (LABS[:3], LABS[3:]):
        cols = st.columns(3)
        for col, (num, title, desc) in zip(cols, row):
            with col.container(border=True, height=150):
                st.caption(f"Практическая работа {num}")
                st.markdown(f"**{title}**")
                st.write(desc)


def page(path: Path, title: str, icon: str, slug: str) -> st.Page:
    # url_path задаётся явно: у нескольких работ файл называется app.py
    return st.Page(path, title=title, icon=f":material/{icon}:", url_path=slug)


pg = st.navigation(
    {
        "Обзор": [st.Page(overview, title="Все работы", icon=":material/menu_book:", default=True)],
        "ПР 1. Знакомство": [
            page(lab_file("lab1/app.py"), "Первое приложение", "text_fields", "lab1-app"),
            page(lab_file("lab1/card.py"), "Визитка", "badge", "lab1-card"),
            page(lab_file("lab1/bmi.py"), "Калькулятор ИМТ", "monitor_weight", "lab1-bmi"),
            page(lab_file("lab1/converter.py"), "Конвертер величин", "swap_horiz", "lab1-converter"),
        ],
        "ПР 2. Состояние": [page(lab_file("lab2/app.py"), "Менеджер задач", "checklist", "lab2-tasks")],
        "ПР 3. Данные": [page(lab_file("lab3/app.py"), "Анализ CSV", "table_chart", "lab3-data")],
        "ПР 4. Визуализация": [page(lab_file("lab4/app.py"), "Дашборд: страны мира", "public", "lab4-dashboard")],
        "ПР 5. ML": [page(lab_file("lab5/app.py"), "Классификация", "model_training", "lab5-ml")],
        "ПР 6. Мини-проект": [
            page(HERE / "pages/1_Weather.py", "Погода (API)", "partly_cloudy_day", "lab6-weather"),
            page(HERE / "pages/2_Notes.py", "Заметки (SQLite)", "edit_note", "lab6-notes"),
            page(HERE / "pages/3_Analytics.py", "Аналитика", "insights", "lab6-analytics"),
            page(HERE / "pages/4_Model.py", "Модель", "local_florist", "lab6-model"),
        ],
    },
    expanded=True,  # показывать все пункты меню, без «View more»
)
pg.run()
