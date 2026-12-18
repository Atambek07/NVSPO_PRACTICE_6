"""Практическая работа № 4. Дашборд по данным Всемирного банка, 1990–2024 (базовый + повышенный уровень).

Методичка строит дашборд на px.data.gapminder() (1952–2007). Здесь те же показатели, но свежие:
продолжительность жизни, ВВП на душу по ППС и население из World Development Indicators.
Данные загружает make_data.py в data/world_bank.csv.
"""
import csv
import io
from pathlib import Path

import altair as alt
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Развитие стран мира", page_icon=":material/public:", layout="wide")

DATA_FILE = Path(__file__).with_name("data") / "world_bank.csv"
SOURCE = "Источник: Всемирный банк, World Development Indicators (CC BY 4.0)"
TEMPLATE = None  # оформление графиков берётся из темы Streamlit (.streamlit/config.toml)
LABELS = {
    "gdpPercap": "ВВП на душу по ППС, межд. $ 2021",
    "lifeExp": "Продолжительность жизни, лет",
    "pop": "Население, чел.",
    "region": "Регион",
    "country": "Страна",
    "year": "Год",
}
METRIC_NAMES = {"pop": "Население", "gdpPercap": "ВВП на душу", "lifeExp": "Продолжительность жизни"}
LOW_LIFE = 60  # порог «низкой» продолжительности жизни для выводов (в 2024 году ниже 50 лет стран нет)
DEFAULT_COUNTRIES = ["Kyrgyz Republic", "Kazakhstan", "China", "India"]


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
    return pd.read_csv(DATA_FILE)


if not DATA_FILE.exists():
    st.error("Нет файла данных data/world_bank.csv. Загрузите его командой: python make_data.py")
    st.stop()

df = load_data()
YEAR_MIN, YEAR_MAX = int(df["year"].min()), int(df["year"].max())
all_regions = sorted(df["region"].unique())
gdp_min, gdp_max = float(df["gdpPercap"].min()), float(df["gdpPercap"].max())

with st.sidebar:
    st.header("Фильтры")
    year = st.select_slider("Год", options=sorted(df["year"].unique()), value=YEAR_MAX)
    regions = st.multiselect("Регионы", all_regions, default=all_regions)
    gdp_range = st.slider(
        "ВВП на душу по ППС, $", gdp_min, gdp_max, (gdp_min, gdp_max), step=100.0, format="%.0f"
    )
    st.caption(SOURCE)

st.caption("Практическая работа 4 · Визуализация данных")
st.title(f"Развитие стран мира, {YEAR_MIN}–{YEAR_MAX}")


def apply_filters(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[frame["region"].isin(regions) & frame["gdpPercap"].between(*gdp_range)]


data = apply_filters(df[df["year"] == year])
prev = apply_filters(df[df["year"] == year - 5])

if data.empty:
    st.warning("По выбранным фильтрам нет стран: выберите хотя бы один регион или расширьте диапазон ВВП.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Стран", data["country"].nunique())
life = data["lifeExp"].mean()
delta = None if prev.empty else round(life - prev["lifeExp"].mean(), 1)
c2.metric("Средняя продолжительность жизни", f"{life:.1f} лет", delta=delta,
          help="Изменение — по сравнению с теми же фильтрами пятью годами раньше")
c3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")
c4.metric("Медианный ВВП на душу, $", f"{data['gdpPercap'].median():,.0f}".replace(",", " "))

tabs = st.tabs(
    ["ВВП и жизнь", "Топ-10", "Динамика", "Распределение", "Регионы", "Карта",
     "Plotly vs Altair", "Анимация", "Связанные графики", "Свой CSV"]
)

# 1. Диаграмма рассеяния
with tabs[0]:
    fig = px.scatter(
        data, x="gdpPercap", y="lifeExp", size="pop", color="region",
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
    text = (link + f"Самый высокий ВВП на душу — {richest['country']} ({richest['gdpPercap']:,.0f} $), "
            f"продолжительность жизни там {richest['lifeExp']:.1f} лет.")
    kg = data[data["iso_alpha"] == "KGZ"]
    if not kg.empty:
        k = kg.iloc[0]
        rank = int((data["lifeExp"] > k["lifeExp"]).sum()) + 1
        text += (f" Кыргызстан: {k['gdpPercap']:,.0f} $ на душу, {k['lifeExp']:.1f} лет — "
                 f"{rank}-е место по продолжительности жизни из {len(data)}.")
    st.caption(text)

# 2. Топ-10
with tabs[1]:
    metric = st.selectbox("Показатель", list(METRIC_NAMES), format_func=METRIC_NAMES.get)
    top = data.nlargest(10, metric).sort_values(metric)
    fig = px.bar(
        top, x=metric, y="country", color="region", orientation="h", labels=LABELS,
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
    names = sorted(df["country"].unique())
    countries = st.multiselect(
        "Страны", names, default=[c for c in DEFAULT_COUNTRIES if c in names]
    )
    if countries:
        hist = df[df["country"].isin(countries)]
        fig = px.line(
            hist, x="year", y="lifeExp", color="country", markers=True, labels=LABELS,
            template=TEMPLATE, title=f"Продолжительность жизни, {YEAR_MIN}–{YEAR_MAX}",
        )
        st.plotly_chart(fig)
        growth = (
            hist.sort_values("year").groupby("country")["lifeExp"].agg(lambda s: s.iloc[-1] - s.iloc[0])
        )
        best = growth.idxmax()
        st.caption(
            f"За {YEAR_MIN}–{YEAR_MAX} годы наибольший прирост среди выбранных стран у {best}: "
            f"{growth.max():+.1f} лет; наименьший — у {growth.idxmin()} ({growth.min():+.1f})."
        )
    else:
        st.info("Выберите хотя бы одну страну.")

# 4. Гистограмма
with tabs[3]:
    fig = px.histogram(
        data, x="lifeExp", color="region", nbins=20, labels=LABELS, template=TEMPLATE,
        title=f"Распределение продолжительности жизни, {year}",
    )
    fig.update_layout(yaxis_title="Число стран")
    st.plotly_chart(fig)
    st.caption(
        f"Медиана — {data['lifeExp'].median():.1f} лет, разброс от {data['lifeExp'].min():.1f} "
        f"до {data['lifeExp'].max():.1f} лет; стран с продолжительностью жизни ниже {LOW_LIFE} лет: "
        f"{int((data['lifeExp'] < LOW_LIFE).sum())}."
    )

# 5. Box plot
with tabs[4]:
    fig = px.box(
        data, x="region", y="lifeExp", color="region", points="all", hover_name="country",
        labels=LABELS, template=TEMPLATE, title=f"Продолжительность жизни по регионам, {year}",
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig)
    med = data.groupby("region")["lifeExp"].median().sort_values()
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
        + ", ".join(f"{r.country} ({r.lifeExp:.1f}, {r.region})" for r in worst.itertuples())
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
            data.groupby("region", as_index=False)["lifeExp"].mean(),
            x="region", y="lifeExp", color="region", labels=LABELS, template=TEMPLATE,
            title="Средняя продолжительность жизни",
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig)
    with right:
        st.subheader("Altair")
        chart = (
            alt.Chart(data)
            .mark_bar()
            .encode(
                x=alt.X("region:N", title="Регион"),
                y=alt.Y("mean(lifeExp):Q", title="Продолжительность жизни, лет"),
                color=alt.Color("region:N", legend=None),
                tooltip=[alt.Tooltip("region:N", title="Регион"),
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
    # кадры Plotly идут в порядке появления года в данных: сортируем, иначе шкала 2000, 2003 … 1992
    anim = df[df["region"].isin(regions)].sort_values(["year", "country"])
    # оси фиксируются по всему периоду, иначе они «прыгают» между кадрами
    range_x = [anim["gdpPercap"].min() * 0.8, anim["gdpPercap"].max() * 1.2]
    range_y = [anim["lifeExp"].min() - 2, anim["lifeExp"].max() + 2]
    fig = px.scatter(
        anim, x="gdpPercap", y="lifeExp", size="pop", color="region", hover_name="country",
        animation_frame="year", animation_group="country", log_x=True, size_max=55,
        range_x=range_x, range_y=range_y, labels=LABELS, template=TEMPLATE,
        title=f"Развитие стран, {YEAR_MIN}–{YEAR_MAX} (нажмите ▶)",
    )
    st.plotly_chart(fig)
    st.caption("Диапазоны осей зафиксированы по всему периоду (range_x, range_y), поэтому оси не «прыгают» "
               "между кадрами. Провал продолжительности жизни в 2020–2021 годах — пандемия COVID-19.")

# 9. Связанные графики Altair (повышенный уровень)
with tabs[8]:
    brush = alt.selection_interval(encodings=["x", "y"])
    scatter = (
        alt.Chart(data)
        .mark_circle(size=80)
        .encode(
            x=alt.X("gdpPercap:Q", scale=alt.Scale(type="log"), title="ВВП на душу по ППС, $"),
            y=alt.Y("lifeExp:Q", scale=alt.Scale(zero=False), title="Продолжительность жизни, лет"),
            color=alt.condition(brush, alt.Color("region:N", title="Регион"), alt.value("lightgray")),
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
            y=alt.Y("region:N", title="Регион"),
            color=alt.Color("region:N", legend=None),
        )
        .transform_filter(brush)
        .properties(height=220, title="Страны в выделенной области")
    )
    st.altair_chart(alt.vconcat(scatter, bars))
    low = data[data["lifeExp"] < LOW_LIFE]
    hint = "Выделите область мышью на верхнем графике: нижний покажет, из каких регионов страны в выделении."
    if not low.empty:
        top_region = low["region"].value_counts()
        hint += (f" Например, в {year} году из {len(low)} стран с продолжительностью жизни ниже {LOW_LIFE} лет "
                 f"{top_region.iloc[0]} — из региона «{top_region.index[0]}».")
    st.caption(hint)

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
