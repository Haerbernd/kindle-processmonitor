FROM node:20-slim

# Chromium + System-Abhängigkeiten für Puppeteer
# (analog zu gcc/libffi-dev im Industrial Collector)
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium \
    ca-certificates \
    fonts-liberation \
    libnss3 \
    libatk-bridge2.0-0 \
    libx11-xcb1 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Puppeteer soll kein eigenes Chromium laden → System-Chromium nutzen
ENV PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
ENV CHROMIUM_PATH=/usr/bin/chromium

WORKDIR /app

COPY package.json ./
RUN npm install --omit=dev

COPY src/ ./src/

# DB-Verzeichnis existiert im Container – Volume wird von docker-compose gemountet
RUN mkdir -p /data

CMD ["node", "src/main.js"]
