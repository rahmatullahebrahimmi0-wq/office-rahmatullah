FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=12000

WORKDIR /app

COPY requirements.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 12000
CMD ["sh", "-c", "if [ \"${OFFICE_AUTO_RELOAD:-0}\" = \"1\" ]; then exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --reload; else exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}; fi"]
