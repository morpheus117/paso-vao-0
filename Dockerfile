FROM node:24-bookworm-slim AS ui
WORKDIR /app
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY index.html main.jsx useStatus.js gps.mjs postcss.config.cjs style.css inventory.json examples.json ./
COPY public public
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY inventory.py adapters.py api.py rules.py nap.py inventory.json ./
COPY --from=ui /app/dist dist
USER 65534:65534
EXPOSE 8000
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000","--no-access-log","--proxy-headers"]
