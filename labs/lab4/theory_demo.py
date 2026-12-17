"""Шаг 1: три способа построения графиков — встроенные, Plotly, Altair."""
import altair as alt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Три способа графиков", layout="wide")

df = px.data.gapminder()
d2007 = df[df["year"] == 2007]

st.header("1. Встроенные графики Streamlit")
demo = pd.DataFrame(np.random.default_rng(42).standard_normal((50, 3)), columns=["A", "B", "C"])
st.line_chart(demo)
top = d2007.nlargest(10, "pop").set_index("country")["pop"]
st.bar_chart(top)
st.scatter_chart(d2007, x="gdpPercap", y="lifeExp", size="pop", color="continent")

st.header("2. Plotly Express")
fig = px.scatter(
    d2007, x="gdpPercap", y="lifeExp", size="pop", color="continent",
    hover_name="country", log_x=True, size_max=50,
    labels={"gdpPercap": "ВВП на душу населения, $", "lifeExp": "Продолжительность жизни, лет"},
    title="ВВП и продолжительность жизни (2007)",
)
st.plotly_chart(fig)

st.header("3. Altair")
chart = (
    alt.Chart(d2007)
    .mark_circle()
    .encode(
        x=alt.X("gdpPercap", scale=alt.Scale(type="log"), title="ВВП на душу"),
        y=alt.Y("lifeExp", scale=alt.Scale(zero=False), title="Прод. жизни"),
        size="pop",
        color="continent",
        tooltip=["country", "gdpPercap", "lifeExp", "pop"],
    )
    .interactive()
)
st.altair_chart(chart)
