FROM python:3.12-alpine
WORKDIR /app
RUN pip install --no-cache-dir flask==3.1.0 pymysql==1.1.1 gunicorn==23.0.0
COPY app.py .
EXPOSE 8080
# 1 worker suffit pour le lab ; timeout large pour les injections time-based
CMD ["gunicorn", "-b", "0.0.0.0:8080", "-w", "2", "--timeout", "120", "app:app"]
