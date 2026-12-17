"""Классификатор ирисов — результат лабораторной работы № 5."""
import pandas as pd
import streamlit as st
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

NAMES_RU = {"setosa": "Ирис щетинистый (setosa)", "versicolor": "Ирис разноцветный (versicolor)",
            "virginica": "Ирис виргинский (virginica)"}


@st.cache_resource
def train():
    ds = load_iris(as_frame=True)
    X_train, X_test, y_train, y_test = train_test_split(
        ds.data, ds.target, test_size=0.25, random_state=42, stratify=ds.target
    )
    model = make_pipeline(StandardScaler(), RandomForestClassifier(n_estimators=100, random_state=42))
    model.fit(X_train, y_train)
    return model, accuracy_score(y_test, model.predict(X_test)), ds.data, list(ds.target_names)


model, acc, X, classes = train()
st.caption("Практическая работа 6 · Модель из ПР 5")
st.title("Классификатор ирисов")
st.metric("Accuracy на тестовой выборке", f"{acc:.3f}")

values = {}
cols = st.columns(2)
for i, feature in enumerate(X.columns):
    values[feature] = cols[i % 2].slider(
        feature, float(X[feature].min()), float(X[feature].max()), float(X[feature].mean())
    )

proba = model.predict_proba(pd.DataFrame([values]))[0]
st.success(f"Предсказание: **{NAMES_RU[classes[proba.argmax()]]}** (вероятность {proba.max():.0%})")
st.bar_chart(pd.Series(proba, index=[NAMES_RU[c] for c in classes], name="Вероятность"))
