
# EC2 Security Group

## Inbound rules

| Type | Port | Source |
|---|---:|---|
| SSH | 22 | My IP only |
| Custom TCP | 8000 | My IP for restricted testing, or public users if required |

## Never expose these ports publicly

- PostgreSQL: 5432
- Qdrant HTTP: 6333
- Qdrant gRPC: 6334
- Redis: 6379
- Internal FastAPI: 8000 inside Docker network

Only Nginx should publish the public application port.

## Production recommendations

1. Use strong database credentials.
2. Store secrets only in the server's .env file.
3. Never push .env to GitHub.
4. Restrict SSH to your IP address.
5. Use HTTPS with a domain and Let's Encrypt for public production use.
6. Use an appropriate EC2 instance size for embedding model downloads and memory usage.