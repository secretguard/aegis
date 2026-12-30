FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

EXPOSE 5000

# Create the tables, add the sample data, then start the store.
# --reload picks up code edits, so a fix is live as soon as you save the file.
CMD ["sh", "-c", "flask db upgrade && flask seed-db && exec gunicorn --bind 0.0.0.0:5000 --reload --reload-engine poll run:app"]
