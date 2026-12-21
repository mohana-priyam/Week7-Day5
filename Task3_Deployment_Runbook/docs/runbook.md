RAG Application – Production Deployment Runbook
1. Purpose
This runbook explains how to deploy, verify, monitor and roll back the Employee Handbook RAG application on an Ubuntu AWS EC2 instance.

Application components:

FastAPI

PostgreSQL

Qdrant

Redis

Celery worker

Nginx reverse proxy

2. Prerequisites
Before deployment, ensure the following are available:

AWS account with EC2 access.

Ubuntu 24.04 LTS EC2 instance.

SSH private key (.pem).

Git repository containing Task1_Containerise_RAG.

Docker Engine and Docker Compose plugin.

AWS CLI.

EC2 IAM role with CloudWatch Logs permissions.

Git installed on the server.

3. Environment Variables
Create a production .env file inside Task1_Containerise_RAG.

Required variables:

Variable	Purpose
POSTGRES_DB	PostgreSQL database
POSTGRES_USER	Database username
POSTGRES_PASSWORD	Strong database password
ADMIN_USERNAME	RAG administrator
ADMIN_PASSWORD	Strong administrator password
JWT_SECRET	JWT signing secret, at least 32 characters
Never commit .env to Git.

Generate a JWT secret:

openssl rand -hex 32
Use strong, unique production passwords.

4. Server Setup
Connect to EC2:

ssh -i day5-rag-key.pem ubuntu@PUBLIC_IP
Update Ubuntu:

sudo apt update
sudo apt upgrade -y
Install Git and Docker:

sudo apt install -y git docker.io docker-compose-v2
Start Docker:

sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
Reconnect to SSH so the Docker group membership takes effect.

Verify:

docker --version
docker compose version
git --version
5. Deployment From Git Push to Live URL
Step 1: Push code
On the development machine:

git add .
git commit -m "Prepare RAG production deployment"
git push origin main
Step 2: Clone repository
On EC2:

git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_REPOSITORY
Step 3: Configure production environment
cd Task1_Containerise_RAG
cp .env.example .env
nano .env
Update every required production variable.

Step 4: Start services
docker compose up -d --build
Step 5: Verify services
docker compose ps
docker compose logs --tail=100 api
docker compose logs --tail=100 worker
Step 6: Test live health endpoint
curl -f http://localhost:8000/health
External test:

curl -f http://PUBLIC_IP:8000/health
For a production deployment using Nginx on port 80:

curl -f http://PUBLIC_IP/health
The expected health response includes:

{
  "status": "ok",
  "db": "ok",
  "llm": "ok",
  "vector_store": "ok"
}
Note: The current project uses extractive RAG and does not have a generative LLM connected. The llm health field must not be interpreted as proof of an LLM connection.

6. Smoke Tests
Run the following checks after deployment:

Test	Command	Expected
API health	curl http://PUBLIC_IP/health	HTTP 200
Containers	docker compose ps	Services running
API logs	docker compose logs api	No startup errors
Worker logs	docker compose logs worker	Worker ready
Nginx	curl -I http://PUBLIC_IP/health	HTTP 200
Also authenticate with the administrator account and send one real question to /ask.

Do not expose PostgreSQL, Redis or Qdrant ports publicly.

7. Rollback Procedure
If the new deployment fails:

Identify the last working Git commit.

Stop the current stack if required.

Check out the previous working commit.

Rebuild and restart the stack.

Run health and smoke tests.

Commands:

git log --oneline -5
git checkout PREVIOUS_WORKING_COMMIT
docker compose up -d --build
docker compose ps
curl -f http://localhost:8000/health
Do not use docker compose down -v during rollback. It deletes persistent database and vector-store volumes.

For production, use versioned releases or Git tags so the previous deployment can be identified reliably.

8. CloudWatch Logs
The EC2 instance should have an IAM role with permissions to create log streams and publish log events to the configured CloudWatch log group.

Open AWS Console:

Search for CloudWatch.

Open Logs.

Select Log groups.

Open the configured RAG application log group.

Select the latest log stream.

Review API, worker and Nginx events.

Useful AWS CLI commands:

aws logs describe-log-groups
aws logs describe-log-streams --log-group-name /rag/production
For live application troubleshooting, also use:

docker compose logs -f api
docker compose logs -f worker
docker compose logs -f nginx
9. Troubleshooting
Failure	Likely cause	Resolution
API returns 502	API container is unavailable	Check API logs and restart the API
Health endpoint returns 503	Database or Qdrant unavailable	Check service health and dependencies
Login returns 401	Incorrect credentials or old password hash	Verify credentials and database user
Docker build fails	Network or package installation issue	Check network, Docker logs and dependencies
EC2 URL times out	Security group or firewall issue	Verify inbound HTTP rule and Nginx port
Useful commands:

docker compose ps
docker compose logs --tail=100
docker system df
sudo systemctl status docker
10. Security Checklist
Keep .env out of Git.

Use strong production secrets.

Restrict SSH to the administrator's IP.

Expose only required web ports.

Keep database, Redis and Qdrant private.

Attach an IAM role instead of storing AWS access keys on EC2.

Use HTTPS through a domain and TLS certificate for production.

Back up persistent database and Qdrant data.

11. Peer Testing
Ask another person to follow this runbook without verbal guidance.

Record:

Whether they completed each step.

Which instruction was unclear.

Which command failed.

What information was missing.

What changes were made after their feedback.

The peer feedback template is available in peer_feedback.md.

12. Deployment Completion Criteria
Deployment is considered successful when:

All required containers are running.

PostgreSQL and Qdrant are healthy.

The public health endpoint returns HTTP 200.

Administrator login works.

One real RAG question returns an answer.

CloudWatch logs are available.

Rollback instructions have been reviewed.