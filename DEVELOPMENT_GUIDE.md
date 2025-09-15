# WiFi-Sense Development Guide

## Table of Contents
1. [Getting Started](#getting-started)
2. [Development Environment](#development-environment)
3. [Project Structure](#project-structure)
4. [Code Standards](#code-standards)
5. [Testing Guidelines](#testing-guidelines)
6. [Contributing](#contributing)
7. [Debugging](#debugging)
8. [Performance Optimization](#performance-optimization)
9. [Security Guidelines](#security-guidelines)
10. [Release Process](#release-process)

## Getting Started

### Prerequisites
- **Python**: 3.8+ with pip
- **Node.js**: 16+ with npm
- **Arduino IDE**: 2.0+ with ESP32 board package
- **Flutter**: 3.0+ (for mobile app)
- **Git**: 2.30+
- **Docker**: 20.10+ (optional)

### Quick Start
```bash
# Clone repository
git clone https://github.com/your-org/wifi-sense.git
cd wifi-sense

# Setup Python environment
cd WiFi-CSI-Sensing-Benchmark
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Setup Flutter environment
cd ../mobile-app
flutter pub get

# Setup ESP32 environment
# Install Arduino IDE and ESP32 board package
# Open wifi_sense_esp32/wifi_sense_esp32.ino
```

## Development Environment

### 1. Backend Development

#### Python Environment Setup
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements_inference_server.txt

# Install development dependencies
pip install -r requirements-dev.txt

# Setup pre-commit hooks
pre-commit install
```

#### Database Setup
```bash
# Install PostgreSQL
sudo apt install postgresql postgresql-contrib

# Create database
sudo -u postgres createdb wifi_sense_dev
sudo -u postgres createuser wifi_sense_dev
sudo -u postgres psql -c "ALTER USER wifi_sense_dev PASSWORD 'dev_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE wifi_sense_dev TO wifi_sense_dev;"

# Run migrations
python manage.py migrate
```

#### Redis Setup
```bash
# Install Redis
sudo apt install redis-server

# Start Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

### 2. ESP32 Development

#### Arduino IDE Setup
```bash
# Install Arduino IDE
wget https://downloads.arduino.cc/arduino-ide/arduino-ide_2.0.0_Linux_64bit.AppImage
chmod +x arduino-ide_2.0.0_Linux_64bit.AppImage
./arduino-ide_2.0.0_Linux_64bit.AppImage

# Add ESP32 board package
# File -> Preferences -> Additional Board Manager URLs
https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json

# Install ESP32 board package
# Tools -> Board -> Boards Manager -> Search "ESP32" -> Install
```

#### Required Libraries
```cpp
// Install these libraries in Arduino IDE
// Tools -> Manage Libraries
- ArduinoJson (by Benoit Blanchon)
- TensorFlowLite_ESP32 (by TensorFlow Authors)
- WiFi (built-in)
- WebServer (built-in)
- SPIFFS (built-in)
```

### 3. Mobile App Development

#### Flutter Setup
```bash
# Install Flutter
sudo snap install flutter --classic

# Verify installation
flutter doctor

# Install dependencies
cd mobile-app
flutter pub get

# Run app
flutter run
```

#### Required Dependencies
```yaml
# pubspec.yaml
dependencies:
  flutter:
    sdk: flutter
  http: ^0.13.5
  shared_preferences: ^2.0.15
  fl_chart: ^0.55.0
  web_socket_channel: ^2.2.0
  provider: ^6.0.5
```

## Project Structure

```
wifi-sense/
├── WiFi-CSI-Sensing-Benchmark/          # Backend services
│   ├── models/                          # Neural network models
│   │   ├── UT_HAR_model.py
│   │   ├── NTU_Fi_model.py
│   │   └── widar_model.py
│   ├── wifi_sense_esp32/                # ESP32 firmware
│   │   ├── wifi_sense_esp32.ino
│   │   ├── wifi_sense_lstm.h
│   │   └── wifi_sense_lstm.cpp
│   ├── api/                            # API server
│   │   ├── wifi_sense_web_api.py
│   │   └── wifi_sense_inference_server.py
│   ├── tests/                          # Backend tests
│   │   ├── test_api.py
│   │   ├── test_models.py
│   │   └── test_integration.py
│   ├── requirements.txt
│   └── requirements_inference_server.txt
├── mobile-app/                         # Flutter mobile app
│   ├── lib/
│   │   ├── main.dart
│   │   ├── screens/
│   │   ├── widgets/
│   │   └── services/
│   ├── test/
│   └── pubspec.yaml
├── docs/                              # Documentation
│   ├── TECHNICAL_SPECIFICATIONS.md
│   ├── API_DOCUMENTATION.md
│   └── DEPLOYMENT_GUIDE.md
├── scripts/                           # Build and deployment scripts
│   ├── build.sh
│   ├── deploy.sh
│   └── test.sh
└── README.md
```

## Code Standards

### 1. Python Code Standards

#### PEP 8 Compliance
```python
# Use black for code formatting
black wifi_sense_web_api.py

# Use flake8 for linting
flake8 wifi_sense_web_api.py

# Use isort for import sorting
isort wifi_sense_web_api.py
```

#### Code Style Guidelines
```python
# Use type hints
def process_activity(activity_data: Dict[str, Any]) -> ActivityResult:
    """Process activity data and return result.
    
    Args:
        activity_data: Dictionary containing activity information
        
    Returns:
        ActivityResult object with processed data
        
    Raises:
        ValidationError: If activity data is invalid
    """
    if not activity_data.get('device_id'):
        raise ValidationError("device_id is required")
    
    return ActivityResult(
        activity=activity_data['activity'],
        confidence=activity_data['confidence']
    )

# Use dataclasses for data structures
from dataclasses import dataclass
from typing import Optional

@dataclass
class ActivityData:
    device_id: str
    activity: str
    confidence: float
    timestamp: Optional[str] = None
```

#### Error Handling
```python
# Use specific exception types
class WiFiSenseError(Exception):
    """Base exception for WiFi-Sense errors."""
    pass

class ValidationError(WiFiSenseError):
    """Raised when input validation fails."""
    pass

class DeviceNotFoundError(WiFiSenseError):
    """Raised when device is not found."""
    pass

# Use context managers for resources
from contextlib import contextmanager

@contextmanager
def database_connection():
    conn = None
    try:
        conn = get_database_connection()
        yield conn
    except Exception as e:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()
```

### 2. C++ Code Standards (ESP32)

#### Naming Conventions
```cpp
// Use camelCase for variables and functions
int deviceId = 123;
float confidenceScore = 0.85f;

// Use PascalCase for classes
class WiFiSenseDevice {
public:
    WiFiSenseDevice();
    ~WiFiSenseDevice();
    
private:
    String deviceName;
    bool isConnected;
};

// Use UPPER_CASE for constants
#define MAX_DEVICES 10
#define CONFIDENCE_THRESHOLD 0.7f
```

#### Memory Management
```cpp
// Use RAII for resource management
class CSIBuffer {
public:
    CSIBuffer(size_t size) : buffer(new float[size]), size(size) {}
    ~CSIBuffer() { delete[] buffer; }
    
    // Disable copy constructor and assignment
    CSIBuffer(const CSIBuffer&) = delete;
    CSIBuffer& operator=(const CSIBuffer&) = delete;
    
    // Enable move constructor and assignment
    CSIBuffer(CSIBuffer&& other) noexcept 
        : buffer(other.buffer), size(other.size) {
        other.buffer = nullptr;
        other.size = 0;
    }
    
private:
    float* buffer;
    size_t size;
};

// Use smart pointers when possible
#include <memory>

std::unique_ptr<float[]> csiData = std::make_unique<float[]>(BUFFER_SIZE);
```

#### Error Handling
```cpp
// Use return codes for error handling
enum class WiFiSenseResult {
    SUCCESS,
    ERROR_INVALID_INPUT,
    ERROR_MEMORY_ALLOCATION,
    ERROR_NETWORK_TIMEOUT
};

WiFiSenseResult processCSIData(const float* data, size_t length) {
    if (!data || length == 0) {
        return WiFiSenseResult::ERROR_INVALID_INPUT;
    }
    
    if (length > MAX_BUFFER_SIZE) {
        return WiFiSenseResult::ERROR_MEMORY_ALLOCATION;
    }
    
    // Process data
    return WiFiSenseResult::SUCCESS;
}
```

### 3. Dart Code Standards (Flutter)

#### Code Style
```dart
// Use dart format for code formatting
dart format lib/

// Use dart analyze for linting
dart analyze lib/

// Follow Dart style guide
class ActivityService {
  static const String _baseUrl = 'https://api.wifi-sense.com/v1';
  
  final http.Client _client;
  
  ActivityService({http.Client? client}) : _client = client ?? http.Client();
  
  Future<List<Activity>> getActivities({
    String? deviceId,
    int limit = 100,
  }) async {
    try {
      final response = await _client.get(
        Uri.parse('$_baseUrl/activities'),
        headers: {'Authorization': 'Bearer $token'},
      );
      
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return (data['activities'] as List)
            .map((json) => Activity.fromJson(json))
            .toList();
      } else {
        throw Exception('Failed to load activities');
      }
    } catch (e) {
      throw ActivityServiceException('Error fetching activities: $e');
    }
  }
}
```

#### State Management
```dart
// Use Provider for state management
class ActivityProvider extends ChangeNotifier {
  List<Activity> _activities = [];
  bool _isLoading = false;
  String? _error;
  
  List<Activity> get activities => _activities;
  bool get isLoading => _isLoading;
  String? get error => _error;
  
  Future<void> loadActivities() async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    
    try {
      _activities = await ActivityService().getActivities();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
```

## Testing Guidelines

### 1. Python Testing

#### Unit Tests
```python
# tests/test_api.py
import unittest
from unittest.mock import Mock, patch
from wifi_sense_web_api import app

class TestActivityAPI(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
    
    def test_log_activity_success(self):
        """Test successful activity logging."""
        activity_data = {
            'device_id': 'test_001',
            'activity': 'walk',
            'confidence': 0.92
        }
        
        response = self.app.post('/api/v1/devices/activities', 
                               json=activity_data)
        
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data['status'], 'success')
    
    def test_log_activity_missing_device_id(self):
        """Test activity logging with missing device_id."""
        activity_data = {
            'activity': 'walk',
            'confidence': 0.92
        }
        
        response = self.app.post('/api/v1/devices/activities', 
                               json=activity_data)
        
        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertIn('error', data)
    
    @patch('wifi_sense_web_api.database')
    def test_log_activity_database_error(self, mock_db):
        """Test activity logging with database error."""
        mock_db.insert_activity.side_effect = Exception("Database error")
        
        activity_data = {
            'device_id': 'test_001',
            'activity': 'walk',
            'confidence': 0.92
        }
        
        response = self.app.post('/api/v1/devices/activities', 
                               json=activity_data)
        
        self.assertEqual(response.status_code, 500)
```

#### Integration Tests
```python
# tests/test_integration.py
import pytest
import requests
from wifi_sense_web_api import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_device_workflow(client):
    """Test complete device workflow."""
    # 1. Register device
    device_data = {
        'device_id': 'integration_test_001',
        'device_name': 'Test Device',
        'device_type': 'wifi_sensor'
    }
    
    response = client.post('/api/v1/devices/register', json=device_data)
    assert response.status_code == 200
    
    # 2. Log activity
    activity_data = {
        'device_id': 'integration_test_001',
        'activity': 'walk',
        'confidence': 0.85
    }
    
    response = client.post('/api/v1/devices/activities', json=activity_data)
    assert response.status_code == 201
    
    # 3. Get activities
    response = client.get('/api/v1/activities?device_id=integration_test_001')
    assert response.status_code == 200
    
    data = response.get_json()
    assert len(data['activities']) > 0
    assert data['activities'][0]['activity'] == 'walk'
```

#### Load Tests
```python
# tests/test_load.py
import asyncio
import aiohttp
import time

async def simulate_device(session, device_id, duration=60):
    """Simulate a device sending activities."""
    start_time = time.time()
    while time.time() - start_time < duration:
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
    """Run load test with multiple devices."""
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(num_devices):
            device_id = f"load_test_{i:03d}"
            task = simulate_device(session, device_id, duration)
            tasks.append(task)
        
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(run_load_test(num_devices=50, duration=300))
```

### 2. Flutter Testing

#### Unit Tests
```dart
// test/services/activity_service_test.dart
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:http/http.dart' as http;
import 'package:wifi_sense/services/activity_service.dart';

class MockClient extends Mock implements http.Client {}

void main() {
  group('ActivityService', () {
    late ActivityService activityService;
    late MockClient mockClient;
    
    setUp(() {
      mockClient = MockClient();
      activityService = ActivityService(client: mockClient);
    });
    
    test('getActivities returns list of activities', () async {
      // Arrange
      when(mockClient.get(any, headers: anyNamed('headers')))
          .thenAnswer((_) async => http.Response(
                '{"activities": [{"id": "1", "activity": "walk", "confidence": 0.92}]}',
                200,
              ));
      
      // Act
      final activities = await activityService.getActivities();
      
      // Assert
      expect(activities.length, 1);
      expect(activities.first.activity, 'walk');
      expect(activities.first.confidence, 0.92);
    });
    
    test('getActivities throws exception on error', () async {
      // Arrange
      when(mockClient.get(any, headers: anyNamed('headers')))
          .thenAnswer((_) async => http.Response('Error', 500));
      
      // Act & Assert
      expect(() => activityService.getActivities(), throwsException);
    });
  });
}
```

#### Widget Tests
```dart
// test/widgets/activity_card_test.dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wifi_sense/widgets/activity_card.dart';

void main() {
  group('ActivityCard', () {
    testWidgets('displays activity information', (WidgetTester tester) async {
      // Arrange
      final activity = Activity(
        id: '1',
        activity: 'walk',
        confidence: 0.92,
        timestamp: DateTime.now(),
      );
      
      // Act
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ActivityCard(activity: activity),
          ),
        ),
      );
      
      // Assert
      expect(find.text('WALK'), findsOneWidget);
      expect(find.text('92%'), findsOneWidget);
    });
    
    testWidgets('taps on activity card', (WidgetTester tester) async {
      // Arrange
      final activity = Activity(
        id: '1',
        activity: 'walk',
        confidence: 0.92,
        timestamp: DateTime.now(),
      );
      
      bool tapped = false;
      
      // Act
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ActivityCard(
              activity: activity,
              onTap: () => tapped = true,
            ),
          ),
        ),
      );
      
      await tester.tap(find.byType(ActivityCard));
      await tester.pump();
      
      // Assert
      expect(tapped, true);
    });
  });
}
```

## Contributing

### 1. Git Workflow

#### Branch Naming
```bash
# Feature branches
feature/add-user-authentication
feature/implement-websocket-support

# Bug fix branches
bugfix/fix-memory-leak-esp32
bugfix/fix-api-validation-error

# Hotfix branches
hotfix/critical-security-patch
hotfix/fix-production-crash
```

#### Commit Messages
```bash
# Use conventional commits
feat: add user authentication system
fix: resolve memory leak in ESP32 firmware
docs: update API documentation
test: add unit tests for activity service
refactor: improve error handling in API
```

#### Pull Request Process
1. **Create Feature Branch**
   ```bash
   git checkout -b feature/add-user-authentication
   ```

2. **Make Changes and Commit**
   ```bash
   git add .
   git commit -m "feat: add JWT authentication middleware"
   ```

3. **Push and Create PR**
   ```bash
   git push origin feature/add-user-authentication
   # Create PR on GitHub
   ```

4. **Code Review Process**
   - Automated tests must pass
   - Code review by at least 2 reviewers
   - Security review for sensitive changes
   - Documentation updates required

### 2. Code Review Guidelines

#### Review Checklist
- [ ] **Functionality**
  - [ ] Code works as intended
  - [ ] Edge cases handled
  - [ ] Error handling implemented
  - [ ] Performance considerations

- [ ] **Code Quality**
  - [ ] Follows coding standards
  - [ ] No code duplication
  - [ ] Proper documentation
  - [ ] Test coverage adequate

- [ ] **Security**
  - [ ] No security vulnerabilities
  - [ ] Input validation implemented
  - [ ] Sensitive data protected
  - [ ] Authentication/authorization correct

#### Review Comments
```python
# Good review comment
# Consider using a more specific exception type here
# instead of generic Exception to provide better error handling
raise ValidationError("device_id is required")

# Bad review comment
# This is wrong
```

## Debugging

### 1. Backend Debugging

#### Logging Configuration
```python
import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('wifi_sense.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Use structured logging
logger.info("Activity logged", extra={
    'device_id': device_id,
    'activity': activity,
    'confidence': confidence
})
```

#### Debug Tools
```python
# Use pdb for debugging
import pdb

def process_activity(activity_data):
    pdb.set_trace()  # Set breakpoint
    # Debug code here
    
# Use logging for debugging
logger.debug(f"Processing activity: {activity_data}")

# Use profiling for performance
import cProfile
cProfile.run('process_activity(activity_data)')
```

### 2. ESP32 Debugging

#### Serial Debugging
```cpp
// Enable detailed logging
#define DEBUG_LEVEL 2

#if DEBUG_LEVEL >= 1
#define DEBUG_PRINT(x) Serial.print(x)
#define DEBUG_PRINTLN(x) Serial.println(x)
#else
#define DEBUG_PRINT(x)
#define DEBUG_PRINTLN(x)
#endif

// Use conditional compilation
#ifdef DEBUG
    Serial.printf("Debug: Processing CSI data, length: %d\n", length);
#endif
```

#### Memory Debugging
```cpp
// Monitor memory usage
void printMemoryInfo() {
    Serial.printf("Free heap: %d bytes\n", ESP.getFreeHeap());
    Serial.printf("Largest free block: %d bytes\n", ESP.getMaxAllocHeap());
    Serial.printf("Free stack: %d bytes\n", ESP.getFreePsram());
}

// Check for memory leaks
void checkMemoryLeak() {
    static size_t lastFreeHeap = 0;
    size_t currentFreeHeap = ESP.getFreeHeap();
    
    if (lastFreeHeap > 0 && currentFreeHeap < lastFreeHeap - 1000) {
        Serial.printf("Potential memory leak: %d bytes lost\n", 
                     lastFreeHeap - currentFreeHeap);
    }
    
    lastFreeHeap = currentFreeHeap;
}
```

### 3. Flutter Debugging

#### Debug Tools
```dart
// Use print for debugging
print('Debug: Activity data: $activityData');

// Use debugPrint for better performance
debugPrint('Debug: Processing activity: $activity');

// Use assert for debugging
assert(activity != null, 'Activity cannot be null');

// Use Flutter Inspector
// Tools -> Flutter Inspector in VS Code
```

#### Logging
```dart
import 'package:logging/logging.dart';

final Logger _logger = Logger('ActivityService');

void main() {
  Logger.root.level = Level.ALL;
  Logger.root.onRecord.listen((record) {
    print('${record.level.name}: ${record.time}: ${record.message}');
  });
  
  _logger.info('Activity service initialized');
}
```

## Performance Optimization

### 1. Backend Optimization

#### Database Optimization
```python
# Use connection pooling
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30
)

# Use database indexes
CREATE INDEX idx_activities_device_id ON activities(device_id);
CREATE INDEX idx_activities_timestamp ON activities(timestamp);

# Use query optimization
# Bad: N+1 query problem
for device in devices:
    activities = get_activities_for_device(device.id)

# Good: Single query with join
activities = get_activities_with_devices(device_ids)
```

#### Caching
```python
# Use Redis for caching
import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def get_activities_cached(device_id):
    cache_key = f"activities:{device_id}"
    cached_data = redis_client.get(cache_key)
    
    if cached_data:
        return json.loads(cached_data)
    
    activities = get_activities_from_db(device_id)
    redis_client.setex(cache_key, 300, json.dumps(activities))  # 5 min cache
    return activities
```

### 2. ESP32 Optimization

#### Memory Optimization
```cpp
// Use PROGMEM for constants
const float CNN_KERNELS[6][5] PROGMEM = {
    {0.5, -1.0, 2.0, -1.0, 0.5},
    // ... more kernels
};

// Use stack allocation when possible
void processCSIData() {
    float local_buffer[32];  // Stack allocation
    // Process data
}  // Automatically freed

// Use memory pools for frequent allocations
class MemoryPool {
    static const size_t POOL_SIZE = 1000;
    static float pool[POOL_SIZE];
    static size_t next_free;
    
public:
    static float* allocate(size_t size) {
        if (next_free + size > POOL_SIZE) return nullptr;
        float* ptr = &pool[next_free];
        next_free += size;
        return ptr;
    }
};
```

#### Performance Optimization
```cpp
// Use const references
void processActivity(const ActivityData& activity) {
    // Process without copying
}

// Use move semantics
ActivityData createActivity() {
    ActivityData activity;
    // Initialize
    return std::move(activity);  // Move instead of copy
}

// Use bitwise operations for flags
#define FLAG_ACTIVE 0x01
#define FLAG_CONNECTED 0x02
#define FLAG_PROCESSING 0x04

uint8_t device_flags = 0;
device_flags |= FLAG_ACTIVE;  // Set flag
if (device_flags & FLAG_ACTIVE) {  // Check flag
    // Device is active
}
```

## Security Guidelines

### 1. Input Validation
```python
# Validate all inputs
from marshmallow import Schema, fields, validate

class ActivitySchema(Schema):
    device_id = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    activity = fields.Str(required=True, validate=validate.OneOf(['walk', 'run', 'sit', 'stand', 'fall', 'lie', 'pickup']))
    confidence = fields.Float(required=True, validate=validate.Range(min=0.0, max=1.0))
    timestamp = fields.DateTime(required=False)

# Use schema validation
def log_activity(request_data):
    schema = ActivitySchema()
    try:
        validated_data = schema.load(request_data)
    except ValidationError as e:
        return jsonify({'error': str(e)}), 400
```

### 2. Authentication
```python
# Implement JWT authentication
from flask_jwt_extended import JWTManager, jwt_required, create_access_token

app.config['JWT_SECRET_KEY'] = 'your-secret-key'
jwt = JWTManager(app)

@app.route('/api/v1/activities', methods=['POST'])
@jwt_required()
def log_activity():
    # Protected endpoint
    pass
```

### 3. Data Protection
```python
# Encrypt sensitive data
from cryptography.fernet import Fernet

def encrypt_sensitive_data(data):
    key = Fernet.generate_key()
    f = Fernet(key)
    encrypted_data = f.encrypt(data.encode())
    return encrypted_data, key

# Use HTTPS
from flask_talisman import Talisman
Talisman(app, force_https=True)
```

## Release Process

### 1. Version Management
```bash
# Use semantic versioning
# Format: MAJOR.MINOR.PATCH
# Example: 1.2.3

# Update version in files
# - package.json (mobile app)
# - setup.py (Python packages)
# - wifi_sense_esp32.ino (ESP32 firmware)
```

### 2. Release Checklist
- [ ] **Code Quality**
  - [ ] All tests passing
  - [ ] Code review completed
  - [ ] Security scan passed
  - [ ] Performance tests passed

- [ ] **Documentation**
  - [ ] API documentation updated
  - [ ] User guide updated
  - [ ] Changelog updated
  - [ ] Release notes prepared

- [ ] **Deployment**
  - [ ] Staging deployment tested
  - [ ] Production deployment planned
  - [ ] Rollback plan prepared
  - [ ] Monitoring configured

### 3. Release Process
```bash
# 1. Create release branch
git checkout -b release/v1.2.3

# 2. Update version numbers
# Update version in all relevant files

# 3. Run full test suite
./scripts/test.sh

# 4. Create release notes
# Update CHANGELOG.md

# 5. Create release
git tag v1.2.3
git push origin v1.2.3

# 6. Deploy to production
./scripts/deploy.sh production
```

---

*Last Updated: January 7, 2025*
*Version: 1.0*
*Status: Development Guide Complete*
