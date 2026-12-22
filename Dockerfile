FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH_HOST=0.0.0.0 \
    PATH_PORT=8080

WORKDIR /app
COPY path_demand_forecasting/ ./path_demand_forecasting/
COPY main.py ./main.py

RUN groupadd --system app && useradd --system --gid app --home-dir /app app \
    && chown -R app:app /app
USER app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/health', timeout=2).read()" || exit 1

CMD ["python", "main.py", "serve", "--host", "0.0.0.0", "--port", "8080"]
