# Docker Deployment Guide

This guide provides comprehensive instructions for deploying the Blockchain Vulnerability Analyzer using Docker.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start](#quick-start)
3. [Configuration](#configuration)
4. [Service Modes](#service-modes)
5. [Volume Management](#volume-management)
6. [Troubleshooting](#troubleshooting)
7. [Performance Tuning](#performance-tuning)
8. [Security Considerations](#security-considerations)

## Prerequisites

### System Requirements

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher
- **System Memory**: Minimum 4GB RAM (8GB recommended)
- **Disk Space**: Minimum 10GB free space
- **CPU**: 2+ cores recommended

### Installation Verification

```bash
# Check Docker version
docker --version

# Check Docker Compose version
docker compose version

# Verify Docker is running
docker ps
```

## Quick Start

### 1. Automated Setup

```bash
# Clone repository
git clone <repository-url>
cd blockchain-mcp

# Run automated setup
./setup.sh

# Or use make
make setup
```

### 2. Manual Setup

```bash
# Create environment file
cp .env.example .env
# Edit .env to add your Google API key

# Create directories
mkdir -p results contracts temp

# Build image
docker build -t blockchain-analyzer:latest .

# Start service
docker-compose --profile mcp up
```

## Configuration

### Environment Variables

The application uses the following environment variables:

```bash
# Required for AI agent
GOOGLE_API_KEY=your-gemini-api-key

# Tool timeouts (seconds)
MYTHRIL_TIMEOUT=300
SLITHER_TIMEOUT=120
ECHIDNA_TIMEOUT=60

# Echidna settings
ECHIDNA_TEST_LIMIT=50000
ECHIDNA_SEQ_LEN=100
ECHIDNA_WORKERS=1

# Server settings
HTTP_HOST=0.0.0.0
HTTP_PORT=8000

# Resource limits
MAX_CONCURRENT_ANALYSES=3
MAX_FILE_SIZE=10485760  # 10MB
```

### Docker Compose Profiles

The application supports multiple deployment profiles:

- `mcp`: MCP server mode
- `http`: HTTP API server mode
- `agent`: AI agent mode
- `debug`: Interactive shell mode

## Service Modes

### MCP Server Mode

Model Context Protocol server for AI assistant integration:

```bash
# Start MCP server
docker-compose --profile mcp up

# Or with make
make run-mcp

# Detached mode
docker-compose --profile mcp up -d
```

**Use case**: Integration with AI assistants and MCP-compatible clients.

### HTTP Server Mode

REST API server on port 8000:

```bash
# Start HTTP server
docker-compose --profile http up

# Access API
curl http://localhost:8000/health

# View API documentation
open http://localhost:8000/docs
```

**Use case**: Web applications, REST API clients, integration testing.

### AI Agent Mode

Intelligent analysis agent with Google Gemini:

```bash
# Start AI agent (requires GOOGLE_API_KEY)
docker-compose --profile agent up

# Interactive mode
docker-compose --profile agent run --rm blockchain-analyzer-agent
```

**Use case**: Automated contract analysis with AI-powered insights.

### Debug Mode

Interactive shell for debugging and manual tool usage:

```bash
# Start debug shell
docker-compose --profile debug up

# Or direct Docker run
docker run -it --rm blockchain-analyzer:latest bash
```

**Use case**: Development, debugging, manual tool execution.

## Volume Management

### Data Persistence

The application uses several mounted volumes:

```yaml
volumes:
  - ./results:/app/results      # Analysis results
  - ./contracts:/app/contracts  # Contract files
  - ./temp:/app/temp           # Temporary files
```

### Volume Operations

```bash
# Create backup of results
tar -czf results-backup.tar.gz results/

# Clean temporary files
docker run --rm -v $(PWD)/temp:/app/temp alpine rm -rf /app/temp/*

# View volume usage
docker system df
```

## Troubleshooting

### Common Issues

#### 1. Tool Not Found Errors

```bash
# Symptom: "myth: command not found"
# Solution: Verify tool installation
docker run --rm blockchain-analyzer:latest /app/healthcheck.sh

# Rebuild image if tools are missing
docker build --no-cache -t blockchain-analyzer:latest .
```

#### 2. Memory Issues

```bash
# Symptom: Container killed due to OOM
# Solution: Increase Docker memory limit
# Add to docker-compose.yml:
services:
  blockchain-analyzer-*:
    deploy:
      resources:
        limits:
          memory: 8G
```

#### 3. Permission Issues

```bash
# Symptom: Permission denied on volume mounts
# Solution: Fix permissions
sudo chown -R $(id -u):$(id -g) results contracts temp

# Or run with user mapping
docker run --user $(id -u):$(id -g) -it blockchain-analyzer:latest
```

#### 4. Network Issues

```bash
# Symptom: Cannot access HTTP server
# Solution: Check port binding
docker ps | grep 8000

# Verify firewall rules
sudo ufw status
```

### Debug Commands

```bash
# Check container logs
docker-compose logs blockchain-analyzer-mcp

# Follow logs in real-time
docker-compose logs -f

# Inspect container
docker inspect blockchain-analyzer-mcp

# Execute commands in running container
docker exec -it blockchain-analyzer-mcp bash

# Check resource usage
docker stats blockchain-analyzer-mcp
```

## Performance Tuning

### Resource Optimization

#### CPU and Memory

```yaml
# docker-compose.yml
services:
  blockchain-analyzer-*:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 8G
        reservations:
          cpus: '1.0'
          memory: 4G
```

#### Tool-Specific Tuning

```bash
# Mythril optimization
MYTHRIL_TIMEOUT=600
MYTHRIL_MAX_DEPTH=12

# Slither optimization
SLITHER_TIMEOUT=180
SLITHER_EXCLUDE_DETECTORS=naming-convention,similar-names

# Echidna optimization
ECHIDNA_TIMEOUT=120
ECHIDNA_TEST_LIMIT=100000
ECHIDNA_WORKERS=2
```

### Caching Strategies

```dockerfile
# Multi-stage build for better caching
# Tools are cached in separate layer
FROM base AS tools
RUN install-tools

FROM tools AS app
COPY . .
```

### Parallel Processing

```bash
# Run multiple analysis in parallel
docker-compose --profile http scale blockchain-analyzer-http=3

# Use multiple Echidna workers
ECHIDNA_WORKERS=4
```

## Security Considerations

### Container Security

```dockerfile
# Run as non-root user
RUN adduser --disabled-password --gecos '' analyzer
USER analyzer

# Use specific base image versions
FROM python:3.11-slim@sha256:specific-hash
```

### Network Security

```yaml
# docker-compose.yml
networks:
  analyzer-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16

services:
  blockchain-analyzer-http:
    networks:
      - analyzer-network
    ports:
      - "127.0.0.1:8000:8000"  # Bind to localhost only
```

### Secrets Management

```bash
# Use Docker secrets for API keys
echo "your-api-key" | docker secret create google_api_key -

# Reference in compose file
services:
  blockchain-analyzer-agent:
    secrets:
      - google_api_key
    environment:
      - GOOGLE_API_KEY_FILE=/run/secrets/google_api_key

secrets:
  google_api_key:
    external: true
```

### File System Security

```bash
# Read-only root filesystem
docker run --read-only -v /app/temp:/app/temp:rw blockchain-analyzer:latest

# Limit capabilities
docker run --cap-drop=ALL --cap-add=CHOWN blockchain-analyzer:latest
```

## Monitoring and Logging

### Health Checks

```yaml
# docker-compose.yml
services:
  blockchain-analyzer-http:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

### Logging Configuration

```yaml
# docker-compose.yml
services:
  blockchain-analyzer-*:
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "3"
```

### Metrics Collection

```bash
# Enable Docker metrics
echo '{"metrics-addr": "127.0.0.1:9323", "experimental": true}' | sudo tee /etc/docker/daemon.json

# Restart Docker
sudo systemctl restart docker

# Collect metrics
curl http://127.0.0.1:9323/metrics
```

## Production Deployment

### Production Compose File

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  blockchain-analyzer-http:
    image: blockchain-analyzer:latest
    restart: always
    environment:
      - LOG_LEVEL=WARNING
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2.0'
          memory: 8G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "3"
```

### Orchestration with Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.prod.yml blockchain-analyzer

# Scale services
docker service scale blockchain-analyzer_blockchain-analyzer-http=5
```

### CI/CD Integration

```yaml
# .github/workflows/docker.yml
name: Docker Build and Push
on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build image
        run: docker build -t blockchain-analyzer:${{ github.sha }} .
      - name: Run tests
        run: docker run --rm blockchain-analyzer:${{ github.sha }} python -m pytest
      - name: Push image
        run: docker push blockchain-analyzer:${{ github.sha }}
```

## Maintenance

### Regular Tasks

```bash
# Update base images
docker pull python:3.11-slim

# Rebuild with latest dependencies
make docker-rebuild

# Clean unused resources
docker system prune -a -f

# Backup important data
tar -czf backup-$(date +%Y%m%d).tar.gz results/
```

### Security Updates

```bash
# Scan for vulnerabilities
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image blockchain-analyzer:latest

# Update dependencies
docker build --no-cache -t blockchain-analyzer:latest .
```

This guide provides comprehensive Docker deployment instructions for all use cases and environments.
