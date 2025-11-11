FROM python:3.10-slim
WORKDIR /app
COPY supervisor.py .
RUN pip install --no-cache-dir flask requests psutil
CMD ["python","supervisor.py"]