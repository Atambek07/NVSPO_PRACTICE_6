"""Аналитика стран мира — результат практических работ № 3–4 на данных Всемирного банка, 1990–2024."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# копия файла из ПР 4 (там же скрипт загрузки make_data.py)
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "world_bank.csv"
LABELS = {"gdpPercap": "ВВП на душу по ППС, $", "lifeExp": "Продолжительность жизни, лет",
          "region": "Регион", "year": "Год", "pop": "Население"}


@st.cache_data
def load_data():
    return pd.read_csv(DATA_FILE)


st.caption("Практическая работа 6 · Аналитика из ПР 3–4")
st.title("Страны мира")
if not DATA_FILE.exists():
    st.error("Нет файла data/world_bank.csv: скопируйте его из ПР 4 (python make_data.py).")
    st.stop()

df = load_data()
regions_all = sorted(df["region"].unique())
c1, c2 = st.columns([1, 2])
year = c1.select_slider("Год", options=sorted(df["year"].unique()), value=int(df["year"].max()))
regions = c2.multiselect("Регионы", regions_all, default=regions_all)
data = df[(df["year"] == year) & df["region"].isin(regions)]
if data.empty:
    st.warning("Выберите хотя бы один регион.")
    st.stop()

m1, m2, m3 = st.columns(3)
m1.metric("Стран", data["country"].nunique())
m2.metric("Средняя продолжительность жизни", f"{data['lifeExp'].mean():.1f} лет")
m3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")

left, right = st.columns(2)
left.plotly_chart(px.scatter(
    data, x="gdpPercap", y="lifeExp", size="pop", color="region", hover_name="country",
    log_x=True, size_max=45, labels=LABELS,
    title=f"ВВП и продолжительность жизни, {year}",
))
box = px.box(data, x="region", y="lifeExp", color="region", labels=LABELS,
             title="Распределение по регионам")
box.update_layout(showlegend=False)
right.plotly_chart(box)
st.download_button("Скачать выборку (CSV)", icon=":material/download:", data=data.to_csv(index=False).encode("utf-8"),
                   file_name=f"countries_{year}.csv", mime="text/csv")
st.caption("Источник: Всемирный банк, World Development Indicators (CC BY 4.0)")
