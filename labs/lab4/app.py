"""Практическая работа № 4. Дашборд Gapminder (базовый + повышенный уровень)."""
import csv
import io

import altair as alt
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Дашборд Gapminder", page_icon=":material/public:", layout="wide")

TEMPLATE = None  # оформление графиков берётся из темы Streamlit (.streamlit/config.toml)
LABELS = {
    "gdpPercap": "ВВП на душу населения, $",
    "lifeExp": "Продолжительность жизни, лет",
    "pop": "Население, чел.",
    "continent": "Континент",
    "country": "Страна",
    "year": "Год",
}
METRIC_NAMES = {"pop": "Население", "gdpPercap": "ВВП на душу", "lifeExp": "Продолжительность жизни"}


@st.cache_data
def read_csv_bytes(raw: bytes) -> pd.DataFrame:
    """CSV в UTF-8 или Windows-1251, с разделителем «,», «;» или табуляцией.

    Русскоязычный Excel сохраняет CSV через «;» и в cp1251: без определения разделителя
    такой файл молча читается как один столбец.
    """
    for encoding in ("utf-8-sig", "cp1251"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("неизвестная кодировка (ожидается UTF-8 или Windows-1251)")
    sample = text[:20_000]
    if any(ch in sample for ch in "\x00\x01\x02\x03\x04\x05\x06\x07\x08"):
        raise ValueError("файл двоичный, а не текстовый CSV")
    try:
        sep = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
    except csv.Error:
        sep = ","
    return pd.read_csv(io.StringIO(text), sep=sep)


@st.cache_data
def load_data() -> pd.DataFrame:
    return px.data.gapminder()


df = load_data()
all_continents = sorted(df["continent"].unique())
gdp_min, gdp_max = float(df["gdpPercap"].min()), float(df["gdpPercap"].max())

with st.sidebar:
    st.header("Фильтры")
    year = st.select_slider("Год", options=sorted(df["year"].unique()), value=2007)
    continents = st.multiselect("Континенты", all_continents, default=all_continents)
    gdp_range = st.slider(
        "ВВП на душу населения, $", gdp_min, gdp_max, (gdp_min, gdp_max), step=100.0, format="%.0f"
    )

st.caption("Практическая работа 4 · Визуализация данных")
st.title("Развитие стран мира, 1952–2007")


def apply_filters(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[frame["continent"].isin(continents) & frame["gdpPercap"].between(*gdp_range)]


data = apply_filters(df[df["year"] == year])
prev = apply_filters(df[df["year"] == year - 5])

if data.empty:
    st.warning("По выбранным фильтрам нет стран: выберите хотя бы один континент или расширьте диапазон ВВП.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Стран", data["country"].nunique())
life = data["lifeExp"].mean()
delta = None if prev.empty else round(life - prev["lifeExp"].mean(), 1)
c2.metric("Средняя продолжительность жизни", f"{life:.1f} лет", delta=delta)
c3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")
c4.metric("Медианный ВВП на душу, $", f"{data['gdpPercap'].median():,.0f}".replace(",", " "))

tabs = st.tabs(
    ["ВВП и жизнь", "Топ-10", "Динамика", "Распределение", "Континенты", "Карта",
     "Plotly vs Altair", "Анимация", "Связанные графики", "Свой CSV"]
)

# 1. Диаграмма рассеяния
with tabs[0]:
    fig = px.scatter(
        data, x="gdpPercap", y="lifeExp", size="pop", color="continent",
        hover_name="country", log_x=True, size_max=55, labels=LABELS, template=TEMPLATE,
        title=f"ВВП на душу населения и продолжительность жизни, {year}",
    )
    st.plotly_chart(fig)
    richest = data.loc[data["gdpPercap"].idxmax()]
    if len(data) >= 3:  # корреляция по одной-двум странам бессмысленна (NaN или ±1)
        corr = data[["gdpPercap", "lifeExp"]].corr().iloc[0, 1]
        trend = "положительная" if corr > 0 else "отрицательная"
        link = f"Связь {trend}: коэффициент корреляции ВВП и продолжительности жизни = {corr:.2f}. "
    else:
        link = "Для оценки связи выберите больше стран. "
    st.caption(
        link + f"Самый высокий ВВП на душу — {richest['country']} ({richest['gdpPercap']:,.0f} $), "
        f"продолжительность жизни там {richest['lifeExp']:.1f} лет."
    )

# 2. Топ-10
with tabs[1]:
    metric = st.selectbox("Показатель", list(METRIC_NAMES), format_func=METRIC_NAMES.get)
    top = data.nlargest(10, metric).sort_values(metric)
    fig = px.bar(
        top, x=metric, y="country", color="continent", orientation="h", labels=LABELS,
        template=TEMPLATE, title=f"Топ-10 стран: {METRIC_NAMES[metric].lower()}, {year}",
    )
    st.plotly_chart(fig)
    leader = top.iloc[-1]
    share = top[metric].sum() / data[metric].sum() * 100 if metric == "pop" else None
    text = f"Лидер — {leader['country']} ({leader[metric]:,.1f})."
    if share is not None:
        text += f" В топ-10 живёт {share:.0f} % населения выбранных стран."
    st.caption(text)

# 3. Динамика
with tabs[2]:
    countries = st.multiselect(
        "Страны", sorted(df["country"].unique()), default=["China", "India", "Brazil", "Kenya"]
    )
    if countries:
        hist = df[df["country"].isin(countries)]
        fig = px.line(
            hist, x="year", y="lifeExp", color="country", markers=True, labels=LABELS,
            template=TEMPLATE, title="Продолжительность жизни, 1952–2007",
        )
        st.plotly_chart(fig)
        growth = (
            hist.sort_values("year").groupby("country")["lifeExp"].agg(lambda s: s.iloc[-1] - s.iloc[0])
        )
        best = growth.idxmax()
        st.caption(
            f"За 1952–2007 годы наибольший прирост среди выбранных стран у {best}: "
            f"+{growth.max():.1f} лет; наименьший — у {growth.idxmin()} (+{growth.min():.1f})."
        )
    else:
        st.info("Выберите хотя бы одну страну.")

# 4. Гистограмма
with tabs[3]:
    fig = px.histogram(
        data, x="lifeExp", color="continent", nbins=20, labels=LABELS, template=TEMPLATE,
        title=f"Распределение продолжительности жизни, {year}",
    )
    fig.update_layout(yaxis_title="Число стран")
    st.plotly_chart(fig)
    st.caption(
        f"Медиана — {data['lifeExp'].median():.1f} лет, разброс от {data['lifeExp'].min():.1f} "
        f"до {data['lifeExp'].max():.1f} лет; стран с продолжительностью жизни ниже 50 лет: "
        f"{int((data['lifeExp'] < 50).sum())}."
    )

# 5. Box plot
with tabs[4]:
    fig = px.box(
        data, x="continent", y="lifeExp", color="continent", points="all", hover_name="country",
        labels=LABELS, template=TEMPLATE, title=f"Продолжительность жизни по континентам, {year}",
    )
    st.plotly_chart(fig)
    med = data.groupby("continent")["lifeExp"].median().sort_values()
    st.caption(
        f"Наименьшая медиана — {med.index[0]} ({med.iloc[0]:.1f} лет), наибольшая — "
        f"{med.index[-1]} ({med.iloc[-1]:.1f} лет): разрыв {med.iloc[-1] - med.iloc[0]:.1f} лет."
    )

# 6. Картограмма
with tabs[5]:
    fig = px.choropleth(
        data, locations="iso_alpha", color="lifeExp", hover_name="country",
        color_continuous_scale="Blues", labels=LABELS, template=TEMPLATE,
        title=f"Продолжительность жизни по странам, {year}",
    )
    st.plotly_chart(fig)
    worst = data.nsmallest(3, "lifeExp")
    best = data.nlargest(3, "lifeExp")
    st.caption(
        "Самая низкая продолжительность жизни: "
        + ", ".join(f"{r.country} ({r.lifeExp:.1f}, {r.continent})" for r in worst.itertuples())
        + "; самая высокая: "
        + ", ".join(f"{r.country} ({r.lifeExp:.1f})" for r in best.itertuples())
        + "."
    )

# 7. Сравнение инструментов
with tabs[6]:
    left, right = st.columns(2)
    with left:
        st.subheader("Plotly")
        fig = px.bar(
            data.groupby("continent", as_index=False)["lifeExp"].mean(),
            x="continent", y="lifeExp", color="continent", labels=LABELS, template=TEMPLATE,
            title="Средняя продолжительность жизни",
        )
        st.plotly_chart(fig)
    with right:
        st.subheader("Altair")
        chart = (
            alt.Chart(data)
            .mark_bar()
            .encode(
                x=alt.X("continent:N", title="Континент"),
                y=alt.Y("mean(lifeExp):Q", title="Продолжительность жизни, лет"),
                color=alt.Color("continent:N", legend=None),
                tooltip=[alt.Tooltip("continent:N", title="Континент"),
                         alt.Tooltip("mean(lifeExp):Q", title="Среднее", format=".1f")],
            )
            .properties(title="Средняя продолжительность жизни", height=400)
        )
        st.altair_chart(chart)
    st.caption(
        "Plotly агрегацию делает pandas заранее, Altair — сам внутри кодировки (mean(lifeExp)). "
        "У Plotly из коробки зум, панорамирование и выгрузка PNG; Altair лаконичнее для связанных графиков."
    )

# 8. Анимация (повышенный уровень)
with tabs[7]:
    anim = df[df["continent"].isin(continents)]
    fig = px.scatter(
        anim, x="gdpPercap", y="lifeExp", size="pop", color="continent", hover_name="country",
        animation_frame="year", animation_group="country", log_x=True, size_max=55,
        range_x=[100, 100_000], range_y=[20, 90], labels=LABELS, template=TEMPLATE,
        title="Развитие стран, 1952–2007 (нажмите ▶)",
    )
    st.plotly_chart(fig)
    st.caption("Диапазоны осей зафиксированы (range_x, range_y), поэтому оси не «прыгают» между кадрами.")

# 9. Связанные графики Altair (повышенный уровень)
with tabs[8]:
    brush = alt.selection_interval(encodings=["x", "y"])
    scatter = (
        alt.Chart(data)
        .mark_circle(size=80)
        .encode(
            x=alt.X("gdpPercap:Q", scale=alt.Scale(type="log"), title="ВВП на душу, $"),
            y=alt.Y("lifeExp:Q", scale=alt.Scale(zero=False), title="Продолжительность жизни, лет"),
            color=alt.condition(brush, "continent:N", alt.value("lightgray")),
            tooltip=["country", "gdpPercap", "lifeExp"],
        )
        .add_params(brush)
        .properties(height=350, title="Выделите область мышью")
    )
    bars = (
        alt.Chart(data)
        .mark_bar()
        .encode(
            x=alt.X("count():Q", title="Число стран"),
            y=alt.Y("continent:N", title="Континент"),
            color="continent:N",
        )
        .transform_filter(brush)
        .properties(height=200, title="Страны в выделенной области")
    )
    st.altair_chart(alt.vconcat(scatter, bars))
    st.caption(
        "Выделите область мышью на верхнем графике: нижний покажет, с каких континентов страны в "
        "выделении. Например, в 2007 году из 19 стран с продолжительностью жизни ниже 50 лет "
        "18 — африканские, одна (Афганистан) — азиатская."
    )

# 10. Собственный CSV (повышенный уровень)
with tabs[9]:
    uploaded = st.file_uploader("Загрузите CSV-файл", type=["csv"])
    if uploaded is None:
        st.info("Загрузите CSV, например tips.csv из лабораторной работы № 3.")
    else:
        try:
            own = read_csv_bytes(uploaded.getvalue())
        except ValueError as exc:  # ошибки разбора и кодировки — подклассы ValueError
            st.error(f"Не удалось прочитать файл: {exc}")
            own = None
        if own is not None:
            numeric = own.select_dtypes("number").columns.tolist()
            if len(numeric) < 1:
                st.warning("В файле нет числовых столбцов для построения графика.")
            else:
                k1, k2, k3, k4 = st.columns(4)
                kind = k1.selectbox("Тип графика", ["Рассеяние", "Столбцы", "Гистограмма", "Ящик"])
                x = k2.selectbox("Ось X", own.columns)
                y = k3.selectbox("Ось Y", numeric)
                color = k4.selectbox("Цвет", [None, *own.columns])
                builders = {
                    "Рассеяние": lambda: px.scatter(own, x=x, y=y, color=color, template=TEMPLATE),
                    "Столбцы": lambda: px.bar(own, x=x, y=y, color=color, template=TEMPLATE),
                    "Гистограмма": lambda: px.histogram(own, x=x, color=color, template=TEMPLATE),
                    "Ящик": lambda: px.box(own, x=x, y=y, color=color, template=TEMPLATE),
                }
                fig = builders[kind]()
                fig.update_layout(title=f"{kind}: {y} от {x}")
                st.plotly_chart(fig)
