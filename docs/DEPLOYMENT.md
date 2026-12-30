# Deployment Guide

## Production Deployment

### 1. Server Requirements
- Ubuntu 22.04 LTS or similar
- 8GB+ RAM recommended
- 50GB+ storage
- Docker & Docker Compose installed

### 2. Environment Setup

```bash
# Clone repository
git clone <repo-url>
cd AutoML-Platform

# Create production .env
cp backend/.env.example backend/.env
# Edit backend/.env with production values

# Generate secure secret key
openssl rand -hex 32
```

### 3. SSL Certificates

Place SSL certificates in `docker/nginx/ssl/`:
- `cert.pem`
- `key.pem`

Update `docker/nginx/nginx.conf` to enable HTTPS.

### 4. Deploy

```bash
cd docker
docker-compose -f docker-compose.yml up -d

# Check status
docker-compose ps
docker-compose logs -f backend
```

### 5. Database Migration

```bash
docker exec -it automl-backend bash
alembic upgrade head
```

### 6. Monitoring

- Health check: `GET /health`
- API docs: `/api/docs`
- MLflow: `http://your-domain:5000`

### 7. Backup

```bash
# Backup database
docker exec automl-postgres pg_dump -U automl automl > backup.sql

# Backup models and uploads
tar -czf backup.tar.gz uploads/ saved_models/ reports/
```

### 8. Scaling

For high traffic:
- Increase backend workers in Dockerfile
- Add multiple Celery workers
- Use external PostgreSQL and Redis
- Configure NGINX load balancing
