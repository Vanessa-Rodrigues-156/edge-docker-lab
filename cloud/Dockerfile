FROM python:3.10-slim
WORKDIR /app
COPY cloud_app.py .
RUN pip install --no-cache-dir flask
CMD ["python","cloud_app.py"]