# WiFi-Sense Troubleshooting Guide

## Table of Contents
1. [Common Issues](#common-issues)
2. [ESP32 Troubleshooting](#esp32-troubleshooting)
3. [Backend Troubleshooting](#backend-troubleshooting)
4. [Mobile App Troubleshooting](#mobile-app-troubleshooting)
5. [Network Issues](#network-issues)
6. [Performance Issues](#performance-issues)
7. [Debugging Tools](#debugging-tools)
8. [Maintenance Procedures](#maintenance-procedures)

## Common Issues

### 1. Device Not Connecting to WiFi

#### Symptoms
- ESP32 device shows "WiFi connection failed"
- Device status remains "offline" in dashboard
- No data being received from device

#### Diagnosis
```cpp
// Check WiFi status in ESP32 code
void checkWiFiStatus() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WiFi not connected");
        Serial.printf("Status: %d\n", WiFi.status());
        Serial.printf("SSID: %s\n", WiFi.SSID().c_str());
        Serial.printf("RSSI: %d dBm\n", WiFi.RSSI());
    }
}
```

#### Solutions
1. **Check WiFi Credentials**
   ```cpp
   // Verify SSID and password
   const char* WIFI_SSID = "YOUR_WIFI_SSID";
   const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";
   ```

2. **Check WiFi Signal Strength**
   - Ensure device is within range (RSSI > -70 dBm)
   - Check for interference from other devices
   - Try different WiFi channels

3. **Check Router Settings**
   - Ensure 2.4GHz band is enabled
   - Check MAC address filtering
   - Verify WPA2/WPA3 compatibility

### 2. Activity Detection Not Working

#### Symptoms
- No activities being detected
- Activities detected but incorrect
- Low confidence scores

#### Diagnosis
```python
# Check inference server logs
tail -f wifi_sense_inference.log

# Check model loading
curl -X GET http://localhost:5001/health
```

#### Solutions
1. **Check CSI Data Quality**
   ```cpp
   // Monitor CSI data in ESP32
   void debugCSIData() {
       Serial.printf("CSI samples: %d\n", wifi_sense_state.sample_count);
       Serial.printf("Buffer size: %d\n", sizeof(wifi_sense_state.csi_buffer));
       Serial.printf("Last inference: %d\n", wifi_sense_state.last_inference_time);
   }
   ```

2. **Verify Model Loading**
   ```python
   # Check model status
   def check_model_status():
       try:
           model = load_model()
           if model is None:
               print("Model not loaded")
               return False
           print("Model loaded successfully")
           return True
       except Exception as e:
           print(f"Model loading error: {e}")
           return False
   ```

3. **Check Data Preprocessing**
   ```python
   # Verify data normalization
   def debug_preprocessing(csi_data):
       print(f"Raw data shape: {csi_data.shape}")
       print(f"Data range: {csi_data.min()} to {csi_data.max()}")
       
       normalized = preprocess_csi_data(csi_data)
       print(f"Normalized shape: {normalized.shape}")
       print(f"Normalized range: {normalized.min()} to {normalized.max()}")
   ```

### 3. API Server Not Responding

#### Symptoms
- HTTP 500 errors
- Connection timeouts
- Database connection errors

#### Diagnosis
```bash
# Check server logs
tail -f wifi_sense_api.log

# Check system resources
htop
df -h
free -h

# Check database connection
psql -U wifi_sense_user -d wifi_sense_db -c "SELECT 1;"
```

#### Solutions
1. **Check Database Connection**
   ```python
   # Test database connectivity
   def test_database_connection():
       try:
           conn = psycopg2.connect(DATABASE_URL)
           cursor = conn.cursor()
           cursor.execute("SELECT 1;")
           result = cursor.fetchone()
           print("Database connection successful")
           return True
       except Exception as e:
           print(f"Database connection failed: {e}")
           return False
   ```

2. **Check Memory Usage**
   ```bash
   # Monitor memory usage
   watch -n 1 'free -h'
   
   # Check for memory leaks
   valgrind --tool=memcheck python wifi_sense_web_api.py
   ```

3. **Restart Services**
   ```bash
   # Restart API server
   sudo systemctl restart wifi-sense-api
   
   # Restart database
   sudo systemctl restart postgresql
   ```

## ESP32 Troubleshooting

### 1. Compilation Errors

#### Common Compilation Issues
```cpp
// Error: 'WiFi' was not declared
// Solution: Include WiFi library
#include <WiFi.h>

// Error: 'csi_callback' was not declared
// Solution: Declare function before use
void IRAM_ATTR csi_callback(void *ctx, wifi_csi_info_t *csi_info);

// Error: 'wifi_sense_state' was not declared
// Solution: Include header file
#include "wifi_sense_lstm.h"
```

#### Memory Issues
```cpp
// Error: Not enough memory
// Solution: Optimize memory usage
#define MAX_BUFFER_SIZE 1024  // Reduce buffer size
#define INFERENCE_WINDOW 16   // Reduce window size

// Use PROGMEM for constants
const float CNN_KERNELS[6][5] PROGMEM = {
    {0.5, -1.0, 2.0, -1.0, 0.5},
    // ... more kernels
};
```

### 2. Runtime Errors

#### Watchdog Timer Resets
```cpp
// Error: Guru Meditation Error: Core 0 panic'ed (LoadProhibited)
// Solution: Add watchdog feed
void feedWatchdog() {
    esp_task_wdt_reset();
}

// Call in main loop
void loop() {
    feedWatchdog();
    // ... rest of code
}
```

#### Stack Overflow
```cpp
// Error: Stack overflow
// Solution: Increase stack size
void setup() {
    // Increase stack size for main task
    xTaskCreatePinnedToCore(
        mainTask,
        "MainTask",
        8192,  // Increased stack size
        NULL,
        1,
        NULL,
        0
    );
}
```

### 3. CSI Data Issues

#### No CSI Data Received
```cpp
// Check CSI callback registration
void setupCSI() {
    if (esp_wifi_set_csi_callback(csi_callback) != ESP_OK) {
        Serial.println("Failed to set CSI callback");
        return;
    }
    
    if (esp_wifi_set_csi(true) != ESP_OK) {
        Serial.println("Failed to enable CSI");
        return;
    }
    
    Serial.println("CSI callback registered successfully");
}
```

#### CSI Data Quality Issues
```cpp
// Monitor CSI data quality
void analyzeCSIData(wifi_csi_info_t *csi_info) {
    static int sample_count = 0;
    static float total_amplitude = 0;
    
    // Calculate average amplitude
    float amplitude = 0;
    for (int i = 0; i < csi_info->len; i++) {
        amplitude += sqrt(csi_info->buf[i].real * csi_info->buf[i].real + 
                         csi_info->buf[i].imag * csi_info->buf[i].imag);
    }
    amplitude /= csi_info->len;
    
    total_amplitude += amplitude;
    sample_count++;
    
    if (sample_count % 100 == 0) {
        float avg_amplitude = total_amplitude / sample_count;
        Serial.printf("Average CSI amplitude: %.2f\n", avg_amplitude);
        
        if (avg_amplitude < 0.1) {
            Serial.println("WARNING: Low CSI signal quality");
        }
    }
}
```

## Backend Troubleshooting

### 1. Database Issues

#### Connection Pool Exhaustion
```python
# Error: Too many connections
# Solution: Implement connection pooling
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

#### Query Performance Issues
```sql
-- Check slow queries
SELECT query, mean_time, calls, total_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;

-- Add indexes for performance
CREATE INDEX CONCURRENTLY idx_activities_device_timestamp 
ON activities(device_id, timestamp);

-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM activities 
WHERE device_id = 'esp32_001' 
AND timestamp > NOW() - INTERVAL '1 hour';
```

### 2. API Performance Issues

#### High Response Times
```python
# Monitor API performance
import time
from functools import wraps

def monitor_performance(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        logger.info(f"{func.__name__} took {end_time - start_time:.2f} seconds")
        return result
    return wrapper

@monitor_performance
def log_activity(activity_data):
    # Activity logging logic
    pass
```

#### Memory Leaks
```python
# Check for memory leaks
import tracemalloc
import gc

def check_memory_usage():
    # Start memory tracing
    tracemalloc.start()
    
    # Force garbage collection
    gc.collect()
    
    # Get current memory usage
    current, peak = tracemalloc.get_traced_memory()
    print(f"Current memory usage: {current / 1024 / 1024:.2f} MB")
    print(f"Peak memory usage: {peak / 1024 / 1024:.2f} MB")
    
    # Stop tracing
    tracemalloc.stop()
```

### 3. Model Loading Issues

#### Model Not Loading
```python
# Check model loading
def debug_model_loading():
    try:
        # Check if model file exists
        if not os.path.exists(MODEL_PATH):
            print(f"Model file not found: {MODEL_PATH}")
            return False
        
        # Check file size
        file_size = os.path.getsize(MODEL_PATH)
        print(f"Model file size: {file_size / 1024 / 1024:.2f} MB")
        
        # Try loading model
        model = torch.load(MODEL_PATH, map_location='cpu')
        print("Model loaded successfully")
        
        # Check model structure
        print(f"Model keys: {list(model.keys())}")
        
        return True
    except Exception as e:
        print(f"Model loading error: {e}")
        return False
```

#### Inference Errors
```python
# Debug inference process
def debug_inference(csi_data):
    try:
        # Check input data
        print(f"Input shape: {csi_data.shape}")
        print(f"Input range: {csi_data.min()} to {csi_data.max()}")
        
        # Preprocess data
        processed_data = preprocess_csi_data(csi_data)
        print(f"Processed shape: {processed_data.shape}")
        
        # Run inference
        with torch.no_grad():
            predictions = model(processed_data)
            print(f"Predictions shape: {predictions.shape}")
            print(f"Predictions: {predictions}")
        
        return predictions
    except Exception as e:
        print(f"Inference error: {e}")
        return None
```

## Mobile App Troubleshooting

### 1. Connection Issues

#### API Connection Failed
```dart
// Check network connectivity
Future<bool> checkNetworkConnectivity() async {
  try {
    final result = await InternetAddress.lookup('api.wifi-sense.com');
    return result.isNotEmpty && result[0].rawAddress.isNotEmpty;
  } on SocketException catch (_) {
    return false;
  }
}

// Handle connection errors
Future<Response> makeApiCall(String endpoint) async {
  try {
    final response = await http.get(
      Uri.parse('$baseUrl$endpoint'),
      headers: {'Authorization': 'Bearer $token'},
    );
    
    if (response.statusCode == 200) {
      return response;
    } else {
      throw Exception('API call failed: ${response.statusCode}');
    }
  } catch (e) {
    print('API call error: $e');
    rethrow;
  }
}
```

#### Authentication Issues
```dart
// Check token validity
Future<bool> isTokenValid() async {
  try {
    final response = await http.get(
      Uri.parse('$baseUrl/auth/verify'),
      headers: {'Authorization': 'Bearer $token'},
    );
    return response.statusCode == 200;
  } catch (e) {
    return false;
  }
}

// Refresh token
Future<void> refreshToken() async {
  try {
    final response = await http.post(
      Uri.parse('$baseUrl/auth/refresh'),
      headers: {'Authorization': 'Bearer $refreshToken'},
    );
    
    if (response.statusCode == 200) {
      final data = json.decode(response.body);
      token = data['access_token'];
      await saveToken(token);
    }
  } catch (e) {
    print('Token refresh failed: $e');
    // Redirect to login
  }
}
```

### 2. UI Issues

#### App Crashes
```dart
// Add error boundaries
class ErrorBoundary extends StatefulWidget {
  final Widget child;
  
  const ErrorBoundary({Key? key, required this.child}) : super(key: key);
  
  @override
  _ErrorBoundaryState createState() => _ErrorBoundaryState();
}

class _ErrorBoundaryState extends State<ErrorBoundary> {
  bool hasError = false;
  
  @override
  Widget build(BuildContext context) {
    if (hasError) {
      return ErrorWidget('Something went wrong');
    }
    
    return widget.child;
  }
  
  @override
  void initState() {
    super.initState();
    FlutterError.onError = (FlutterErrorDetails details) {
      setState(() {
        hasError = true;
      });
    };
  }
}
```

#### Performance Issues
```dart
// Optimize list rendering
class ActivityList extends StatelessWidget {
  final List<Activity> activities;
  
  const ActivityList({Key? key, required this.activities}) : super(key: key);
  
  @override
  Widget build(BuildContext context) {
    return ListView.builder(
      itemCount: activities.length,
      itemBuilder: (context, index) {
        return ActivityCard(activity: activities[index]);
      },
    );
  }
}

// Use const constructors
class ActivityCard extends StatelessWidget {
  final Activity activity;
  
  const ActivityCard({Key? key, required this.activity}) : super(key: key);
  
  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        title: Text(activity.activity),
        subtitle: Text('${(activity.confidence * 100).toInt()}%'),
      ),
    );
  }
}
```

## Network Issues

### 1. WiFi Connectivity

#### Signal Strength Issues
```bash
# Check WiFi signal strength
iwconfig wlan0

# Check for interference
sudo iwlist wlan0 scan | grep -E "ESSID|Quality|Frequency"

# Test network speed
speedtest-cli
```

#### Router Configuration
```bash
# Check router logs
tail -f /var/log/syslog | grep -i wifi

# Check DHCP leases
cat /var/lib/dhcp/dhcpd.leases

# Check firewall rules
sudo ufw status
```

### 2. API Server Connectivity

#### Port Issues
```bash
# Check if port is open
netstat -tlnp | grep :5000

# Check firewall rules
sudo ufw status numbered

# Test port connectivity
telnet localhost 5000
```

#### SSL Certificate Issues
```bash
# Check SSL certificate
openssl s_client -connect api.wifi-sense.com:443

# Check certificate expiration
echo | openssl s_client -connect api.wifi-sense.com:443 2>/dev/null | openssl x509 -noout -dates
```

## Performance Issues

### 1. System Performance

#### CPU Usage
```bash
# Monitor CPU usage
top -p $(pgrep -f wifi_sense)

# Check for CPU bottlenecks
perf top -p $(pgrep -f wifi_sense)

# Profile Python code
python -m cProfile wifi_sense_web_api.py
```

#### Memory Usage
```bash
# Monitor memory usage
ps aux | grep wifi_sense

# Check for memory leaks
valgrind --tool=memcheck python wifi_sense_web_api.py

# Monitor memory over time
watch -n 1 'ps aux | grep wifi_sense | head -5'
```

### 2. Database Performance

#### Query Optimization
```sql
-- Check slow queries
SELECT query, mean_time, calls, total_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;

-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM activities 
WHERE device_id = 'esp32_001' 
AND timestamp > NOW() - INTERVAL '1 hour';

-- Check index usage
SELECT schemaname, tablename, attname, n_distinct, correlation
FROM pg_stats
WHERE tablename = 'activities';
```

#### Connection Pooling
```python
# Monitor connection pool
def monitor_connection_pool():
    pool = engine.pool
    print(f"Pool size: {pool.size()}")
    print(f"Checked out: {pool.checkedout()}")
    print(f"Overflow: {pool.overflow()}")
    print(f"Checked in: {pool.checkedin()}")
```

## Debugging Tools

### 1. Logging

#### Structured Logging
```python
import logging
import json
from datetime import datetime

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('wifi_sense.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Use structured logging
def log_activity(activity_data):
    logger.info("Activity logged", extra={
        'device_id': activity_data['device_id'],
        'activity': activity_data['activity'],
        'confidence': activity_data['confidence'],
        'timestamp': datetime.now().isoformat()
    })
```

#### ESP32 Logging
```cpp
// Configure ESP32 logging
void setupLogging() {
    Serial.begin(115200);
    esp_log_level_set("*", ESP_LOG_DEBUG);
    esp_log_level_set("wifi", ESP_LOG_INFO);
    esp_log_level_set("csi", ESP_LOG_DEBUG);
}

// Use ESP_LOG for logging
void processCSIData(wifi_csi_info_t *csi_info) {
    ESP_LOGD(TAG, "Processing CSI data, length: %d", csi_info->len);
    
    if (csi_info->len < 28) {
        ESP_LOGW(TAG, "CSI data too short: %d", csi_info->len);
        return;
    }
    
    ESP_LOGI(TAG, "CSI data processed successfully");
}
```

### 2. Monitoring

#### System Monitoring
```bash
# Install monitoring tools
sudo apt install htop iotop nethogs

# Monitor system resources
htop
iotop
nethogs

# Monitor disk usage
df -h
du -sh /var/log/wifi_sense/
```

#### Application Monitoring
```python
# Add health check endpoints
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'database': check_database_connection(),
        'redis': check_redis_connection(),
        'memory_usage': get_memory_usage(),
        'cpu_usage': get_cpu_usage()
    })

def check_database_connection():
    try:
        conn = get_database_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1;")
        return "connected"
    except Exception as e:
        return f"error: {str(e)}"
```

## Maintenance Procedures

### 1. Daily Maintenance

#### Log Rotation
```bash
# Configure logrotate
sudo nano /etc/logrotate.d/wifi-sense

# Logrotate configuration
/var/log/wifi_sense/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 wifi-sense wifi-sense
    postrotate
        systemctl reload wifi-sense-api
    endscript
}
```

#### Database Maintenance
```sql
-- Daily database maintenance
VACUUM ANALYZE activities;
VACUUM ANALYZE devices;

-- Check database size
SELECT pg_size_pretty(pg_database_size('wifi_sense_db'));

-- Check table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### 2. Weekly Maintenance

#### System Updates
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Update Python packages
pip install --upgrade -r requirements.txt

# Update Node.js packages
npm update
```

#### Performance Analysis
```bash
# Analyze system performance
sar -u 1 60 > cpu_usage.log
sar -r 1 60 > memory_usage.log
sar -n DEV 1 60 > network_usage.log

# Analyze database performance
psql -U wifi_sense_user -d wifi_sense_db -c "
SELECT 
    query,
    mean_time,
    calls,
    total_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
"
```

### 3. Monthly Maintenance

#### Security Updates
```bash
# Check for security updates
sudo apt list --upgradable | grep -i security

# Update SSL certificates
sudo certbot renew

# Check for vulnerabilities
sudo apt audit
```

#### Data Archival
```sql
-- Archive old data
CREATE TABLE activities_archive (LIKE activities);

INSERT INTO activities_archive
SELECT * FROM activities
WHERE timestamp < NOW() - INTERVAL '6 months';

DELETE FROM activities
WHERE timestamp < NOW() - INTERVAL '6 months';

-- Create index on archive table
CREATE INDEX idx_activities_archive_timestamp 
ON activities_archive(timestamp);
```

---

*Last Updated: January 7, 2025*
*Version: 1.0*
*Status: Troubleshooting Guide Complete*
