FROM python:3.12-slim

WORKDIR /app

# System-Abhängigkeiten für asyncua (braucht cryptography → gcc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ .

# DB-Verzeichnis existiert im Container – Volume wird von docker-compose gemountet
RUN mkdir -p /data

CMD ["python", "main.py"]