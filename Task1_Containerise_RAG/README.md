
# Task 1 - Containerise the RAG System

## Project
Employee Handbook RAG Assistant.

## Architecture
- FastAPI: REST API
- PostgreSQL: user authentication database
- Qdrant: vector database
- FastEmbed: text embeddings
- Redis: Celery message broker
- Celery: background worker
- Nginx: reverse proxy
- Docker Compose: service orchestration

## Sample Data
1. Attendance Policy
2. Leave Policy
3. Work From Home Policy
4. Salary Policy
5. Performance Review

## Authentication
POST /auth/login

## RAG Endpoint
POST /ask

## Health Endpoint
GET /health

## Run Locally

1. Copy .env.example to .env.
2. Update the passwords.
3. Run:

docker compose up -d --build

4. Check containers:

docker compose ps

5. Check health:

http://localhost:8000/health

6. Run five test questions:

python tests/test_rag.py

## Expected Services
- API
- PostgreSQL
- Qdrant
- Redis
- Celery worker
- Nginx

## Test Evidence
Five question results are stored in:

outputs/five_question_results.json

Save a screenshot of the successful test output in outputs.

## Security
- Non-root application containers.
- JWT authentication.
- Environment-based secrets.
- Database and Qdrant ports are not published publicly.
- Redis port is not published publicly.
- Nginx is the public entry point.

## Branch
feature/production