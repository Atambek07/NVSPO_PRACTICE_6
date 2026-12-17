"""Подготовка учебных наборов данных (запустить один раз: python make_data.py)."""
import plotly.express as px

px.data.tips().to_csv("tips.csv", index=False)
px.data.gapminder().to_csv("gapminder.csv", index=False)
px.data.iris().to_csv("iris.csv", index=False)
print("Готово: tips.csv, gapminder.csv, iris.csv")
