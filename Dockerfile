FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /code

# Install dependencies first so Docker can reuse this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Run as a normal user; /data is where the SQLite file lives
RUN useradd --uid 1000 --create-home appuser \
    && mkdir /data \
    && chown appuser /data
USER appuser

ENV DATABASE_URL=sqlite:////data/piazza.db

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]