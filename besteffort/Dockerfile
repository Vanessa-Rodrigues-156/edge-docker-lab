FROM python:3.10-slim
WORKDIR /app
COPY besteffort_app.py .
RUN pip install --no-cache-dir flask requests
CMD ["python","besteffort_app.py"]