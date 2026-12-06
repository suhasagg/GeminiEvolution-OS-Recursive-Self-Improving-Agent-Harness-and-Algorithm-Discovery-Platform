FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY geminievolution ./geminievolution
RUN pip install --no-cache-dir . && useradd --uid 10001 --create-home evolution && mkdir /state && chown evolution /state
USER 10001
ENV STATE_DB=/state/evolution.db
EXPOSE 8080
CMD ["uvicorn","geminievolution.api:app","--host","0.0.0.0","--port","8080","--workers","1","--limit-concurrency","16"]
