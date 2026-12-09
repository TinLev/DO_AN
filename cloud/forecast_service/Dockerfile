# Build context: the cloud/ directory (see docker-compose.yml).
FROM python:3.12-slim

WORKDIR /srv
COPY forecast_service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common/aqm_cloud ./aqm_cloud
COPY forecast_service/app ./app
COPY forecast_service/model ./model

ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "app.main"]
