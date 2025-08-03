FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
# Added because of requirement pandas that suggested to put it
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ /app/src/
COPY test/ /app/test/
# For regression tests
COPY src/config.ini /app/config.ini
ENV DESTINATION_DUCKDB_PATH=/data/database.db

CMD ["python", "src/connector.py"]