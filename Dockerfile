FROM python:3.13-slim
WORKDIR /app
COPY app.py .
COPY static ./static
ENV PORT=8000 DB_PATH=/data/scandiner.db
VOLUME /data
EXPOSE 8000
CMD ["python","app.py"]
