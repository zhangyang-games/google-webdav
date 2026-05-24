FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn
COPY server.py .
COPY index.html .
EXPOSE 7777
CMD ["python3", "server.py"]
