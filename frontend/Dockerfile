FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir chainlit httpx

COPY . .

EXPOSE 8080
CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "8080"]
