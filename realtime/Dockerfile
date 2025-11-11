FROM python:3.10-slim
WORKDIR /app
COPY realtime_app.py .
RUN pip install --no-cache-dir flask
CMD ["python","realtime_app.py"]