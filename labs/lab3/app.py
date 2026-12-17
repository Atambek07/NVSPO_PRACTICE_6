"""Практическая работа № 3. Анализ набора данных (базовый + повышенный уровень)."""
import csv
import io
import time

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Анализ данных", page_icon=":material/table_chart:", layout="wide")

AGG_FUNCS = {"Среднее": "mean", "Сумма": "sum", "Медиана": "median", "Количество": "count"}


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
def load_demo() -> pd.DataFrame:
    time.sleep(1)  # имитация медленного источника, чтобы был заметен эффект кеша
    return px.data.tips()


def timed(func, *args):
    """Возвращает результат функции и время вызова (для замера кеша)."""
    start = time.perf_counter()
    result = func(*args)
    return result, time.perf_counter() - start


st.caption("Практическая работа 3 · Работа с данными")
st.title("Анализ набора данных")

# ---------- загрузка с обработкой ошибок ----------
uploaded = st.file_uploader("Загрузите CSV-файл", type=["csv"])
is_demo = uploaded is None
if uploaded is not None:
    raw = uploaded.getvalue()
    if not raw.strip():
        st.error("Загружен пустой файл. Выберите файл с данными.")
        st.stop()
    try:
        df, elapsed = timed(read_csv_bytes, raw)
    except ValueError as exc:  # ParserError, EmptyDataError, ошибки кодировки — подклассы ValueError
        st.error(f"Файл не похож на корректный CSV: {exc}")
        st.stop()
    if df.empty or df.shape[1] == 0:
        st.error("В файле нет строк с данными.")
        st.stop()
else:
    st.info("Файл не загружен — используется демонстрационный набор tips.")
    df, elapsed = timed(load_demo)

# повышенный уровень, задание 4: замер кеша
source = "из кеша" if elapsed < 0.5 else "загружено заново"
st.caption(f"Данные получены за {elapsed:.3f} с — {source}")

# ---------- боковая панель: пропуски и фильтры ----------
with st.sidebar:
    st.header("Пропуски")
    strategy = st.radio(
        "Стратегия обработки", ["Не трогать", "Удалить строки", "Заполнить средним"]
    )

before_rows, before_na = len(df), int(df.isna().sum().sum())
if strategy == "Удалить строки":
    df = df.dropna()
elif strategy == "Заполнить средним":
    df = df.fillna(df.mean(numeric_only=True))

num_cols = df.select_dtypes("number").columns.tolist()
cat_cols = df.select_dtypes(exclude="number").columns.tolist()

filtered = df.copy()
with st.sidebar:
    st.caption(
        f"Строк: {before_rows} → {len(df)}; пропусков: {before_na} → {int(df.isna().sum().sum())}"
    )
    st.header("Фильтры")
    for col in cat_cols[:3]:
        options = sorted(df[col].dropna().astype(str).unique())
        if len(options) > 50:  # столбцы-идентификаторы не превращаем в огромный список
            continue
        chosen = st.multiselect(col, options, default=options)
        filtered = filtered[filtered[col].astype(str).isin(chosen)]
    for col in num_cols[:3]:
        lo, hi = float(df[col].min()), float(df[col].max())
        if lo < hi:
            rng = st.slider(col, lo, hi, (lo, hi))
            # пропуски не отбрасываем фильтром: ими управляет стратегия обработки выше
            filtered = filtered[filtered[col].between(*rng) | filtered[col].isna()]

if not num_cols:
    st.warning("В данных нет числовых столбцов: агрегация и корреляции недоступны.")

tab_overview, tab_table, tab_agg, tab_corr = st.tabs(
    ["Обзор", "Таблица", "Агрегация", "Корреляции"]
)

# ---------- Обзор ----------
with tab_overview:
    c1, c2, c3 = st.columns(3)
    c1.metric("Строк", filtered.shape[0], delta=filtered.shape[0] - df.shape[0] or None)
    c2.metric("Столбцов", filtered.shape[1])
    c3.metric("Пропусков", int(filtered.isna().sum().sum()))

    info = pd.DataFrame(
        {
            "Тип": filtered.dtypes.astype(str),
            "Пропусков": filtered.isna().sum(),
            "Уникальных": filtered.nunique(),
        }
    ).rename_axis("Столбец")
    st.subheader("Типы данных и пропуски")
    st.dataframe(info)
    if num_cols and not filtered.empty:
        st.subheader("Описательная статистика")
        st.dataframe(filtered.describe().T.round(2))

# ---------- Таблица (редактируемая) ----------
with tab_table:
    if filtered.empty:
        st.warning("По выбранным фильтрам нет данных.")
    else:
        st.caption(f"Показано строк: {len(filtered)} из {len(df)}. Таблицу можно редактировать.")
        column_config = {}
        if is_demo:
            column_config = {
                "total_bill": st.column_config.NumberColumn("Счёт, $", format="$%.2f"),
                "tip": st.column_config.ProgressColumn(
                    "Чаевые, $", format="$%.2f", min_value=0.0, max_value=float(df["tip"].max())
                ),
                "size": st.column_config.NumberColumn("Гостей", format="%d"),
            }
        edited = st.data_editor(
            filtered, hide_index=True, num_rows="dynamic", column_config=column_config, key="editor"
        )
        e1, e2, e3 = st.columns(3)
        e1.metric("Строк после правок", len(edited), delta=len(edited) - len(filtered) or None)
        e2.metric("Пропусков после правок", int(edited.isna().sum().sum()))
        if num_cols:
            first = num_cols[0]
            e3.metric(f"Среднее «{first}»", f"{pd.to_numeric(edited[first], errors='coerce').mean():.2f}")

        csv = edited.to_csv(index=False).encode("utf-8")
        st.download_button("Скачать CSV", csv, icon=":material/download:", file_name="filtered.csv", mime="text/csv")

# ---------- Агрегация ----------
with tab_agg:
    if not num_cols or filtered.empty:
        st.info("Для агрегации нужны числовые столбцы и непустая выборка.")
    else:
        group_options = cat_cols or num_cols
        a1, a2, a3 = st.columns(3)
        group_col = a1.selectbox("Группировать по", group_options)
        value_col = a2.selectbox("Числовой столбец", [c for c in num_cols if c != group_col] or num_cols)
        func_name = a3.selectbox("Функция", list(AGG_FUNCS))
        result = (
            filtered.groupby(group_col)[value_col]
            .agg(AGG_FUNCS[func_name])
            .round(2)
            .rename(f"{func_name} ({value_col})")  # без двоеточия: Altair читает «:» как тип поля
        )
        st.dataframe(result)
        st.bar_chart(result)

# ---------- Корреляции ----------
with tab_corr:
    if len(num_cols) < 2 or filtered.empty:
        st.info("Для корреляций нужно минимум два числовых столбца.")
    else:
        corr = filtered[num_cols].corr().round(2)
        fig = px.imshow(
            corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
            title="Матрица корреляций Пирсона",
        )
        st.plotly_chart(fig)
