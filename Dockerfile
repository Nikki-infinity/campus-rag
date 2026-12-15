FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data

EXPOSE 8000

# 云平台通常会注入 PORT 环境变量（Render/Railway 等）
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
