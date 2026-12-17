"""Практическая работа № 2. Менеджер задач (базовый + повышенный уровень)."""
import json
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Менеджер задач", page_icon=":material/checklist:", layout="wide")

PRIORITIES = ["Низкий", "Средний", "Высокий"]
# приоритет — приглушённая метка: цвет несёт смысл, а не украшение
BADGES = {"Высокий": ":red-badge[Высокий]", "Средний": ":orange-badge[Средний]", "Низкий": ":gray-badge[Низкий]"}
TASKS_FILE = Path(__file__).with_name("tasks.json")


# ---------- постоянное хранение (повышенный уровень, задание 1) ----------
def load_tasks() -> list[dict]:
    if not TASKS_FILE.exists():
        return []
    try:
        return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        st.warning(f"Файл задач повреждён и не загружен: {exc}")
        return []


def save_tasks() -> None:
    TASKS_FILE.write_text(
        json.dumps(st.session_state.tasks, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()
    st.session_state.next_id = max((t["id"] for t in st.session_state.tasks), default=0) + 1


# ---------- операции над задачами (callbacks) ----------
def add_task(title: str, priority: str, due: date | None) -> None:
    st.session_state.tasks.append(
        {
            "id": st.session_state.next_id,
            "title": title,
            "priority": priority,
            "done": False,
            "due": due.isoformat() if due else None,
        }
    )
    st.session_state.next_id += 1
    save_tasks()


def delete_task(task_id: int) -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if t["id"] != task_id]
    save_tasks()


def toggle_task(task_id: int) -> None:
    for t in st.session_state.tasks:
        if t["id"] == task_id:
            t["done"] = st.session_state[f"done_{task_id}"]
    save_tasks()


def delete_done() -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if not t["done"]]
    save_tasks()


def mark_all_done() -> None:
    for t in st.session_state.tasks:
        t["done"] = True
        st.session_state[f"done_{t['id']}"] = True
    save_tasks()


def is_overdue(task: dict) -> bool:
    return bool(task["due"]) and not task["done"] and date.fromisoformat(task["due"]) < date.today()


# ---------- интерфейс ----------
st.caption("Практическая работа 2 · Виджеты, макет и состояние")
st.title("Менеджер задач")

with st.sidebar:
    st.header("Новая задача")
    with st.form("add_form", clear_on_submit=True):
        title = st.text_input("Название")
        priority = st.selectbox("Приоритет", PRIORITIES, index=1)
        has_due = st.checkbox("Указать срок", value=True)
        due = st.date_input("Срок выполнения", value=date.today(), format="DD.MM.YYYY")
        submitted = st.form_submit_button("Добавить")
    if submitted:
        if title.strip():
            add_task(title.strip(), priority, due if has_due else None)
        else:
            st.error("Название не может быть пустым.")

    st.header("Фильтры")
    chosen = st.multiselect("Приоритеты", PRIORITIES, default=PRIORITIES)
    query = st.text_input("Поиск по названию")
    sort_by = st.selectbox("Сортировка", ["По добавлению", "По приоритету", "По сроку", "По названию"])

    st.header("Массовые действия")
    st.button("Отметить все выполненными", on_click=mark_all_done, use_container_width=True)
    st.button("Удалить выполненные", on_click=delete_done, use_container_width=True)

tasks = st.session_state.tasks
total = len(tasks)
done = sum(t["done"] for t in tasks)
overdue = sum(is_overdue(t) for t in tasks)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Всего", total)
c2.metric("Выполнено", done)
c3.metric("Осталось", total - done)
c4.metric("Просрочено", overdue)
st.progress(done / total if total else 0.0)

tab_tasks, tab_stats, tab_editor = st.tabs(["Задачи", "Статистика", "Редактор"])

with tab_tasks:
    visible = [t for t in tasks if t["priority"] in chosen and query.lower() in t["title"].lower()]
    sort_keys = {
        "По приоритету": lambda t: -PRIORITIES.index(t["priority"]),
        "По сроку": lambda t: t["due"] or "9999-12-31",
        "По названию": lambda t: t["title"].lower(),
    }
    if sort_by in sort_keys:
        visible = sorted(visible, key=sort_keys[sort_by])

    if not tasks:
        st.info("Задач пока нет. Добавьте первую в боковой панели.")
    elif not chosen:
        st.warning("Фильтр пуст: выберите хотя бы один приоритет.")
    elif not visible:
        st.info("Нет задач, подходящих под фильтр.")

    for t in visible:
        left, mid, due_col, right = st.columns([6, 2, 2, 1])
        label = f"~~{t['title']}~~" if t["done"] else t["title"]
        # значение берётся из session_state по стабильному ключу (id), а не из value=
        st.session_state.setdefault(f"done_{t['id']}", t["done"])
        left.checkbox(label, key=f"done_{t['id']}", on_change=toggle_task, args=(t["id"],))
        mid.markdown(BADGES[t['priority']])
        if t["due"]:
            due_text = date.fromisoformat(t["due"]).strftime("%d.%m.%Y")
            due_col.markdown(f":red[:material/schedule: {due_text}]" if is_overdue(t) else due_text)
        right.button(":material/delete:", help="Удалить задачу", key=f"del_{t['id']}", on_click=delete_task, args=(t["id"],))

with tab_stats:
    if not tasks:
        st.info("Статистика появится после добавления задач.")
    else:
        df = pd.DataFrame(tasks)
        df["Статус"] = df["done"].map({True: "Выполнена", False: "Не выполнена"})
        table = (
            pd.crosstab(df["priority"], df["Статус"])
            .reindex(PRIORITIES, fill_value=0)
            .rename_axis("Приоритет")
        )
        st.dataframe(table)
        st.bar_chart(table)

with tab_editor:
    st.caption("Изменения в таблице сразу записываются в состояние и в tasks.json.")
    editor_df = pd.DataFrame(tasks, columns=["id", "title", "priority", "done", "due"])
    editor_df["due"] = pd.to_datetime(editor_df["due"]).dt.date
    edited = st.data_editor(
        editor_df,
        hide_index=True,
        disabled=["id"],
        key="editor",
        column_config={
            "id": "ID",
            "title": st.column_config.TextColumn("Название", required=True),
            "priority": st.column_config.SelectboxColumn("Приоритет", options=PRIORITIES, required=True),
            "done": st.column_config.CheckboxColumn("Выполнена"),
            "due": st.column_config.DateColumn("Срок", format="DD.MM.YYYY"),
        },
    )
    if not edited.equals(editor_df):
        new_tasks = []
        for row in edited.to_dict("records"):
            due_value = row["due"]
            new_tasks.append(
                {
                    "id": int(row["id"]),
                    "title": str(row["title"]),
                    "priority": row["priority"],
                    "done": bool(row["done"]),
                    "due": due_value.isoformat() if pd.notna(due_value) and due_value else None,
                }
            )
            st.session_state[f"done_{int(row['id'])}"] = bool(row["done"])
        st.session_state.tasks = new_tasks
        save_tasks()
        # правки редактора хранятся по номеру строки; после применения их сбрасываем,
        # иначе после удаления задачи на другой вкладке они легли бы на чужие строки
        st.session_state.pop("editor", None)
        st.rerun()
