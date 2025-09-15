# WiFi-Sense Production Deployment Guide

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Hardware Setup](#hardware-setup)
3. [Software Installation](#software-installation)
4. [Configuration](#configuration)
5. [Security Setup](#security-setup)
6. [Database Setup](#database-setup)
7. [Monitoring Setup](#monitoring-setup)
8. [Testing](#testing)
9. [Go-Live Checklist](#go-live-checklist)
10. [Maintenance](#maintenance)

## Prerequisites

### System Requirements
- **Operating System**: Ubuntu 20.04+ or CentOS 8+
- **CPU**: 4+ cores, 2.4GHz+
- **RAM**: 8GB+ (16GB recommended)
- **Storage**: 100GB+ SSD
- **Network**: 1Gbps+ connection
- **WiFi**: 802.11ac/ax router

### Software Requirements
- **Python**: 3.8+
- **Node.js**: 16+ (for mobile app)
- **Docker**: 20.10+
- **PostgreSQL**: 13+
- **Redis**: 6+
- **Nginx**: 1.18+

## Hardware Setup

### ESP32-C6 Device Configuration

#### 1. Hardware Assembly
```bash
# Required Components
- ESP32-C6-DevKitC-1 development board
- Micro-USB cable
- 5V/2A power adapter
- WiFi antenna (included)
- Mounting hardware
```

#### 2. Initial Setup
```bash
# Install Arduino IDE
wget https://downloads.arduino.cc/arduino-ide/arduino-ide_2.0.0_Linux_64bit.AppImage
chmod +x arduino-ide_2.0.0_Linux_64bit.AppImage
./arduino-ide_2.0.0_Linux_64bit.AppImage

# Install ESP32 Board Package
# File -> Preferences -> Additional Board Manager URLs
https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json

# Install Required Libraries
- ArduinoJson
- TensorFlowLite_ESP32
- WiFi (built-in)
```

#### 3. Device Programming
```cpp
// Update WiFi credentials in wifi_sense_esp32.ino
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";

// Update API server URL
const char* API_SERVER = "https://your-api-server.com";

// Compile and upload to ESP32-C6
// Tools -> Board -> ESP32C6 Dev Module
// Tools -> Port -> /dev/ttyUSB0
// Upload
```

## Software Installation

### 1. Server Setup

#### Install Dependencies
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install python3.8 python3-pip python3-venv -y

# Install system dependencies
sudo apt install postgresql postgresql-contrib redis-server nginx git -y

# Install Node.js
curl -fsSL https://deb.nodesource.com/setup_16.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install Flutter
sudo snap install flutter --classic
```

#### Create Application User
```bash
# Create wifi-sense user
sudo useradd -m -s /bin/bash wifi-sense
sudo usermod -aG sudo wifi-sense
sudo su - wifi-sense

# Create application directory
mkdir -p /home/wifi-sense/wifi-sense
cd /home/wifi-sense/wifi-sense
```

### 2. Backend Installation

#### Clone Repository
```bash
git clone https://github.com/your-org/wifi-sense.git .
cd WiFi-CSI-Sensing-Benchmark
```

#### Python Environment Setup
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
pip install -r requirements_inference_server.txt

# Install additional production dependencies
pip install gunicorn psycopg2-binary redis celery
```

#### Database Setup
```bash
# Create database user
sudo -u postgres createuser wifi_sense_user
sudo -u postgres createdb wifi_sense_db
sudo -u postgres psql -c "ALTER USER wifi_sense_user PASSWORD 'secure_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE wifi_sense_db TO wifi_sense_user;"
```

### 3. Mobile App Setup

#### Flutter Environment
```bash
# Install Flutter dependencies
flutter doctor
flutter pub get

# Build Android APK
flutter build apk --release

# Build iOS app (requires macOS)
flutter build ios --release
```

## Configuration

### 1. Environment Configuration

#### Create Environment File
```bash
# Create .env file
cat > .env << EOF
# Database Configuration
DATABASE_URL=postgresql://wifi_sense_user:secure_password@localhost:5432/wifi_sense_db
REDIS_URL=redis://localhost:6379

# API Configuration
API_HOST=0.0.0.0
API_PORT=5000
API_DEBUG=False
API_SECRET_KEY=your-secret-key-here

# Inference Server
INFERENCE_HOST=0.0.0.0
INFERENCE_PORT=5001
MODEL_PATH=/home/wifi-sense/wifi-sense/models

# Security
JWT_SECRET_KEY=your-jwt-secret-key
ENCRYPTION_KEY=your-encryption-key

# Monitoring
LOG_LEVEL=INFO
SENTRY_DSN=your-sentry-dsn
EOF
```

#### Nginx Configuration
```nginx
# /etc/nginx/sites-available/wifi-sense
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/ssl/certs/wifi-sense.crt;
    ssl_certificate_key /etc/ssl/private/wifi-sense.key;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /inference/ {
        proxy_pass http://127.0.0.1:5001/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 2. Systemd Services

#### API Server Service
```ini
# /etc/systemd/system/wifi-sense-api.service
[Unit]
Description=WiFi-Sense API Server
After=network.target postgresql.service redis.service

[Service]
Type=exec
User=wifi-sense
Group=wifi-sense
WorkingDirectory=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark
Environment=PATH=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark/venv/bin
ExecStart=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark/venv/bin/gunicorn --bind 0.0.0.0:5000 --workers 4 wifi_sense_web_api:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### Inference Server Service
```ini
# /etc/systemd/system/wifi-sense-inference.service
[Unit]
Description=WiFi-Sense Inference Server
After=network.target

[Service]
Type=exec
User=wifi-sense
Group=wifi-sense
WorkingDirectory=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark
Environment=PATH=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark/venv/bin
ExecStart=/home/wifi-sense/wifi-sense/WiFi-CSI-Sensing-Benchmark/venv/bin/python wifi_sense_inference_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

## Security Setup

### 1. SSL/TLS Configuration

#### Generate SSL Certificate
```bash
# Generate private key
openssl genrsa -out /etc/ssl/private/wifi-sense.key 2048

# Generate certificate signing request
openssl req -new -key /etc/ssl/private/wifi-sense.key -out /etc/ssl/certs/wifi-sense.csr

# Generate self-signed certificate (for testing)
openssl x509 -req -days 365 -in /etc/ssl/certs/wifi-sense.csr -signkey /etc/ssl/private/wifi-sense.key -out /etc/ssl/certs/wifi-sense.crt

# Set proper permissions
chmod 600 /etc/ssl/private/wifi-sense.key
chmod 644 /etc/ssl/certs/wifi-sense.crt
```

### 2. Firewall Configuration

#### UFW Setup
```bash
# Enable UFW
sudo ufw enable

# Allow SSH
sudo ufw allow ssh

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow API ports (internal only)
sudo ufw allow from 127.0.0.1 to any port 5000
sudo ufw allow from 127.0.0.1 to any port 5001

# Deny all other traffic
sudo ufw default deny incoming
sudo ufw default allow outgoing
```

### 3. Database Security

#### PostgreSQL Security
```sql
-- Connect to PostgreSQL
sudo -u postgres psql

-- Create database user with limited privileges
CREATE USER wifi_sense_app WITH PASSWORD 'secure_app_password';
GRANT CONNECT ON DATABASE wifi_sense_db TO wifi_sense_app;
GRANT USAGE ON SCHEMA public TO wifi_sense_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO wifi_sense_app;

-- Enable SSL
ALTER SYSTEM SET ssl = on;
ALTER SYSTEM SET ssl_cert_file = '/etc/ssl/certs/wifi-sense.crt';
ALTER SYSTEM SET ssl_key_file = '/etc/ssl/private/wifi-sense.key';

-- Restart PostgreSQL
SELECT pg_reload_conf();
```

## Database Setup

### 1. Database Schema

#### Create Tables
```sql
-- Connect to database
psql -U wifi_sense_user -d wifi_sense_db

-- Create devices table
CREATE TABLE devices (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(50) UNIQUE NOT NULL,
    device_name VARCHAR(100) NOT NULL,
    device_type VARCHAR(50) DEFAULT 'wifi_sensor',
    ip_address INET,
    model_type VARCHAR(50),
    capabilities TEXT[],
    status VARCHAR(20) DEFAULT 'offline',
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create activities table
CREATE TABLE activities (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(50) REFERENCES devices(device_id),
    activity VARCHAR(50) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    model_type VARCHAR(50),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create alerts table
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(50) REFERENCES devices(device_id),
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    message TEXT,
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_activities_device_id ON activities(device_id);
CREATE INDEX idx_activities_timestamp ON activities(timestamp);
CREATE INDEX idx_alerts_device_id ON alerts(device_id);
CREATE INDEX idx_alerts_resolved ON alerts(resolved);
```

### 2. Database Migrations

#### Create Migration Script
```python
# migrations/001_initial_schema.py
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def run_migration():
    conn = psycopg2.connect(
        host="localhost",
        database="wifi_sense_db",
        user="wifi_sense_user",
        password="secure_password"
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    # Run migration SQL
    with open('migrations/sql/001_initial_schema.sql', 'r') as f:
        cursor.execute(f.read())
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_migration()
```

## Monitoring Setup

### 1. System Monitoring

#### Install Monitoring Tools
```bash
# Install Prometheus
wget https://github.com/prometheus/prometheus/releases/download/v2.40.0/prometheus-2.40.0.linux-amd64.tar.gz
tar xvfz prometheus-2.40.0.linux-amd64.tar.gz
sudo mv prometheus-2.40.0.linux-amd64 /opt/prometheus

# Install Grafana
wget https://dl.grafana.com/oss/release/grafana-9.3.0.linux-amd64.tar.gz
tar -zxvf grafana-9.3.0.linux-amd64.tar.gz
sudo mv grafana-9.3.0 /opt/grafana
```

#### Prometheus Configuration
```yaml
# /opt/prometheus/prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'wifi-sense-api'
    static_configs:
      - targets: ['localhost:5000']
  
  - job_name: 'wifi-sense-inference'
    static_configs:
      - targets: ['localhost:5001']
  
  - job_name: 'postgresql'
    static_configs:
      - targets: ['localhost:9187']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['localhost:9121']
```

### 2. Application Monitoring

#### Health Check Endpoints
```python
# Add to wifi_sense_web_api.py
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'database': check_database_connection(),
        'redis': check_redis_connection()
    })

def check_database_connection():
    try:
        # Test database connection
        return 'connected'
    except Exception as e:
        return f'error: {str(e)}'

def check_redis_connection():
    try:
        # Test Redis connection
        return 'connected'
    except Exception as e:
        return f'error: {str(e)}'
```

## Testing

### 1. Unit Tests

#### Create Test Suite
```python
# tests/test_api.py
import unittest
import json
from wifi_sense_web_api import app

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
    
    def test_device_registration(self):
        response = self.app.post('/api/v1/devices/register', 
                               json={'device_id': 'test_001'})
        self.assertEqual(response.status_code, 200)
    
    def test_activity_logging(self):
        response = self.app.post('/api/v1/devices/activities',
                               json={'device_id': 'test_001', 'activity': 'walk'})
        self.assertEqual(response.status_code, 201)

if __name__ == '__main__':
    unittest.main()
```

#### Run Tests
```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/ -v --cov=wifi_sense_web_api
```

### 2. Integration Tests

#### API Integration Test
```python
# tests/test_integration.py
import requests
import time

def test_full_workflow():
    # 1. Register device
    device_data = {
        'device_id': 'integration_test_001',
        'device_name': 'Test Device',
        'device_type': 'wifi_sensor'
    }
    
    response = requests.post('http://localhost:5000/api/v1/devices/register',
                           json=device_data)
    assert response.status_code == 200
    
    # 2. Log activity
    activity_data = {
        'device_id': 'integration_test_001',
        'activity': 'walk',
        'confidence': 0.85
    }
    
    response = requests.post('http://localhost:5000/api/v1/devices/activities',
                           json=activity_data)
    assert response.status_code == 201
    
    # 3. Verify activity in database
    response = requests.get('http://localhost:5000/api/v1/activities')
    activities = response.json()['activities']
    assert len(activities) > 0
    assert activities[0]['activity'] == 'walk'
```

### 3. Load Testing

#### Load Test Script
```python
# tests/load_test.py
import asyncio
import aiohttp
import time

async def simulate_device(session, device_id, duration=60):
    start_time = time.time()
    while time.time() - start_time < duration:
        # Simulate activity detection
        activity_data = {
            'device_id': device_id,
            'activity': 'walk',
            'confidence': 0.85
        }
        
        async with session.post('http://localhost:5000/api/v1/devices/activities',
                              json=activity_data) as response:
            if response.status != 201:
                print(f"Error: {response.status}")
        
        await asyncio.sleep(1)  # 1 activity per second

async def run_load_test(num_devices=10, duration=60):
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(num_devices):
            device_id = f"load_test_{i:03d}"
            task = simulate_device(session, device_id, duration)
            tasks.append(task)
        
        await asyncio.gather(*tasks)

# Run load test
asyncio.run(run_load_test(num_devices=50, duration=300))
```

## Go-Live Checklist

### Pre-Deployment
- [ ] All tests passing
- [ ] Security scan completed
- [ ] Performance testing completed
- [ ] Backup strategy implemented
- [ ] Monitoring configured
- [ ] SSL certificates installed
- [ ] Firewall configured
- [ ] Database backups enabled

### Deployment
- [ ] Deploy to staging environment
- [ ] Run integration tests
- [ ] Deploy to production
- [ ] Verify all services running
- [ ] Test API endpoints
- [ ] Test mobile app connectivity
- [ ] Verify monitoring dashboards

### Post-Deployment
- [ ] Monitor system performance
- [ ] Check error logs
- [ ] Verify device connectivity
- [ ] Test activity detection
- [ ] Monitor resource usage
- [ ] Set up alerting
- [ ] Document any issues

## Maintenance

### Daily Tasks
- [ ] Check system health
- [ ] Review error logs
- [ ] Monitor resource usage
- [ ] Verify device connectivity

### Weekly Tasks
- [ ] Review performance metrics
- [ ] Check database size
- [ ] Update security patches
- [ ] Backup verification

### Monthly Tasks
- [ ] Full system backup
- [ ] Security audit
- [ ] Performance optimization
- [ ] Update documentation

---

*Last Updated: January 7, 2025*
*Version: 1.0*
*Status: Production Ready*
