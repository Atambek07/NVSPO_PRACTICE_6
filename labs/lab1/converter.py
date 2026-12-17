"""Задания 3–4: универсальный конвертер величин."""
import streamlit as st

st.set_page_config(page_title="Конвертер величин", page_icon=":material/swap_horiz:")

# Коэффициенты перевода в базовую единицу (метр, килограмм)
LINEAR = {
    "Длина": {"мм": 0.001, "см": 0.01, "м": 1.0, "км": 1000.0, "дюйм": 0.0254, "фут": 0.3048, "миля": 1609.344},
    "Масса": {"г": 0.001, "кг": 1.0, "т": 1000.0, "фунт": 0.45359237, "унция": 0.028349523125},
}
TEMPERATURE = ["°C", "°F", "K"]


def to_celsius(value: float, unit: str) -> float:
    if unit == "°F":
        return (value - 32) * 5 / 9
    if unit == "K":
        return value - 273.15
    return value


def from_celsius(value: float, unit: str) -> float:
    if unit == "°F":
        return value * 9 / 5 + 32
    if unit == "K":
        return value + 273.15
    return value


def convert(category: str, value: float, src: str, dst: str) -> float:
    if category == "Температура":
        return from_celsius(to_celsius(value, src), dst)
    factors = LINEAR[category]
    return value * factors[src] / factors[dst]


# self-check: ключевые значения конвертера
assert abs(convert("Температура", 100, "°C", "°F") - 212) < 1e-9
assert abs(convert("Длина", 1, "км", "м") - 1000) < 1e-9

with st.sidebar:
    st.header("Настройки")
    digits = st.slider("Знаков после запятой", 0, 6, 2)
    mode = st.radio("Отображение", ["Метрика", "Текст"])

st.caption("Практическая работа 1 · Задание 3")
st.title("Конвертер величин")
category = st.radio("Категория", ["Температура", "Длина", "Масса"], horizontal=True)
units = TEMPERATURE if category == "Температура" else list(LINEAR[category])

c1, c2, c3 = st.columns(3)
value = c1.number_input("Значение", value=1.0, format="%.3f")
src = c2.selectbox("Из", units, index=0)
dst = c3.selectbox("В", units, index=1)

if category == "Температура" and to_celsius(value, src) < -273.15:
    st.error("Температура ниже абсолютного нуля невозможна.")
else:
    result = convert(category, value, src, dst)
    text = f"{value:g} {src} = {result:.{digits}f} {dst}"
    if mode == "Метрика":
        st.metric(f"Результат, {dst}", f"{result:.{digits}f}")
    else:
        st.success(text)

with st.expander("Как это работает"):
    st.markdown(
        "Для длины и массы значение сначала переводится в базовую единицу (метр, килограмм) "
        "умножением на коэффициент из словаря, затем делится на коэффициент целевой единицы.  \n"
        "Температура не линейна по коэффициенту, поэтому переводится через градусы Цельсия: "
        "°F = °C·9/5 + 32, K = °C + 273,15."
    )
