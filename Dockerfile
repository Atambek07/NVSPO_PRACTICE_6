# Альтернатива публикации из методички: приложение в контейнере.
#   docker build -t nvspo-practice-6 .
#   docker run --rm -p 8501:8501 nvspo-practice-6
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
# увеличенный таймаут и повторы: на медленном канале PyPI обрывает скачивание крупных пакетов
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -r requirements.txt

COPY . .
# процесс не от root: так меньше ущерба, если в приложении найдётся уязвимость
RUN useradd --create-home app && mkdir -p data && chown -R app:app /app
USER app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "Home.py", "--server.address=0.0.0.0", "--server.port=8501"]
