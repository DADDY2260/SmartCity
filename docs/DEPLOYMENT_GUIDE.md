# 🚀 CNM System Deployment Guide

## Prerequisites

- Python 3.8+ installed
- Virtual environment setup
- All dependencies installed
- API keys configured (Google Maps, OpenWeather, NASA, etc.)
- Database configured (if using)

---

## 🏗️ Production Deployment

### Step 1: Environment Setup

1. **Copy environment file**:
   ```bash
   cp env.example .env
   ```

2. **Configure environment variables**:
   ```env
   # API Keys
   OPENWEATHER_API_KEY=your_key_here
   GOOGLE_MAPS_API_KEY=your_key_here
   NASA_API_KEY=your_key_here
   
   # Server Configuration
   HOST=0.0.0.0
   PORT=8000
   
   # Database (if using)
   DATABASE_URL=postgresql://user:pass@localhost/cnm
   
   # Redis (optional)
   REDIS_URL=redis://localhost:6379
   ```

### Step 2: Install Dependencies

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1  # Windows
# or
source venv/bin/activate     # Linux/Mac

# Install requirements
pip install -r requirements.txt
pip install -r requirements_realtime.txt
```

### Step 3: Start the Server

#### Development Mode
```bash
cd enhanced_interface
python main.py
```

#### Production Mode (using uvicorn)
```bash
cd enhanced_interface
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Using Docker
```bash
# Build image
docker build -t cnm-system .

# Run container
docker run -p 8000:8000 --env-file .env cnm-system
```

---

## 🌐 Reverse Proxy Setup (Nginx)

### Nginx Configuration

Create `/etc/nginx/sites-available/cnm`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ws {
        proxy_pass http://127.0.0.1:8765;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

Enable the site:
```bash
sudo ln -s /etc/nginx/sites-available/cnm /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 🔒 SSL/HTTPS Setup (Let's Encrypt)

### Install Certbot

```bash
sudo apt-get update
sudo apt-get install certbot python3-certbot-nginx
```

### Obtain SSL Certificate

```bash
sudo certbot --nginx -d your-domain.com
```

---

## 🔄 Process Management (Systemd)

### Create Service File

Create `/etc/systemd/system/cnm.service`:

```ini
[Unit]
Description=CNM Infrastructure Monitoring System
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/CNM/enhanced_interface
Environment="PATH=/path/to/CNM/venv/bin"
ExecStart=/path/to/CNM/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

### Enable and Start Service

```bash
sudo systemctl daemon-reload
sudo systemctl enable cnm
sudo systemctl start cnm
sudo systemctl status cnm
```

---

## 📊 Monitoring

### Log Files

- Application logs: `logs/` directory
- System logs: `/var/log/cnm/`
- Access logs: Configure in uvicorn/nginx

### Health Check

Monitor system health:
```bash
curl http://localhost:8000/health
```

### Process Monitoring

Use `pm2` or `supervisor` for advanced process management:

```bash
# Install PM2
npm install -g pm2

# Start application
pm2 start enhanced_interface/main.py --interpreter python

# Monitor
pm2 status
pm2 logs
```

---

## 🔐 Security Best Practices

### 1. API Key Security

- Store API keys in `.env` file (never commit to git)
- Use environment-specific keys
- Rotate keys regularly
- Restrict API key usage in provider dashboards

### 2. Firewall Configuration

```bash
# Allow only necessary ports
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 3. Database Security

- Use strong database passwords
- Enable SSL for database connections
- Regular database backups
- Limit database user permissions

### 4. Application Security

- Enable CORS restrictions
- Implement rate limiting
- Add authentication/authorization
- Regular security updates

---

## 🗄️ Database Setup

### PostgreSQL Setup

```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# Create database
sudo -u postgres psql
CREATE DATABASE cnm;
CREATE USER cnm_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE cnm TO cnm_user;
\q
```

### Database Migrations

```bash
# Run migrations (if using Alembic)
alembic upgrade head
```

---

## 🔄 Backup Strategy

### Automated Backups

Create backup script `/usr/local/bin/backup-cnm.sh`:

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/cnm"
mkdir -p $BACKUP_DIR

# Database backup
pg_dump cnm > $BACKUP_DIR/db_$DATE.sql

# Application data backup
tar -czf $BACKUP_DIR/data_$DATE.tar.gz /path/to/CNM/data

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete
```

Add to crontab:
```bash
0 2 * * * /usr/local/bin/backup-cnm.sh
```

---

## 📈 Performance Optimization

### 1. Worker Processes

Adjust workers based on CPU cores:
```bash
uvicorn main:app --workers 4  # 4 workers for 4-core server
```

### 2. Caching

Enable Redis caching:
```bash
# Install Redis
sudo apt-get install redis-server

# Configure in .env
REDIS_URL=redis://localhost:6379
```

### 3. Static Files

Serve static files via Nginx:
```nginx
location /static {
    alias /path/to/CNM/static;
    expires 30d;
}
```

---

## 🧪 Testing Production Setup

### Health Checks

```bash
# System health
curl http://localhost:8000/health

# API endpoints
curl http://localhost:8000/api/v1/status

# WebSocket connection
wscat -c ws://localhost:8765
```

### Load Testing

```bash
# Run load tests
python tools/load_smoke.py
```

---

## 🐳 Docker Deployment

### Docker Compose

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: always

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - app
```

Run:
```bash
docker-compose -f docker-compose.prod.yml up -d
```

---

## 📞 Troubleshooting

### Common Issues

1. **Port Already in Use**: Change port in `.env` or kill process using port 8000
2. **API Key Errors**: Verify keys in `.env` and provider dashboards
3. **Database Connection**: Check database credentials and connectivity
4. **WebSocket Issues**: Verify port 8765 is open and accessible

### Logs

Check logs for errors:
```bash
# Application logs
tail -f logs/app.log

# System logs
journalctl -u cnm -f

# Docker logs
docker-compose logs -f
```

---

**Last Updated**: November 2025
**Version**: 3.0.0

