# 🚀 EC2 Deployment Guide

This guide covers deploying the Shared Thread Platform to AWS EC2.

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI installed and configured
- SSH key pair created in AWS
- Domain name (optional, for HTTPS)

---

## Part 1: EC2 Instance Setup

### 1.1 Launch EC2 Instance

1. Go to AWS Console → EC2 → Launch Instance

2. **Choose AMI**: Ubuntu Server 22.04 LTS (HVM)

3. **Instance Type**: 
   - Development: `t3.medium` (2 vCPU, 4GB RAM)
   - Production: `t3.large` or `t3.xlarge`

4. **Network Settings**:
   - VPC: Select your VPC
   - Subnet: Select public subnet
   - Auto-assign Public IP: Enable

5. **Security Group** - Create new with rules:
   ```
   Type        | Port  | Source
   SSH         | 22    | Your IP (or 0.0.0.0/0 for testing)
   HTTP        | 80    | 0.0.0.0/0
   HTTPS       | 443   | 0.0.0.0/0
   Custom TCP  | 8000  | 0.0.0.0/0 (Backend API)
   Custom TCP  | 3000  | 0.0.0.0/0 (Frontend)
   ```

6. **Storage**: 30GB gp3 (minimum)

7. **Key Pair**: Select or create new

8. **Launch Instance**

### 1.2 Connect to Instance

```bash
# Connect via SSH
ssh -i "your-key.pem" ubuntu@<your-ec2-public-ip>
```

### 1.3 Initial Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install essential tools
sudo apt install -y git curl wget htop

# Set timezone
sudo timedatectl set-timezone UTC
```

---

## Part 2: Install Docker

### 2.1 Install Docker Engine

```bash
# Install prerequisites
sudo apt install -y apt-transport-https ca-certificates curl software-properties-common

# Add Docker's official GPG key
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# Set up repository
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Add user to docker group
sudo usermod -aG docker $USER

# Apply group changes (re-login required)
newgrp docker
```

### 2.2 Verify Installation

```bash
docker --version
docker compose version
```

---

## Part 3: Deploy Application

### 3.1 Clone Repository

```bash
# Create app directory
sudo mkdir -p /opt/shared-thread
sudo chown $USER:$USER /opt/shared-thread
cd /opt/shared-thread

# Clone repo
git clone <your-repo-url> .
```

### 3.2 Configure Environment

```bash
# Create production environment file
cat > .env << 'EOF'
# ======================
# PRODUCTION ENVIRONMENT
# ======================

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<STRONG_PASSWORD_HERE>
POSTGRES_DB=shared_thread
DATABASE_URL=postgresql://postgres:<STRONG_PASSWORD_HERE>@db:5432/shared_thread

# Redis
REDIS_URL=redis://redis:6379

# OpenAI
OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>

# Security
SECRET_KEY=<GENERATE_32_CHAR_SECRET>
AUTH_ENABLED=true

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Frontend
NEXT_PUBLIC_API_URL=http://<YOUR_EC2_IP_OR_DOMAIN>:8000
NEXT_PUBLIC_WS_URL=ws://<YOUR_EC2_IP_OR_DOMAIN>:8000
EOF

# Generate a secret key
openssl rand -hex 32
```

### 3.3 Production Docker Compose

Create `docker-compose.prod.yml`:

```bash
cat > docker-compose.prod.yml << 'EOF'
version: '3.8'

services:
  # PostgreSQL Database with pgvector
  db:
    image: pgvector/pgvector:pg16
    container_name: shared-thread-db
    restart: always
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: shared-thread-redis
    restart: always
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Backend API
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: shared-thread-backend
    restart: always
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: ${REDIS_URL}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      SECRET_KEY: ${SECRET_KEY}
      AUTH_ENABLED: ${AUTH_ENABLED}
      HOST: "0.0.0.0"
      PORT: "8000"
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  # Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_API_URL: ${NEXT_PUBLIC_API_URL}
        NEXT_PUBLIC_WS_URL: ${NEXT_PUBLIC_WS_URL}
    container_name: shared-thread-frontend
    restart: always
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
EOF
```

### 3.4 Build and Start Services

```bash
# Build all containers
docker compose -f docker-compose.prod.yml build

# Start services
docker compose -f docker-compose.prod.yml up -d

# Check status
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f
```

### 3.5 Run Database Migrations

```bash
# Run migrations
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

---

## Part 4: Nginx Reverse Proxy (Optional but Recommended)

### 4.1 Install Nginx

```bash
sudo apt install -y nginx
```

### 4.2 Configure Nginx

```bash
sudo cat > /etc/nginx/sites-available/shared-thread << 'EOF'
server {
    listen 80;
    server_name _;  # Replace with your domain

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }

    # WebSocket
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
EOF

# Enable site
sudo ln -s /etc/nginx/sites-available/shared-thread /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default

# Test config
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

---

## Part 5: SSL/HTTPS with Let's Encrypt (Optional)

### 5.1 Install Certbot

```bash
sudo apt install -y certbot python3-certbot-nginx
```

### 5.2 Obtain SSL Certificate

```bash
# Replace with your domain
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### 5.3 Auto-Renewal

```bash
# Test renewal
sudo certbot renew --dry-run

# Certbot automatically adds cron job for renewal
```

---

## Part 6: Monitoring & Maintenance

### 6.1 View Logs

```bash
# All services
docker compose -f docker-compose.prod.yml logs -f

# Specific service
docker compose -f docker-compose.prod.yml logs -f backend

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### 6.2 Restart Services

```bash
# Restart all
docker compose -f docker-compose.prod.yml restart

# Restart specific service
docker compose -f docker-compose.prod.yml restart backend
```

### 6.3 Update Application

```bash
cd /opt/shared-thread

# Pull latest code
git pull origin main

# Rebuild and restart
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d

# Run any new migrations
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

### 6.4 Database Backup

```bash
# Create backup script
cat > /opt/shared-thread/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/shared-thread/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup PostgreSQL
docker compose -f /opt/shared-thread/docker-compose.prod.yml exec -T db pg_dump -U postgres shared_thread > $BACKUP_DIR/db_$TIMESTAMP.sql

# Keep only last 7 days of backups
find $BACKUP_DIR -type f -mtime +7 -delete

echo "Backup completed: $BACKUP_DIR/db_$TIMESTAMP.sql"
EOF

chmod +x /opt/shared-thread/backup.sh

# Add to cron (daily at 2 AM)
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/shared-thread/backup.sh") | crontab -
```

### 6.5 Health Check Script

```bash
cat > /opt/shared-thread/healthcheck.sh << 'EOF'
#!/bin/bash

# Check backend
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend: OK"
else
    echo "❌ Backend: FAILED"
    docker compose -f /opt/shared-thread/docker-compose.prod.yml restart backend
fi

# Check frontend
if curl -s http://localhost:3000 > /dev/null; then
    echo "✅ Frontend: OK"
else
    echo "❌ Frontend: FAILED"
    docker compose -f /opt/shared-thread/docker-compose.prod.yml restart frontend
fi

# Check database
if docker compose -f /opt/shared-thread/docker-compose.prod.yml exec -T db pg_isready -U postgres > /dev/null; then
    echo "✅ Database: OK"
else
    echo "❌ Database: FAILED"
fi

# Check Redis
if docker compose -f /opt/shared-thread/docker-compose.prod.yml exec -T redis redis-cli ping > /dev/null; then
    echo "✅ Redis: OK"
else
    echo "❌ Redis: FAILED"
fi
EOF

chmod +x /opt/shared-thread/healthcheck.sh
```

---

## Part 7: Security Hardening

### 7.1 Firewall (UFW)

```bash
# Enable UFW
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH (important!)
sudo ufw allow 22/tcp

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable firewall
sudo ufw enable
```

### 7.2 Fail2ban (SSH Protection)

```bash
sudo apt install -y fail2ban

sudo cat > /etc/fail2ban/jail.local << 'EOF'
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 5
bantime = 3600
EOF

sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

### 7.3 Automatic Security Updates

```bash
sudo apt install -y unattended-upgrades

sudo dpkg-reconfigure -plow unattended-upgrades
```

---

## Troubleshooting

### Container won't start

```bash
# Check logs
docker compose -f docker-compose.prod.yml logs <service_name>

# Check container status
docker ps -a

# Inspect container
docker inspect <container_name>
```

### Database connection issues

```bash
# Check database is running
docker compose -f docker-compose.prod.yml exec db pg_isready -U postgres

# Access database shell
docker compose -f docker-compose.prod.yml exec db psql -U postgres -d shared_thread
```

### Out of disk space

```bash
# Check disk usage
df -h

# Clean Docker resources
docker system prune -a

# Remove old backups
find /opt/shared-thread/backups -type f -mtime +3 -delete
```

### High memory usage

```bash
# Check memory
free -h

# Check container stats
docker stats

# Restart services
docker compose -f docker-compose.prod.yml restart
```

---

## Quick Reference Commands

```bash
# Start all services
docker compose -f docker-compose.prod.yml up -d

# Stop all services
docker compose -f docker-compose.prod.yml down

# View logs
docker compose -f docker-compose.prod.yml logs -f

# Restart specific service
docker compose -f docker-compose.prod.yml restart backend

# Run migrations
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head

# Access database
docker compose -f docker-compose.prod.yml exec db psql -U postgres -d shared_thread

# Backup database
docker compose -f docker-compose.prod.yml exec db pg_dump -U postgres shared_thread > backup.sql
```

---

## Support

For issues or questions:
1. Check application logs
2. Review this guide
3. Open an issue on GitHub
