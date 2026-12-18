"""Загрузка свежих данных Всемирного банка для дашборда (запустить: python make_data.py).

Показатели (World Development Indicators, лицензия CC BY 4.0):
  SP.DYN.LE00.IN     — ожидаемая продолжительность жизни при рождении, лет
  NY.GDP.PCAP.PP.KD  — ВВП на душу населения по ППС, постоянные международные доллары 2021 года
  SP.POP.TOTL        — население, человек
ВВП по ППС публикуется с 1990 года, поэтому период 1990–2024.
Результат: data/world_bank.csv в формате, похожем на px.data.gapminder().
"""
from pathlib import Path

import pandas as pd
import requests

API = "https://api.worldbank.org/v2"
YEARS = (1990, 2024)
INDICATORS = {"SP.DYN.LE00.IN": "lifeExp", "NY.GDP.PCAP.PP.KD": "gdpPercap", "SP.POP.TOTL": "pop"}
# Регионы Всемирного банка (в API у некоторых названий есть пробел на конце)
REGIONS_RU = {
    "East Asia & Pacific": "Восточная Азия и Океания",
    "Europe & Central Asia": "Европа и Центральная Азия",
    "Latin America & Caribbean": "Латинская Америка",
    "Middle East & North Africa": "Ближний Восток и Сев. Африка",
    "Middle East, North Africa, Afghanistan & Pakistan": "Ближний Восток и Сев. Африка",
    "North America": "Северная Америка",
    "South Asia": "Южная Азия",
    "Sub-Saharan Africa": "Африка южнее Сахары",
}
OUT = Path(__file__).with_name("data") / "world_bank.csv"


def get_json(url: str, params: dict) -> list:
    response = requests.get(url, params={"format": "json", "per_page": 20000, **params}, timeout=120)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
        raise ValueError(f"неожиданный ответ API: {str(payload)[:200]}")
    return payload[1]


def load_countries() -> pd.DataFrame:
    rows = get_json(f"{API}/country", {})
    countries = [
        {"iso_alpha": r["id"], "region": REGIONS_RU.get(r["region"]["value"].strip())}
        for r in rows
        if r["region"]["value"].strip() != "Aggregates"  # отбрасываем «Мир», «ОЭСР» и т. п.
    ]
    df = pd.DataFrame(countries)
    unknown = df[df["region"].isna()]
    if not unknown.empty:
        raise ValueError(f"нет перевода региона для: {unknown['iso_alpha'].tolist()}")
    return df


def load_indicator(code: str, column: str) -> pd.DataFrame:
    rows = get_json(f"{API}/country/all/indicator/{code}", {"date": f"{YEARS[0]}:{YEARS[1]}"})
    return pd.DataFrame(
        {"iso_alpha": r["countryiso3code"], "country": r["country"]["value"],
         "year": int(r["date"]), column: r["value"]}
        for r in rows
    )


def main() -> None:
    countries = load_countries()
    frames = [load_indicator(code, col) for code, col in INDICATORS.items()]
    df = frames[0]
    for frame in frames[1:]:
        df = df.merge(frame.drop(columns="country"), on=["iso_alpha", "year"], how="outer")
    df = df.merge(countries, on="iso_alpha", how="inner")  # только страны, без агрегатов
    # оставляем годы, где у страны есть все три показателя: иначе точка на графике неполная
    df = df.dropna(subset=list(INDICATORS.values()))
    df["pop"] = df["pop"].astype("int64")
    df = df[["country", "iso_alpha", "region", "year", "lifeExp", "pop", "gdpPercap"]]
    df = df.sort_values(["country", "year"]).round({"lifeExp": 2, "gdpPercap": 1})
    OUT.parent.mkdir(exist_ok=True)
    df.to_csv(OUT, index=False)
    latest = df[df["year"] == YEARS[1]]
    print(f"Сохранено {len(df)} строк: {df['country'].nunique()} стран, {df['year'].min()}–{df['year'].max()}; "
          f"в {YEARS[1]} году {len(latest)} стран → {OUT}")


if __name__ == "__main__":
    main()
