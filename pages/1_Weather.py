import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = "https://api.open-meteo.com/v1/forecast"
CITIES = {
    "Бишкек": (42.87, 74.59),
    "Ош": (40.53, 72.80),
    "Каракол": (42.49, 78.39),
    "Нарын": (41.43, 75.99),
    "Алматы": (43.24, 76.95),
}


@st.cache_data(ttl=1800, show_spinner="Запрашиваю прогноз...")
def get_forecast(lat: float, lon: float, days: int) -> pd.DataFrame:
    response = requests.get(
        API_URL,
        params={
            "latitude": lat, "longitude": lon,
            "hourly": "temperature_2m,precipitation",
            "forecast_days": days, "timezone": "auto",
        },
        timeout=10,
    )
    response.raise_for_status()
    hourly = response.json().get("hourly")
    if not hourly:
        raise ValueError("сервис вернул пустой ответ")
    df = pd.DataFrame(hourly)
    df["time"] = pd.to_datetime(df["time"])
    return df


st.caption("Практическая работа 6 · Данные из API")
st.title("Прогноз погоды")

c1, c2 = st.columns(2)
city = c1.selectbox("Город", list(CITIES))
days = c2.slider("Дней прогноза", 1, 7, 3)

try:
    df = get_forecast(*CITIES[city], days)
except (requests.RequestException, ValueError, KeyError) as exc:
    st.error(f"Не удалось получить данные от сервиса: {exc}")
    st.stop()

m1, m2, m3 = st.columns(3)
m1.metric("Максимум, °C", f"{df['temperature_2m'].max():.1f}")
m2.metric("Минимум, °C", f"{df['temperature_2m'].min():.1f}")
m3.metric("Осадки, мм", f"{df['precipitation'].sum():.1f}")

fig = px.line(
    df, x="time", y="temperature_2m",
    labels={"time": "Время", "temperature_2m": "Температура, °C"},
    title=f"Температура воздуха: {city}, {days} дн.",
)
st.plotly_chart(fig)

daily = df.set_index("time").resample("D").agg({"temperature_2m": ["min", "max"], "precipitation": "sum"})
daily.columns = ["Мин, °C", "Макс, °C", "Осадки, мм"]
daily.index = daily.index.strftime("%d.%m")
st.dataframe(daily.round(1))
st.caption("Источник: Open-Meteo (open-meteo.com), данные кешируются на 30 минут.")
