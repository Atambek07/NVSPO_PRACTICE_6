"""Аналитика Gapminder — результат лабораторных работ № 3–4."""
import plotly.express as px
import streamlit as st

LABELS = {"gdpPercap": "ВВП на душу, $", "lifeExp": "Продолжительность жизни, лет",
          "continent": "Континент", "year": "Год", "pop": "Население"}


@st.cache_data
def load_data():
    return px.data.gapminder()


df = load_data()
st.caption("Практическая работа 6 · Аналитика из ПР 3–4")
st.title("Страны мира")

c1, c2 = st.columns([1, 2])
year = c1.select_slider("Год", options=sorted(df["year"].unique()), value=2007)
continents = c2.multiselect("Континенты", sorted(df["continent"].unique()),
                            default=sorted(df["continent"].unique()))
data = df[(df["year"] == year) & df["continent"].isin(continents)]
if data.empty:
    st.warning("Выберите хотя бы один континент.")
    st.stop()

m1, m2, m3 = st.columns(3)
m1.metric("Стран", data["country"].nunique())
m2.metric("Средняя продолжительность жизни", f"{data['lifeExp'].mean():.1f} лет")
m3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")

left, right = st.columns(2)
left.plotly_chart(px.scatter(
    data, x="gdpPercap", y="lifeExp", size="pop", color="continent", hover_name="country",
    log_x=True, size_max=45, labels=LABELS,
    title=f"ВВП и продолжительность жизни, {year}",
))
right.plotly_chart(px.box(
    data, x="continent", y="lifeExp", color="continent", labels=LABELS,
    title="Распределение по континентам",
))
st.download_button("Скачать выборку (CSV)", icon=":material/download:", data=data.to_csv(index=False).encode("utf-8"),
                   file_name=f"gapminder_{year}.csv", mime="text/csv")
