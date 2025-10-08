FROM python:3.11-slim

WORKDIR /app

COPY backup.py /app/backup.py
RUN pip install --no-cache-dir pymongo

ENV BACKUP_DIR=/backup
ENV MONGO_URL=mongodb://mongo:27017/inventagents

VOLUME ["/backup"]

CMD ["python", "/app/backup.py"]
