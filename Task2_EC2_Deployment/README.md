
# Task 2 - Deploy RAG System to AWS EC2

## Objective
Deploy the Dockerised Employee Handbook RAG application to AWS EC2.

## Requirements
- AWS EC2 Ubuntu instance
- Docker Engine
- Docker Compose plugin
- Git
- Production environment variables

## Deployment Process

1. Launch EC2.
2. Configure security group.
3. Install Docker and Docker Compose.
4. Clone GitHub repository.
5. Create production .env.
6. Build Docker images.
7. Start Docker Compose services.
8. Verify external health endpoint.
9. Authenticate using JWT.
10. Ask one real RAG question.

## Health Test

GET /health

Expected structure:

{
  "status": "ok",
  "db": "ok",
  "llm": "ok",
  "vector_store": "ok"
}

The llm field here indicates that the extractive retrieval engine is available; no external generative LLM is configured.

## Question Test

POST /ask

Example:

{
  "question": "How many casual leave days are available annually?"
}

## Evidence

Save:
- EC2 instance screenshot.
- Docker Compose running screenshot.
- External health response screenshot.
- Real question and answer screenshot.

Store screenshots in outputs/.