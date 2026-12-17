import sqlite3
from contextlib import closing
from pathlib import Path

import streamlit as st

# путь от файла, а не от текущей папки: так работает и локально, и в облаке
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "notes.db"
DB_PATH.parent.mkdir(exist_ok=True)


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS notes (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   title TEXT NOT NULL,
                   body TEXT,
                   created_at TEXT DEFAULT CURRENT_TIMESTAMP)"""
        )


def add_note(title, body):
    with closing(get_conn()) as conn, conn:
        conn.execute("INSERT INTO notes (title, body) VALUES (?, ?)", (title, body))


def load_notes(query=""):
    with closing(get_conn()) as conn:
        return conn.execute(
            # created_at хранится в UTC (CURRENT_TIMESTAMP); показываем местное время сервера
            "SELECT id, title, body, datetime(created_at, 'localtime') FROM notes "
            "WHERE title LIKE ? OR body LIKE ? ORDER BY id DESC",
            (f"%{query}%", f"%{query}%"),
        ).fetchall()


def delete_note(note_id):
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


init_db()
st.caption("Практическая работа 6 · База данных SQLite")
st.title("Заметки")

with st.form("note_form", clear_on_submit=True):
    title = st.text_input("Заголовок", max_chars=200)
    body = st.text_area("Текст", max_chars=5000)
    submitted = st.form_submit_button("Сохранить")
if submitted:
    if title.strip():
        add_note(title.strip(), body)
        st.success("Заметка сохранена")
    else:
        st.error("Заголовок не может быть пустым")

st.subheader("Сохранённые заметки")
query = st.text_input("Поиск", placeholder="Заголовок или текст")
notes = load_notes(query)
if not notes:
    st.info("Заметок пока нет.")
for note_id, note_title, note_body, created in notes:
    with st.expander(f"{note_title} — {created}"):
        st.text(note_body or "(без текста)")  # st.text не интерпретирует Markdown/HTML из ввода
        st.button("Удалить", key=f"del_{note_id}", on_click=delete_note, args=(note_id,))
