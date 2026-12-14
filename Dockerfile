FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=proxy-ca,required=false \
    if [ -f /run/secrets/proxy-ca ]; then \
      pip install --no-cache-dir --cert /run/secrets/proxy-ca -r requirements.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt; \
    fi
COPY app.py knowledge.py etl.py alembic.ini ./
COPY migrations migrations
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
