# Deployment Guide

## Prerequisites

- Docker and Docker Compose (v2.x+)
- Docker Hub account (or private registry) for image storage
- Domain name with DNS configured to point to your server
- SSL certificate (Let's Encrypt or commercial)
- OpenAI API key
- Upstox API credentials (optional, for live market data)
- At least 4GB RAM server (8GB+ recommended)

## Environment Setup

### Production .env

```bash
# Copy the example and edit for production
cp .env.example .env
```

Critical production settings:

```ini
APP_NAME=TradingCopilot
DEBUG=false
SECRET_KEY=<generate with: openssl rand -hex 32>
DATABASE_URL=postgresql+asyncpg://postgres:<strong-password>@postgres:5432/trading_copilot
REDIS_URL=redis://redis:6379/0
OPENAI_API_KEY=sk-<your-production-key>
CORS_ORIGINS=["https://tradingcopilot.example.com"]
```

Generate a secure secret key:

```bash
openssl rand -hex 32
```

## Docker Deployment

### Build and Deploy (Production Stack)

```bash
# Build and start all services
docker compose -f docker-compose.prod.yml up -d --build

# Verify all services are healthy
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f
```

### Production Stack Services

| Service | Container | Purpose |
|---------|-----------|---------|
| `postgres` | `trading-postgres` | PostgreSQL 16 + pgvector |
| `redis` | `trading-redis` | Cache and session store |
| `backend` | `trading-backend` | FastAPI application (×2 replicas) |
| `frontend` | `trading-frontend` | Next.js application |
| `nginx` | `trading-nginx` | Reverse proxy, SSL, rate limiting |

### Build Images Manually

```bash
# Backend
docker build -t trading-copilot-backend:latest -f docker/Dockerfile.backend ./backend

# Frontend
docker build -t trading-copilot-frontend:latest -f docker/Dockerfile.frontend ./frontend

# Push to registry (if using)
docker tag trading-copilot-backend:latest registry.example.com/trading-copilot-backend:latest
docker push registry.example.com/trading-copilot-backend:latest
```

## Production Configuration

### Nginx

The production stack uses Nginx as a reverse proxy. Key configuration (`docker/nginx.conf`):

- **Rate Limiting:** 30 requests/second with burst of 50
- **WebSocket:** 3600s timeout for persistent connections
- **Static Assets:** 1-year cache for `/_next/static/`
- **Security Headers:** X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy
- **Metrics Endpoint:** Blocked from external access (returns 403)

### Backend Workers

The production compose file sets 2 backend replicas with 4 uvicorn workers each (per container):

```yaml
deploy:
  replicas: 2
  resources:
    limits:
      cpus: "2"
      memory: 1G
```

Total: 8 workers across 2 containers.

### Resource Limits

| Service | CPU | Memory |
|---------|-----|--------|
| PostgreSQL | 2 cores | 2GB |
| Redis | 1 core | 1GB (512MB maxmemory) |
| Backend (×2) | 2 cores each | 1GB each |
| Frontend | 1 core | 512MB |
| Nginx | 0.5 cores | 256MB |

## SSL/TLS Setup

### Option 1: Let's Encrypt (Recommended)

1. Update `docker/nginx.ssl.conf` (referenced in `docker-compose.prod.yml`):

```nginx
server {
    listen 443 ssl http2;
    server_name tradingcopilot.example.com;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # ... proxy config (same as nginx.conf)
}
```

2. Obtain certificates:

```bash
# Install certbot
sudo apt install certbot

# Obtain certificate
sudo certbot certonly --standalone -d tradingcopilot.example.com

# Copy to docker/ssl directory
sudo cp /etc/letsencrypt/live/tradingcopilot.example.com/fullchain.pem ./docker/ssl/
sudo cp /etc/letsencrypt/live/tradingcopilot.example.com/privkey.pem ./docker/ssl/
```

3. Enable SSL config by uncommenting in `docker-compose.prod.yml`:

```yaml
volumes:
  - ./docker/ssl:/etc/nginx/ssl
  - ./docker/nginx.ssl.conf:/etc/nginx/conf.d/default.conf
```

4. Set up auto-renewal:

```bash
# Add to crontab
0 3 * * * certbot renew --quiet && docker compose -f /path/to/docker-compose.prod.yml restart nginx
```

### Option 2: Self-Signed (Testing Only)

```bash
mkdir -p docker/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout docker/ssl/privkey.pem \
  -out docker/ssl/fullchain.pem \
  -subj "/CN=tradingcopilot.example.com"
```

## Scaling

### Horizontal Scaling (Backend)

Increase replica count in `docker-compose.prod.yml`:

```yaml
backend:
  deploy:
    replicas: 4  # Increase from 2
```

### Vertical Scaling

Adjust resource limits in `docker-compose.prod.yml`:

```yaml
backend:
  deploy:
    resources:
      limits:
        cpus: "4"          # Increase CPU
        memory: 2G         # Increase memory
```

### Database Connection Pool

Adjust in `.env`:

```ini
MAX_CONNECTIONS=50  # Default: 20
```

Also update `postgresql.conf` to allow more connections:

```
max_connections = 100
```

## Monitoring Setup

### Start Monitoring Stack

```bash
docker compose -f docker-compose.yml -f monitoring/docker-compose.monitoring.yml up -d
```

### Services

| Service | Port | Credentials |
|---------|------|-------------|
| Prometheus | 9090 | None |
| Grafana | 3001 | admin / admin |
| Postgres Exporter | 9187 | None |
| Redis Exporter | 9121 | None |

### Grafana Dashboard

A pre-configured dashboard is available at `monitoring/grafana/dashboards/trading-copilot.json`. It includes:

- API request rate and latency (p50, p95, p99)
- Active WebSocket connections
- Agent call frequency and duration
- Database connection pool usage
- Redis memory usage and hit rate
- Error rate by endpoint

### Prometheus Metrics

The backend exposes metrics at `/metrics`:

- `http_requests_total` — Request count by method, path, status
- `http_request_duration_seconds` — Request duration histogram
- `websocket_connections_active` — Active WebSocket connections
- `agent_calls_total` — Agent invocation count
- `agent_duration_seconds` — Agent execution duration

## Backup & Recovery

### Database Backup

```bash
# Manual backup
docker exec trading-postgres pg_dump -U postgres trading_copilot > backup_$(date +%Y%m%d_%H%M%S).sql

# Scheduled backup (crontab)
0 2 * * * docker exec trading-postgres pg_dump -U postgres trading_copilot | gzip > /backups/trading_copilot_$(date +\%Y\%m\%d).sql.gz
```

### Database Restore

```bash
# Stop the application
docker compose -f docker-compose.prod.yml stop backend

# Drop and recreate database
docker exec -i trading-postgres psql -U postgres -c "DROP DATABASE IF EXISTS trading_copilot"
docker exec -i trading-postgres psql -U postgres -c "CREATE DATABASE trading_copilot"
docker exec -i trading-postgres psql -U postgres -d trading_copilot -c "CREATE EXTENSION vector; CREATE EXTENSION \"uuid-ossp\"; CREATE EXTENSION pg_trgm;"

# Restore from backup
docker exec -i trading-postgres psql -U postgres -d trading_copilot < backup_20260101_000000.sql

# Restart the application
docker compose -f docker-compose.prod.yml start backend
```

### Redis Backup

Redis AOF is enabled (`--appendonly yes`). Data is persisted to the `redis-data` volume.

```bash
# Manual Redis save
docker exec trading-redis redis-cli SAVE

# Backup the AOF file
docker run --rm -v trading-redis-data:/data -v /backups:/backups alpine cp /data/appendonly.aof /backups/redis_$(date +%Y%m%d).aof
```

### Volume Backup

```bash
# Backup all volumes
docker run --rm -v trading-postgres-data:/source -v /backups:/backups alpine \
  tar czf /backups/postgres_$(date +%Y%m%d).tar.gz -C /source .
```

## Troubleshooting

### Backend Won't Start

```bash
# Check logs
docker compose -f docker-compose.prod.yml logs backend

# Common issues:
# 1. Database not ready - check postgres health
docker compose -f docker-compose.prod.yml logs postgres

# 2. Missing .env variables - verify all required values
grep -v "^#" .env | grep -v "^$"

# 3. Alembic migrations not applied
docker exec trading-backend alembic upgrade head
```

### Database Connection Errors

```bash
# Test database connectivity from backend container
docker exec trading-backend python -c "
import asyncio
from app.core.dependencies import engine
async def test():
    async with engine.connect() as conn:
        result = await conn.execute(text('SELECT 1'))
        print(result.scalar())
asyncio.run(test())
"
```

### Redis Connection Errors

```bash
# Test Redis connectivity
docker exec trading-redis redis-cli ping
# Should respond: PONG

# Check memory usage
docker exec trading-redis redis-cli info memory | grep used_memory_human
```

### High Memory Usage

```bash
# Check per-service memory
docker stats

# Redis: reduce maxmemory in docker-compose.prod.yml
# PostgreSQL: tune shared_buffers in postgresql.conf
```

### Slow Agent Responses

1. Check OpenAI API key has sufficient quota
2. Reduce model size in `.env`: `OPENAI_MODEL=gpt-4o-mini`
3. Check Redis latency: `docker exec trading-redis redis-cli --latency`
4. Increase backend workers: change `--workers 4` in `Dockerfile.backend`

### SSL Certificate Issues

```bash
# Check certificate expiry
openssl x509 -in docker/ssl/fullchain.pem -noout -dates

# Test SSL configuration
docker run --rm -v ./docker/ssl:/ssl nginx:1.26-alpine nginx -t
```
