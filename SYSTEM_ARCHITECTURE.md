# WiFi-Sense System Architecture

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Component Architecture](#component-architecture)
3. [Data Flow Architecture](#data-flow-architecture)
4. [Network Architecture](#network-architecture)
5. [Security Architecture](#security-architecture)
6. [Deployment Architecture](#deployment-architecture)
7. [Scalability Architecture](#scalability-architecture)
8. [Integration Architecture](#integration-architecture)

## Architecture Overview

WiFi-Sense follows a **distributed microservices architecture** with edge computing capabilities. The system is designed for scalability, reliability, and privacy-preserving human activity recognition.

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        WiFi-Sense Ecosystem                     │
├─────────────────────────────────────────────────────────────────┤
│  Edge Layer (ESP32-C6)    │  Cloud Layer (Servers)            │
│  ┌─────────────────────┐   │  ┌─────────────────────────────┐   │
│  │ • CSI Collection    │   │  │ • Web API Server           │   │
│  │ • Neural Network    │◄──┤  │ • Inference Server         │   │
│  │ • Activity Detection│   │  │ • Database                 │   │
│  │ • Local Processing  │   │  │ • Monitoring               │   │
│  └─────────────────────┘   │  └─────────────────────────────┘   │
│                            │                                    │
│  Mobile Layer (Flutter)    │  Integration Layer                │
│  ┌─────────────────────┐   │  ┌─────────────────────────────┐   │
│  │ • Real-time Dashboard│   │  │ • Smart Home APIs          │   │
│  │ • Device Management │◄──┤  │ • Healthcare Systems        │   │
│  │ • Analytics         │   │  │ • Emergency Services        │   │
│  │ • Alerts            │   │  │ • Third-party Services     │   │
│  └─────────────────────┘   │  └─────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. Edge Computing Layer (ESP32-C6)

#### Hardware Components
```
┌─────────────────────────────────────────┐
│              ESP32-C6 Device            │
├─────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────────┐   │
│  │ WiFi Module │  │ Neural Network  │   │
│  │ (802.11ax)  │  │ Processor       │   │
│  └─────────────┘  └─────────────────┘   │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │ CSI Engine  │  │ Memory (512KB)  │   │
│  └─────────────┘  └─────────────────┘   │
└─────────────────────────────────────────┘
```

#### Software Components
```cpp
// Main Firmware Structure
wifi_sense_esp32.ino
├── WiFi Management
│   ├── Connection handling
│   ├── CSI collection
│   └── Network monitoring
├── Neural Network Engine
│   ├── CNN+GRU model
│   ├── Feature extraction
│   └── Activity classification
├── Data Processing
│   ├── CSI normalization
│   ├── Sliding window
│   └── Confidence scoring
└── Communication
    ├── HTTP client
    ├── WebSocket (planned)
    └── Device registration
```

### 2. Cloud Services Layer

#### Web API Server Architecture
```python
# Flask-based API Server
wifi_sense_web_api.py
├── Device Management
│   ├── Registration
│   ├── Health monitoring
│   └── Configuration
├── Activity Processing
│   ├── Data validation
│   ├── Activity logging
│   └── Alert generation
├── Data Storage
│   ├── SQLite (dev)
│   ├── PostgreSQL (prod)
│   └── Redis (cache)
└── Monitoring
    ├── System health
    ├── Performance metrics
    └── Error tracking
```

#### Inference Server Architecture
```python
# High-Accuracy Inference Server
wifi_sense_inference_server.py
├── Model Management
│   ├── PyTorch models
│   ├── Model loading
│   └── Version control
├── Inference Engine
│   ├── Preprocessing
│   ├── Neural network inference
│   └── Post-processing
├── Performance Optimization
│   ├── GPU acceleration
│   ├── Batch processing
│   └── Caching
└── API Endpoints
    ├── Real-time inference
    ├── Batch processing
    └── Model validation
```

### 3. Mobile Application Layer

#### Flutter App Architecture
```dart
// Mobile App Structure
wifi_sense_mobile_app.dart
├── UI Layer
│   ├── Dashboard
│   ├── Device Management
│   ├── Activity History
│   └── Settings
├── Business Logic
│   ├── State management
│   ├── Data processing
│   └── API communication
├── Data Layer
│   ├── Local storage
│   ├── API clients
│   └── Caching
└── Services
    ├── Push notifications
    ├── Background sync
    └── Offline mode
```

## Data Flow Architecture

### 1. Real-time Activity Detection Flow

```mermaid
graph TD
    A[WiFi Packets] --> B[CSI Extraction]
    B --> C[Amplitude Calculation]
    C --> D[Normalization]
    D --> E[CNN Feature Extraction]
    E --> F[GRU Temporal Processing]
    F --> G[Activity Classification]
    G --> H{Confidence > Threshold?}
    H -->|Yes| I[Activity Detection]
    H -->|No| J[Continue Monitoring]
    I --> K[Send to API Server]
    K --> L[Update Mobile App]
    L --> M[Generate Alerts]
```

### 2. Data Processing Pipeline

#### CSI Data Processing
```python
# Data Processing Stages
def process_csi_data(raw_csi):
    # Stage 1: Raw CSI Extraction
    csi_amplitude = extract_amplitude(raw_csi)
    
    # Stage 2: Normalization
    normalized = normalize_csi(csi_amplitude)
    
    # Stage 3: Feature Extraction
    features = cnn_feature_extraction(normalized)
    
    # Stage 4: Temporal Processing
    hidden_state = gru_processing(features)
    
    # Stage 5: Classification
    probabilities = classification(hidden_state)
    
    return probabilities
```

#### Activity Detection Pipeline
```python
# Activity Detection Flow
def detect_activity(csi_data):
    # 1. Preprocessing
    processed_data = preprocess_csi(csi_data)
    
    # 2. Neural Network Inference
    predictions = neural_network_inference(processed_data)
    
    # 3. Confidence Scoring
    confidence = calculate_confidence(predictions)
    
    # 4. Threshold Filtering
    if confidence > CONFIDENCE_THRESHOLD:
        return {
            'activity': predictions['class'],
            'confidence': confidence,
            'timestamp': get_timestamp()
        }
    
    return None
```

## Network Architecture

### 1. Network Topology

```
┌─────────────────────────────────────────────────────────────┐
│                    Local Network (WiFi)                    │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │ ESP32-C6 #1 │    │ ESP32-C6 #2 │    │ ESP32-C6 #3 │     │
│  │ Living Room │    │ Bedroom     │    │ Kitchen     │     │
│  └─────────────┘    └─────────────┘    └─────────────┘     │
│           │                 │                 │             │
│           └─────────────────┼─────────────────┘             │
│                             │                               │
│  ┌─────────────────────────┴─────────────────────────────┐  │
│  │              WiFi Router (802.11ax)                   │  │
│  └─────────────────────────┬─────────────────────────────┘  │
│                             │                               │
│  ┌─────────────────────────┴─────────────────────────────┐  │
│  │              API Server (Local/Cloud)                │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 2. Communication Protocols

#### ESP32 to Server Communication
```http
# Device Registration
POST /api/v1/devices/register
Headers: Content-Type: application/json
Body: {
    "device_id": "esp32_001",
    "device_name": "Living Room Sensor",
    "capabilities": ["activity_detection", "fall_detection"]
}

# Activity Reporting
POST /api/v1/devices/activities
Headers: Content-Type: application/json
Body: {
    "device_id": "esp32_001",
    "activity": "walk",
    "confidence": 0.92,
    "timestamp": "2025-01-07T10:30:00Z"
}

# Health Monitoring
POST /api/v1/devices/heartbeat
Headers: Content-Type: application/json
Body: {
    "device_id": "esp32_001",
    "status": "online",
    "free_heap": 45000
}
```

#### Mobile App to Server Communication
```http
# Get Dashboard Data
GET /api/v1/dashboard
Headers: Authorization: Bearer <token>

# Get Device List
GET /api/v1/devices
Headers: Authorization: Bearer <token>

# Get Activity History
GET /api/v1/activities?device_id=esp32_001&limit=100
Headers: Authorization: Bearer <token>
```

### 3. Data Synchronization

#### Real-time Updates (Planned)
```javascript
// WebSocket Connection
const ws = new WebSocket('ws://api.wifi-sense.com/ws/activities');

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    if (data.type === 'activity_detected') {
        updateDashboard(data.activity);
    }
};
```

#### Batch Synchronization
```python
# Batch Activity Processing
def sync_activities(device_id, activities):
    batch_data = {
        'device_id': device_id,
        'activities': activities,
        'timestamp': datetime.now().isoformat()
    }
    
    response = requests.post(
        '/api/v1/activities/batch',
        json=batch_data
    )
    
    return response.json()
```

## Security Architecture

### 1. Current Security Status

#### Implemented Security Measures
- ✅ **Local Processing**: CSI data processed on-device
- ✅ **Data Minimization**: Only activity classifications transmitted
- ✅ **Basic Input Validation**: JSON schema validation

#### Missing Security Measures
- ❌ **Authentication**: No API key or token authentication
- ❌ **Encryption**: No HTTPS/TLS encryption
- ❌ **Access Control**: No role-based permissions
- ❌ **Audit Logging**: No security event logging

### 2. Required Security Implementation

#### Authentication & Authorization
```python
# JWT Token Authentication
@app.route('/api/v1/auth/login', methods=['POST'])
def login():
    username = request.json.get('username')
    password = request.json.get('password')
    
    if verify_credentials(username, password):
        token = jwt.encode({
            'user_id': username,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, SECRET_KEY, algorithm='HS256')
        
        return jsonify({'token': token})
    
    return jsonify({'error': 'Invalid credentials'}), 401

# Protected Endpoints
@app.route('/api/v1/devices', methods=['GET'])
@jwt_required()
def get_devices():
    current_user = get_jwt_identity()
    return jsonify(get_user_devices(current_user))
```

#### Data Encryption
```python
# HTTPS Configuration
from flask_talisman import Talisman

app = Flask(__name__)
Talisman(app, force_https=True)

# Database Encryption
from cryptography.fernet import Fernet

def encrypt_sensitive_data(data):
    key = Fernet.generate_key()
    f = Fernet(key)
    encrypted_data = f.encrypt(data.encode())
    return encrypted_data, key
```

#### Device Security
```cpp
// ESP32 Device Certificate
const char* DEVICE_CERT = R"(
-----BEGIN CERTIFICATE-----
MIIDXTCCAkWgAwIBAgIJAKoK/Ovj8W...
-----END CERTIFICATE-----
)";

// Secure Communication
WiFiClientSecure client;
client.setCACert(DEVICE_CERT);
client.connect(API_SERVER, 443);
```

## Deployment Architecture

### 1. Development Environment

```
┌─────────────────────────────────────────────────────────────┐
│                    Development Setup                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │ ESP32-C6    │    │ Local API   │    │ Flutter     │     │
│  │ (Arduino)   │    │ Server      │    │ App         │     │
│  └─────────────┘    └─────────────┘    └─────────────┘     │
│           │                 │                 │             │
│           └─────────────────┼─────────────────┘             │
│                             │                               │
│  ┌─────────────────────────┴─────────────────────────────┐  │
│  │              SQLite Database                         │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 2. Production Environment

```
┌─────────────────────────────────────────────────────────────┐
│                    Production Setup                         │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │ ESP32-C6    │    │ Load        │    │ Mobile      │     │
│  │ Devices     │    │ Balancer    │    │ Apps        │     │
│  └─────────────┘    └─────────────┘    └─────────────┘     │
│           │                 │                 │             │
│           └─────────────────┼─────────────────┘             │
│                             │                               │
│  ┌─────────────────────────┴─────────────────────────────┐  │
│  │              API Server Cluster                      │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │  │
│  │  │ Web API     │  │ Inference   │  │ Monitoring  │   │  │
│  │  │ Server      │  │ Server      │  │ Server      │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘   │  │
│  └─────────────────────────────────────────────────────┘  │
│                             │                               │
│  ┌─────────────────────────┴─────────────────────────────┐  │
│  │              Database Cluster                        │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │  │
│  │  │ PostgreSQL  │  │ Redis       │  │ Backup      │   │  │
│  │  │ Primary     │  │ Cache       │  │ Database    │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘   │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3. Cloud Deployment (AWS/Azure/GCP)

```yaml
# Docker Compose for Production
version: '3.8'
services:
  api-server:
    image: wifi-sense/api-server:latest
    ports:
      - "80:80"
      - "443:443"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wifisense
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
  
  inference-server:
    image: wifi-sense/inference-server:latest
    ports:
      - "5001:5001"
    environment:
      - MODEL_PATH=/models/cnn_gru_model.pth
      - GPU_ENABLED=true
    volumes:
      - ./models:/models
  
  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=wifisense
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"
  
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl
    depends_on:
      - api-server
      - inference-server

volumes:
  postgres_data:
```

## Scalability Architecture

### 1. Horizontal Scaling

#### Load Balancing
```nginx
# Nginx Load Balancer Configuration
upstream api_servers {
    server api-server-1:80 weight=3;
    server api-server-2:80 weight=3;
    server api-server-3:80 weight=2;
}

upstream inference_servers {
    server inference-server-1:5001;
    server inference-server-2:5001;
}

server {
    listen 80;
    server_name api.wifi-sense.com;
    
    location /api/ {
        proxy_pass http://api_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /inference/ {
        proxy_pass http://inference_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### Database Scaling
```python
# Database Connection Pool
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

# Primary Database (Write)
primary_engine = create_engine(
    'postgresql://user:pass@primary-db:5432/wifisense',
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30
)

# Read Replicas (Read)
read_engines = [
    create_engine('postgresql://user:pass@read-db-1:5432/wifisense'),
    create_engine('postgresql://user:pass@read-db-2:5432/wifisense'),
    create_engine('postgresql://user:pass@read-db-3:5432/wifisense')
]

def get_read_connection():
    # Round-robin read replicas
    return read_engines[request_count % len(read_engines)]
```

### 2. Vertical Scaling

#### Resource Optimization
```python
# Memory Management
import psutil
import gc

def optimize_memory():
    # Monitor memory usage
    memory_percent = psutil.virtual_memory().percent
    
    if memory_percent > 80:
        # Force garbage collection
        gc.collect()
        
        # Clear model cache
        clear_model_cache()
        
        # Reduce batch size
        reduce_batch_size()

# CPU Optimization
import multiprocessing

def optimize_cpu():
    # Use all available cores
    num_cores = multiprocessing.cpu_count()
    
    # Configure thread pool
    thread_pool = ThreadPoolExecutor(max_workers=num_cores)
    
    # Process activities in parallel
    futures = []
    for activity in activities:
        future = thread_pool.submit(process_activity, activity)
        futures.append(future)
```

## Integration Architecture

### 1. Smart Home Integration

#### Home Assistant Integration
```python
# Home Assistant Custom Component
class WiFiSenseSensor(Entity):
    def __init__(self, device_id, api_client):
        self._device_id = device_id
        self._api_client = api_client
        self._state = None
        self._attributes = {}
    
    def update(self):
        activity = self._api_client.get_latest_activity(self._device_id)
        self._state = activity['activity']
        self._attributes = {
            'confidence': activity['confidence'],
            'timestamp': activity['timestamp']
        }
    
    @property
    def state(self):
        return self._state
    
    @property
    def device_state_attributes(self):
        return self._attributes
```

#### MQTT Integration
```python
# MQTT Publisher
import paho.mqtt.client as mqtt

class WiFiSenseMQTT:
    def __init__(self, broker_host, broker_port):
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.connect(broker_host, broker_port)
    
    def on_connect(self, client, userdata, flags, rc):
        print(f"Connected to MQTT broker with result code {rc}")
        client.subscribe("wifisense/+/activity")
    
    def publish_activity(self, device_id, activity):
        topic = f"wifisense/{device_id}/activity"
        payload = json.dumps({
            'activity': activity['activity'],
            'confidence': activity['confidence'],
            'timestamp': activity['timestamp']
        })
        self.client.publish(topic, payload)
```

### 2. Healthcare Integration

#### HL7 FHIR Integration
```python
# FHIR Observation Resource
def create_fhir_observation(activity_data):
    observation = {
        "resourceType": "Observation",
        "id": f"wifisense-{activity_data['device_id']}-{activity_data['timestamp']}",
        "status": "final",
        "category": [{
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                "code": "activity",
                "display": "Activity"
            }]
        }],
        "code": {
            "coding": [{
                "system": "http://loinc.org",
                "code": "LA11834-6",
                "display": "Physical activity"
            }]
        },
        "subject": {
            "reference": f"Patient/{activity_data['patient_id']}"
        },
        "effectiveDateTime": activity_data['timestamp'],
        "valueString": activity_data['activity'],
        "component": [{
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "LA11835-3",
                    "display": "Activity confidence"
                }]
            },
            "valueQuantity": {
                "value": activity_data['confidence'],
                "unit": "percent"
            }
        }]
    }
    
    return observation
```

### 3. Emergency Services Integration

#### Emergency Alert System
```python
# Emergency Alert Handler
class EmergencyAlertHandler:
    def __init__(self, emergency_services_api):
        self.emergency_api = emergency_services_api
        self.alert_threshold = 0.9
        self.cooldown_period = 300  # 5 minutes
    
    def handle_fall_detection(self, activity_data):
        if activity_data['activity'] == 'fall' and activity_data['confidence'] > self.alert_threshold:
            # Check cooldown period
            if self.is_alert_cooldown_active(activity_data['device_id']):
                return
            
            # Send emergency alert
            emergency_alert = {
                'type': 'FALL_DETECTED',
                'device_id': activity_data['device_id'],
                'location': activity_data['location'],
                'confidence': activity_data['confidence'],
                'timestamp': activity_data['timestamp'],
                'patient_info': self.get_patient_info(activity_data['device_id'])
            }
            
            self.emergency_api.send_alert(emergency_alert)
            self.set_alert_cooldown(activity_data['device_id'])
```

---

*Last Updated: January 7, 2025*
*Version: 1.0*
*Status: Architecture Design Complete*
