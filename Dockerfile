FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8501

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-dejavu-core \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY app ./app
COPY assets ./assets
COPY src ./src
COPY database ./database
COPY models ./models
COPY data/bank_offers_catalog.json ./data/bank_offers_catalog.json
COPY data/processed/dice_reference.parquet ./data/processed/dice_reference.parquet
COPY data/processed/eda_summary.json ./data/processed/eda_summary.json
COPY .streamlit ./.streamlit

RUN rm -f /app/database/*.db

EXPOSE 8501

CMD ["sh", "-c", "streamlit run app/main.py --server.port=${PORT:-8501} --server.address=0.0.0.0 --server.headless=true"]

