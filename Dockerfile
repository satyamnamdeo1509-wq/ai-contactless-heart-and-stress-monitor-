FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml README.md ./
COPY heart_platform ./heart_platform
COPY artifacts ./artifacts
RUN pip install --no-cache-dir . && useradd --create-home appuser && mkdir -p /app/data && chown appuser /app/data
USER appuser
EXPOSE 8000
CMD ["uvicorn", "heart_platform.main:app", "--host", "0.0.0.0", "--port", "8000"]
