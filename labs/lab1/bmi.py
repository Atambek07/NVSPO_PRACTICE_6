"""Задание 2 (+ задание 4): калькулятор индекса массы тела."""
import streamlit as st

st.set_page_config(page_title="Калькулятор ИМТ", page_icon=":material/monitor_weight:")


def calc_bmi(weight_kg: float, height_cm: float) -> float:
    height_m = height_cm / 100
    return weight_kg / height_m**2


def classify(bmi: float) -> tuple[str, str]:
    """Категория по классификации ВОЗ и тип сообщения."""
    if bmi < 18.5:
        return "Недостаточная масса тела", "warning"
    if bmi < 25:
        return "Норма", "success"
    if bmi < 30:
        return "Избыточная масса тела", "warning"
    return "Ожирение", "error"


# Задание 4: настройки в боковой панели
with st.sidebar:
    st.header("Настройки")
    digits = st.number_input("Знаков после запятой", 0, 3, 1)
    show_scale = st.checkbox("Показывать шкалу ВОЗ", value=True)

st.caption("Практическая работа 1 · Задание 2")
st.title("Калькулятор индекса массы тела")

col1, col2 = st.columns(2)
height = col1.number_input("Рост, см", min_value=0.0, max_value=250.0, value=175.0, step=1.0)
weight = col2.number_input("Масса, кг", min_value=0.0, max_value=300.0, value=70.0, step=0.5)

if st.button("Рассчитать", type="primary"):
    if height <= 0 or weight <= 0:
        st.error("Рост и масса должны быть больше нуля.")
    else:
        bmi = calc_bmi(weight, height)
        # шкала ВОЗ задана с шагом 0,1: классифицируем то же значение, что видит пользователь
        # (иначе 24,96 показалось бы как «25,0», но было бы отнесено к норме)
        category, kind = classify(round(bmi, 1))
        st.metric("ИМТ", f"{bmi:.{digits}f}")
        getattr(st, kind)(category)

if show_scale:
    st.table(
        {
            "ИМТ": ["< 18,5", "18,5–24,9", "25,0–29,9", "≥ 30,0"],
            "Категория": ["Недостаточная масса", "Норма", "Избыточная масса", "Ожирение"],
        }
    )

with st.expander("Как это работает"):
    st.markdown(
        "Индекс массы тела вычисляется по формуле  \n"
        "**ИМТ = масса (кг) / рост (м)²**.  \n"
        "Например, при росте 175 см и массе 70 кг: 70 / 1,75² ≈ 22,9 — норма."
    )
    st.latex(r"BMI = \frac{m}{h^2}")
