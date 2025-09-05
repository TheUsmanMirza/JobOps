# JobOps Docker Deployment Guide

This guide covers how to containerize and deploy the JobOps Django application using Docker and Docker Compose.

## 🐳 Docker Setup

### Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- Git

### Quick Start (Development)

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd JobOps
   ```

2. **Create environment file**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Start the application**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - API: http://localhost:8000/api/
   - Admin: http://localhost:8000/admin/
   - API Docs: http://localhost:8000/api/schema/

### Production Deployment

1. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with production values
   ```

2. **Deploy using the script**
   ```bash
   ./scripts/deploy.sh
   ```

   Or manually:
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

## 🏗️ Architecture

The application consists of the following services:

- **web**: Django application server (Gunicorn)
- **db**: PostgreSQL database
- **redis**: Redis for Celery broker
- **celery**: Background task worker
- **celery-beat**: Scheduled task scheduler

## 📁 File Structure

```
JobOps/
├── Dockerfile                 # Main application container
├── docker-compose.yml         # Development environment
├── docker-compose.prod.yml    # Production environment
├── .dockerignore              # Files to exclude from Docker build
├── env.example                # Environment variables template
├── scripts/
│   └── deploy.sh             # Deployment script
└── .github/workflows/
    └── ci-cd.yml             # GitHub Actions CI/CD pipeline
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DEBUG` | Django debug mode | `True` |
| `SECRET_KEY` | Django secret key | Required |
| `DB_NAME` | Database name | `jobops` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | `postgres` |
| `DB_HOST` | Database host | `localhost` |
| `DB_PORT` | Database port | `5432` |
| `CELERY_BROKER_URL` | Redis URL for Celery | `redis://localhost:6379/0` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | CORS allowed origins | `http://localhost:3000` |

### Docker Compose Files

- **docker-compose.yml**: Development setup with volume mounts
- **docker-compose.prod.yml**: Production setup using pre-built images

## 🚀 CI/CD Pipeline

The GitHub Actions workflow automatically:

1. **Runs Tests**: Unit tests with PostgreSQL and Redis services
2. **Builds Docker Image**: Multi-platform build with caching
3. **Pushes to GHCR**: GitHub Container Registry
4. **Security Scan**: Trivy vulnerability scanning

### Workflow Triggers

- Push to `main` branch: Full CI/CD pipeline
- Push to `develop` branch: Tests only
- Pull requests: Tests only

### Image Tags

Images are tagged with:
- `latest`: Latest main branch
- `main`: Main branch builds
- `develop`: Develop branch builds
- `sha-<commit>`: Specific commit SHA

## 🔒 Security Features

- Non-root user in containers
- Health checks for all services
- Security headers in production
- Vulnerability scanning
- Secrets management via environment variables

## 📊 Monitoring

### Health Checks

All services include health checks:
- **Web**: HTTP endpoint check
- **Database**: PostgreSQL connection check
- **Redis**: Redis ping check

### Logs

View logs with:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
```

## 🛠️ Development

### Local Development

1. **Start services**
   ```bash
   docker-compose up -d
   ```

2. **Run migrations**
   ```bash
   docker-compose exec web python manage.py migrate
   ```

3. **Create superuser**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

4. **Run tests**
   ```bash
   docker-compose exec web pytest
   ```

### Building Images Locally

```bash
# Build development image
docker-compose build

# Build production image
docker build -t jobops:latest .
```

## 🚨 Troubleshooting

### Common Issues

1. **Port conflicts**
   ```bash
   # Check what's using port 8000
   lsof -i :8000
   ```

2. **Database connection issues**
   ```bash
   # Check database logs
   docker-compose logs db
   ```

3. **Permission issues**
   ```bash
   # Fix file permissions
   sudo chown -R $USER:$USER .
   ```

### Useful Commands

```bash
# View running containers
docker-compose ps

# Restart a service
docker-compose restart web

# Execute commands in container
docker-compose exec web python manage.py shell

# View resource usage
docker stats

# Clean up
docker-compose down -v
docker system prune -a
```

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Django Deployment](https://docs.djangoproject.com/en/stable/howto/deployment/)
- [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
