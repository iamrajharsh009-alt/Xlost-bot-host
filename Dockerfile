# LOST panel — container
FROM python:3.12-slim

WORKDIR /app
COPY Panel.py /app/Panel.py

ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=3000 DATA_DIR=/data
VOLUME ["/data"]

EXPOSE 3000
CMD ["python3", "/app/Panel.py"]
