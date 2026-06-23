#!/bin/bash
set -e

echo "Starting Aegis environment..."
docker compose up -d --build

echo "Waiting for database to initialize (15s)..."
sleep 15

echo "Running database migrations..."
docker compose exec flask flask db upgrade

echo "Seeding database with sample data..."
docker compose exec flask flask seed-db

echo "Aegis setup complete! You can now access the app at http://localhost:8080"
