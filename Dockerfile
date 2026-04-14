# Этап 1: Сборка зависимостей
FROM python:3.11-slim as builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Этап 2: Финальный образ для запуска
FROM python:3.11-slim

WORKDIR /app

# Копирование зависимостей из сборщика
COPY --from=builder /root/.local /root/.local
COPY . .

# Убеждаемся, что скрипты в .local находятся в PATH
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["sanic", "app.main:app", "--host=0.0.0.0", "--port=8000"]
