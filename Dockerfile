FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/server
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt && useradd --uid 10001 --create-home samvidhan
COPY server ./server
RUN mkdir -p data logs && chown samvidhan:samvidhan data logs
USER samvidhan
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/live', timeout=3)"
CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
