FROM python:3.14-slim

WORKDIR /app

COPY requirements-a5.txt .
RUN pip install --no-cache-dir -r requirements-a5.txt

COPY project ./project

EXPOSE 8000

CMD ["uvicorn", "project.main:app", "--host", "0.0.0.0", "--port", "8000"]
