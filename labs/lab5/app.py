"""Практическая работа № 5. Классификация: обучение и предсказание (базовый + повышенный)."""
import csv
import io
import pickle

import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.compose import make_column_transformer
from sklearn.datasets import load_breast_cancer, load_iris, load_wine
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

st.set_page_config(page_title="ML в Streamlit", page_icon=":material/model_training:", layout="wide")

DATASETS = {
    "Ирисы": load_iris,
    "Вино": load_wine,
    "Рак молочной железы": load_breast_cancer,
}
OWN = "Свой CSV-файл"
MODELS = ["Логистическая регрессия", "k ближайших соседей", "Случайный лес"]
DEFAULT_PARAMS = {
    "Логистическая регрессия": {"C": 1.0},
    "k ближайших соседей": {"k": 5},
    "Случайный лес": {"n": 100, "depth": 5},
}


@st.cache_data
def load_data(name):
    ds = DATASETS[name]()
    X = pd.DataFrame(ds.data, columns=ds.feature_names)
    y = pd.Series(ds.target, name="target")
    return X, y, [str(c) for c in ds.target_names]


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


def split(X, y, test_size, seed):
    return train_test_split(X, y, test_size=test_size, random_state=seed, stratify=y)


def build_model(name, params, seed, X):
    if name == "Логистическая регрессия":
        clf = LogisticRegression(C=params["C"], max_iter=1000)
    elif name == "k ближайших соседей":
        clf = KNeighborsClassifier(n_neighbors=params["k"])
    else:
        clf = RandomForestClassifier(n_estimators=params["n"], max_depth=params["depth"], random_state=seed)
    num = X.select_dtypes("number").columns.tolist()
    cat = X.columns.difference(num).tolist()
    # предобработка внутри Pipeline: параметры считаются только по обучающей выборке
    prep = make_column_transformer(
        (make_pipeline(SimpleImputer(strategy="mean"), StandardScaler()), num),
        (make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore")), cat),
    )
    return make_pipeline(prep, clf)


@st.cache_resource(max_entries=64)  # не копим модели бесконечно при переборе параметров
def train_model(data_key, X, y, model_name, params_items, test_size, seed):
    X_train, _, y_train, _ = split(X, y, test_size, seed)
    model = build_model(model_name, dict(params_items), seed, X)
    model.fit(X_train, y_train)
    return model


@st.cache_data(max_entries=64)
def cross_validate(data_key, X, y, model_name, params_items, seed, folds):
    # без кеша 5 обучений повторялись бы при каждом движении любого слайдера
    return cross_val_score(build_model(model_name, dict(params_items), seed, X), X, y, cv=folds)


st.caption("Практическая работа 5 · Машинное обучение")
st.title("Классификация: обучение и предсказание")

with st.sidebar:
    st.header("Настройки")
    dataset = st.selectbox("Набор данных", [*DATASETS, OWN])
    model_name = st.selectbox("Модель", MODELS)
    test_size = st.slider("Доля тестовой выборки", 0.1, 0.5, 0.25, 0.05)
    seed = int(st.number_input("random_state", min_value=0, max_value=10_000, value=42, step=1))
    params = {}
    if model_name == "Логистическая регрессия":
        params["C"] = st.slider("C (обратная сила регуляризации)", 0.01, 10.0, 1.0)
    elif model_name == "k ближайших соседей":
        params["k"] = st.slider("Число соседей k", 1, 25, 5)
    else:
        params["n"] = st.slider("Число деревьев", 10, 300, 100, 10)
        params["depth"] = st.slider("Максимальная глубина", 1, 20, 5)

# ---------- данные ----------
if dataset == OWN:
    uploaded = st.file_uploader("Загрузите CSV-файл", type=["csv"])
    if uploaded is None:
        st.info("Загрузите CSV, затем выберите столбец-цель и признаки.")
        st.stop()
    try:
        own = read_csv_bytes(uploaded.getvalue())
    except ValueError as exc:  # ошибки разбора и кодировки — подклассы ValueError
        st.error(f"Не удалось прочитать файл: {exc}")
        st.stop()
    target = st.selectbox("Столбец-цель", own.columns, index=len(own.columns) - 1)
    features = st.multiselect(
        "Признаки", [c for c in own.columns if c != target],
        default=[c for c in own.columns if c != target],
    )
    if not features:
        st.warning("Выберите хотя бы один признак.")
        st.stop()
    own = own.dropna(subset=[target])
    counts = own[target].value_counts()
    if counts.size > 20:  # проверяем раньше: у непрерывной величины почти все значения уникальны
        st.error(f"В столбце «{target}» {counts.size} разных значений: это похоже на число для регрессии, "
                 "а не на класс. Выберите столбец с категориями.")
        st.stop()
    if counts.size < 2 or counts.min() < 2:
        st.error("В целевом столбце нужно минимум два класса, по 2 и более объекта в каждом.")
        st.stop()
    X = own[features]
    classes = sorted(own[target].unique(), key=str)  # key=str: в столбце могут смешаться строки и числа
    class_names = [str(c) for c in classes]
    y = own[target].map({c: i for i, c in enumerate(classes)}).rename("target")
    data_key = (uploaded.name, uploaded.size, target, tuple(features))
else:
    X, y, class_names = load_data(dataset)
    data_key = dataset

try:
    X_train, X_test, y_train, y_test = split(X, y, test_size, seed)
    model = train_model(data_key, X, y, model_name, tuple(sorted(params.items())), test_size, seed)
    y_pred = model.predict(X_test)
except ValueError as exc:
    # на малых наборах: тест меньше числа классов, соседей k больше, чем объектов, и т. п.
    st.error(f"Модель не обучилась на этих данных: {exc}. Уменьшите k или долю теста либо выберите другой набор.")
    st.stop()
CV_FOLDS = int(min(5, y.value_counts().min()))  # в каждом блоке должен быть каждый класс

if "history" not in st.session_state:
    st.session_state.history = []

tab_data, tab_quality, tab_importance, tab_compare, tab_predict = st.tabs(
    ["Данные", "Качество модели", "Важность признаков", "Сравнение", "Предсказание"]
)

with tab_data:
    c1, c2, c3 = st.columns(3)
    c1.metric("Объектов", len(X))
    c2.metric("Признаков", X.shape[1])
    c3.metric("Классов", len(class_names))
    st.dataframe(X.assign(класс=[class_names[i] for i in y]), hide_index=True)

with tab_quality:
    acc = accuracy_score(y_test, y_pred)
    cv = cross_validate(data_key, X, y, model_name, tuple(sorted(params.items())), seed, CV_FOLDS)
    m1, m2, m3 = st.columns(3)
    m1.metric("Accuracy на тесте", f"{acc:.3f}")
    m2.metric(f"Кросс-валидация ({CV_FOLDS} блоков)", f"{cv.mean():.3f}", help=f"Среднее accuracy по {CV_FOLDS} блокам")
    m3.metric("Разброс CV (σ)", f"{cv.std():.3f}")
    st.caption(
        "Оценка по одному разбиению зависит от того, какие объекты попали в тест; "
        f"кросс-валидация усредняет {CV_FOLDS} разбиений: {', '.join(f'{v:.3f}' for v in cv)}."
    )
    cm = confusion_matrix(y_test, y_pred)
    fig = px.imshow(
        cm, text_auto=True, x=class_names, y=class_names, color_continuous_scale="Blues",
        labels={"x": "Предсказано", "y": "Истинный класс", "color": "Число"},
        title="Матрица ошибок",
    )
    st.plotly_chart(fig)
    rep = classification_report(y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0)
    st.dataframe(pd.DataFrame(rep).T.round(3))
    st.download_button(
        "Скачать модель (pickle)", pickle.dumps(model), icon=":material/download:",
        file_name=f"model_{model_name.replace(' ', '_')}.pkl", mime="application/octet-stream",
    )
    st.caption(":material/warning: Загружайте pickle-файлы только из доверенных источников: при распаковке может выполниться произвольный код.")

with tab_importance:
    clf = model[-1]
    names = [n.split("__", 1)[-1] for n in model[0].get_feature_names_out()]
    if hasattr(clf, "feature_importances_"):
        imp = pd.Series(clf.feature_importances_, index=names, name="Важность")
        title = "Важность признаков (случайный лес)"
    elif hasattr(clf, "coef_"):
        imp = pd.Series(abs(clf.coef_).mean(axis=0), index=names, name="|коэффициент|")
        title = "Средний модуль коэффициентов логистической регрессии"
    else:
        imp = None
        st.info("Для метода k ближайших соседей важность признаков не определена: модель хранит обучающие объекты и не имеет весов.")
    if imp is not None:
        imp = imp.sort_values().tail(15)
        fig = px.bar(imp, orientation="h", title=title, labels={"value": imp.name, "index": "Признак"})
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig)

with tab_compare:
    st.caption("Все три модели с параметрами по умолчанию на выбранном наборе данных.")
    rows = []
    for name in MODELS:
        m = train_model(data_key, X, y, name, tuple(sorted(DEFAULT_PARAMS[name].items())), test_size, seed)
        pred = m.predict(X_test)
        rows.append({
            "Модель": name,
            "Accuracy": round(accuracy_score(y_test, pred), 3),
            "F1 (macro)": round(f1_score(y_test, pred, average="macro"), 3),
        })
    cmp_df = pd.DataFrame(rows)
    st.dataframe(cmp_df, hide_index=True)
    fig = px.bar(
        cmp_df.melt(id_vars="Модель", var_name="Метрика", value_name="Значение"),
        x="Модель", y="Значение", color="Метрика", barmode="group",
        title="Сравнение моделей", range_y=[0, 1.05],
    )
    st.plotly_chart(fig)

with tab_predict:
    st.write("Задайте значения признаков и получите предсказание.")
    values = {}
    cols = st.columns(2)
    for i, feature in enumerate(X.columns):
        col = cols[i % 2]
        key = f"{data_key}_{feature}"
        if pd.api.types.is_numeric_dtype(X[feature]):
            lo, hi = float(X[feature].min()), float(X[feature].max())
            values[feature] = col.slider(feature, lo, hi if hi > lo else lo + 1, float(X[feature].mean()), key=key)
        else:
            values[feature] = col.selectbox(feature, sorted(X[feature].dropna().astype(str).unique()), key=key)
    if st.button("Предсказать", type="primary"):
        proba = model.predict_proba(pd.DataFrame([values]))[0]
        predicted = class_names[proba.argmax()]
        st.success(f"Предсказанный класс: **{predicted}**")
        st.bar_chart(pd.Series(proba, index=class_names, name="Вероятность"))
        st.session_state.history.append(
            {**{k: round(v, 3) if isinstance(v, float) else v for k, v in values.items()},
             "Набор": dataset, "Модель": model_name, "Класс": predicted, "Вероятность": round(float(proba.max()), 3)}
        )
    if st.session_state.history:
        st.subheader("История предсказаний")
        st.dataframe(pd.DataFrame(st.session_state.history), hide_index=True)
        if st.button("Очистить историю"):
            st.session_state.history = []
            st.rerun()
