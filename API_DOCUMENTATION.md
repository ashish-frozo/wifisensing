# WiFi-Sense API Documentation

## Table of Contents
1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Base URL](#base-url)
4. [Error Handling](#error-handling)
5. [Device Management API](#device-management-api)
6. [Activity API](#activity-api)
7. [Inference API](#inference-api)
8. [Monitoring API](#monitoring-api)
9. [WebSocket API](#websocket-api)
10. [SDK Examples](#sdk-examples)

## Overview

The WiFi-Sense API provides RESTful endpoints for device management, activity monitoring, and real-time inference. The API follows REST conventions and returns JSON responses.

### API Version
- **Current Version**: v1
- **Base URL**: `https://api.wifi-sense.com/v1`
- **Content-Type**: `application/json`

## Authentication

### API Key Authentication
```http
Authorization: Bearer <your-api-key>
```

### JWT Token Authentication
```http
Authorization: Bearer <jwt-token>
```

### Device Authentication
```http
X-Device-ID: <device-id>
X-Device-Secret: <device-secret>
```

## Base URL

### Production
```
https://api.wifi-sense.com/v1
```

### Staging
```
https://staging-api.wifi-sense.com/v1
```

### Development
```
http://localhost:5000/api/v1
```

## Error Handling

### Error Response Format
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "field": "device_id",
      "reason": "Required field missing"
    }
  },
  "timestamp": "2025-01-07T10:30:00Z",
  "request_id": "req_123456789"
}
```

### HTTP Status Codes
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

## Device Management API

### Register Device
Register a new ESP32 device with the system.

```http
POST /devices/register
```

#### Request Body
```json
{
  "device_id": "esp32_001",
  "device_name": "Living Room Sensor",
  "device_type": "wifi_sensor",
  "ip_address": "192.168.1.100",
  "model_type": "cnn_gru_v2",
  "capabilities": [
    "activity_detection",
    "fall_detection",
    "csi_sensing"
  ],
  "location": {
    "room": "Living Room",
    "floor": 1,
    "coordinates": {
      "x": 10.5,
      "y": 15.2
    }
  }
}
```

#### Response
```json
{
  "status": "success",
  "device_id": "esp32_001",
  "message": "Device registered successfully",
  "device_info": {
    "device_name": "Living Room Sensor",
    "status": "online",
    "registered_at": "2025-01-07T10:30:00Z",
    "api_endpoints": {
      "activities": "/api/v1/devices/activities",
      "heartbeat": "/api/v1/devices/heartbeat",
      "configuration": "/api/v1/devices/esp32_001/config"
    }
  }
}
```

### Get Device List
Retrieve list of all registered devices.

```http
GET /devices
```

#### Query Parameters
- `status` (optional): Filter by device status (`online`, `offline`)
- `device_type` (optional): Filter by device type
- `limit` (optional): Number of devices to return (default: 50)
- `offset` (optional): Number of devices to skip (default: 0)

#### Response
```json
{
  "devices": [
    {
      "device_id": "esp32_001",
      "device_name": "Living Room Sensor",
      "device_type": "wifi_sensor",
      "status": "online",
      "last_seen": "2025-01-07T10:30:00Z",
      "total_activities": 1250,
      "location": "Living Room"
    }
  ],
  "total_count": 1,
  "limit": 50,
  "offset": 0
}
```

### Get Device Details
Get detailed information about a specific device.

```http
GET /devices/{device_id}
```

#### Response
```json
{
  "device_id": "esp32_001",
  "device_name": "Living Room Sensor",
  "device_type": "wifi_sensor",
  "ip_address": "192.168.1.100",
  "model_type": "cnn_gru_v2",
  "capabilities": [
    "activity_detection",
    "fall_detection",
    "csi_sensing"
  ],
  "status": "online",
  "last_seen": "2025-01-07T10:30:00Z",
  "registered_at": "2025-01-01T00:00:00Z",
  "statistics": {
    "total_activities": 1250,
    "activities_today": 45,
    "uptime_percentage": 99.8,
    "last_activity": {
      "activity": "walk",
      "confidence": 0.92,
      "timestamp": "2025-01-07T10:25:00Z"
    }
  }
}
```

### Update Device Configuration
Update device configuration settings.

```http
PUT /devices/{device_id}/config
```

#### Request Body
```json
{
  "confidence_threshold": 0.7,
  "inference_interval": 200,
  "csi_sample_rate": 100,
  "alert_settings": {
    "fall_detection": true,
    "emergency_contacts": ["+1234567890"],
    "alert_cooldown": 300
  }
}
```

#### Response
```json
{
  "status": "success",
  "message": "Device configuration updated",
  "config": {
    "confidence_threshold": 0.7,
    "inference_interval": 200,
    "csi_sample_rate": 100,
    "alert_settings": {
      "fall_detection": true,
      "emergency_contacts": ["+1234567890"],
      "alert_cooldown": 300
    },
    "updated_at": "2025-01-07T10:30:00Z"
  }
}
```

## Activity API

### Log Activity
Log a detected activity from a device.

```http
POST /devices/activities
```

#### Request Body
```json
{
  "device_id": "esp32_001",
  "activity": "walk",
  "confidence": 0.92,
  "timestamp": "2025-01-07T10:30:00Z",
  "model_type": "cnn_gru_v2",
  "location": "Living Room",
  "metadata": {
    "csi_variance": 0.15,
    "free_heap": 45000,
    "inference_time": 85
  }
}
```

#### Response
```json
{
  "status": "success",
  "message": "Activity logged successfully",
  "activity_id": "act_123456789",
  "activity": {
    "id": "act_123456789",
    "device_id": "esp32_001",
    "activity": "walk",
    "confidence": 0.92,
    "timestamp": "2025-01-07T10:30:00Z",
    "location": "Living Room"
  }
}
```

### Get Activities
Retrieve activity history with filtering and pagination.

```http
GET /activities
```

#### Query Parameters
- `device_id` (optional): Filter by device ID
- `activity` (optional): Filter by activity type
- `start_date` (optional): Start date (ISO 8601)
- `end_date` (optional): End date (ISO 8601)
- `confidence_min` (optional): Minimum confidence threshold
- `limit` (optional): Number of activities to return (default: 100)
- `offset` (optional): Number of activities to skip (default: 0)

#### Response
```json
{
  "activities": [
    {
      "id": "act_123456789",
      "device_id": "esp32_001",
      "activity": "walk",
      "confidence": 0.92,
      "timestamp": "2025-01-07T10:30:00Z",
      "location": "Living Room",
      "model_type": "cnn_gru_v2"
    }
  ],
  "total_count": 1250,
  "limit": 100,
  "offset": 0,
  "filters": {
    "device_id": "esp32_001",
    "start_date": "2025-01-01T00:00:00Z",
    "end_date": "2025-01-07T23:59:59Z"
  }
}
```

### Get Activity Statistics
Get aggregated statistics for activities.

```http
GET /activities/statistics
```

#### Query Parameters
- `device_id` (optional): Filter by device ID
- `start_date` (optional): Start date (ISO 8601)
- `end_date` (optional): End date (ISO 8601)
- `group_by` (optional): Group by time period (`hour`, `day`, `week`)

#### Response
```json
{
  "statistics": {
    "total_activities": 1250,
    "activity_counts": {
      "walk": 450,
      "sit": 300,
      "stand": 250,
      "fall": 5,
      "lie": 200,
      "run": 45
    },
    "confidence_stats": {
      "average": 0.85,
      "min": 0.25,
      "max": 0.99
    },
    "time_series": [
      {
        "timestamp": "2025-01-07T10:00:00Z",
        "walk": 15,
        "sit": 8,
        "stand": 5
      }
    ]
  },
  "period": {
    "start_date": "2025-01-01T00:00:00Z",
    "end_date": "2025-01-07T23:59:59Z",
    "group_by": "hour"
  }
}
```

## Inference API

### Real-time Inference
Perform real-time activity inference on CSI data.

```http
POST /inference
```

#### Request Body
```json
{
  "device_id": "esp32_001",
  "csi_data": [0.1, 0.2, 0.15, ...],
  "model_type": "cnn_gru",
  "preprocessing": {
    "normalize": true,
    "window_size": 32
  }
}
```

#### Response
```json
{
  "prediction": {
    "activity": "walk",
    "confidence": 0.92,
    "class_probabilities": {
      "fall": 0.01,
      "lie": 0.02,
      "pickup": 0.05,
      "run": 0.15,
      "sit": 0.10,
      "stand": 0.20,
      "walk": 0.92
    }
  },
  "model_info": {
    "model_type": "cnn_gru",
    "version": "v2.1",
    "inference_time": 85
  },
  "timestamp": "2025-01-07T10:30:00Z"
}
```

### Batch Inference
Process multiple CSI samples in batch.

```http
POST /inference/batch
```

#### Request Body
```json
{
  "device_id": "esp32_001",
  "samples": [
    {
      "csi_data": [0.1, 0.2, 0.15, ...],
      "timestamp": "2025-01-07T10:30:00Z"
    },
    {
      "csi_data": [0.12, 0.18, 0.20, ...],
      "timestamp": "2025-01-07T10:30:01Z"
    }
  ],
  "model_type": "cnn_gru"
}
```

#### Response
```json
{
  "predictions": [
    {
      "activity": "walk",
      "confidence": 0.92,
      "timestamp": "2025-01-07T10:30:00Z"
    },
    {
      "activity": "run",
      "confidence": 0.88,
      "timestamp": "2025-01-07T10:30:01Z"
    }
  ],
  "batch_info": {
    "total_samples": 2,
    "processing_time": 150,
    "model_type": "cnn_gru"
  }
}
```

## Monitoring API

### Health Check
Check system health and status.

```http
GET /health
```

#### Response
```json
{
  "status": "healthy",
  "timestamp": "2025-01-07T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "database": "connected",
    "redis": "connected",
    "inference_server": "connected"
  },
  "metrics": {
    "uptime": 86400,
    "total_requests": 125000,
    "active_devices": 5,
    "memory_usage": "45%",
    "cpu_usage": "25%"
  }
}
```

### Device Heartbeat
Device health monitoring endpoint.

```http
POST /devices/heartbeat
```

#### Request Body
```json
{
  "device_id": "esp32_001",
  "status": "online",
  "timestamp": "2025-01-07T10:30:00Z",
  "metrics": {
    "free_heap": 45000,
    "uptime": 3600,
    "wifi_rssi": -45,
    "csi_samples_collected": 3200,
    "inference_count": 100
  }
}
```

#### Response
```json
{
  "status": "ok",
  "server_timestamp": "2025-01-07T10:30:00Z",
  "device_status": "online",
  "next_heartbeat": 30
}
```

### System Metrics
Get system performance metrics.

```http
GET /metrics
```

#### Response
```json
{
  "system": {
    "uptime": 86400,
    "memory_usage": 0.45,
    "cpu_usage": 0.25,
    "disk_usage": 0.30
  },
  "api": {
    "total_requests": 125000,
    "requests_per_minute": 150,
    "average_response_time": 85,
    "error_rate": 0.01
  },
  "devices": {
    "total_devices": 5,
    "online_devices": 4,
    "offline_devices": 1,
    "total_activities": 1250
  },
  "inference": {
    "total_inferences": 5000,
    "average_inference_time": 85,
    "model_accuracy": 0.9066
  }
}
```

## WebSocket API

### Real-time Activity Updates
WebSocket connection for real-time activity notifications.

```javascript
// Connect to WebSocket
const ws = new WebSocket('wss://api.wifi-sense.com/ws/activities');

// Authentication
ws.onopen = function() {
    ws.send(JSON.stringify({
        type: 'auth',
        token: 'your-jwt-token'
    }));
};

// Listen for activity updates
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    
    switch(data.type) {
        case 'activity_detected':
            handleActivityUpdate(data.activity);
            break;
        case 'device_status':
            handleDeviceStatus(data.device);
            break;
        case 'alert':
            handleAlert(data.alert);
            break;
    }
};
```

#### Message Types

##### Activity Detected
```json
{
  "type": "activity_detected",
  "activity": {
    "device_id": "esp32_001",
    "activity": "walk",
    "confidence": 0.92,
    "timestamp": "2025-01-07T10:30:00Z",
    "location": "Living Room"
  }
}
```

##### Device Status Update
```json
{
  "type": "device_status",
  "device": {
    "device_id": "esp32_001",
    "status": "online",
    "last_seen": "2025-01-07T10:30:00Z"
  }
}
```

##### Alert Notification
```json
{
  "type": "alert",
  "alert": {
    "alert_type": "FALL_DETECTED",
    "severity": "CRITICAL",
    "device_id": "esp32_001",
    "confidence": 0.95,
    "timestamp": "2025-01-07T10:30:00Z",
    "location": "Living Room"
  }
}
```

## SDK Examples

### Python SDK
```python
from wifi_sense_sdk import WiFiSenseClient

# Initialize client
client = WiFiSenseClient(
    api_key="your-api-key",
    base_url="https://api.wifi-sense.com/v1"
)

# Register device
device = client.devices.register({
    "device_id": "esp32_001",
    "device_name": "Living Room Sensor",
    "device_type": "wifi_sensor"
})

# Log activity
activity = client.activities.log({
    "device_id": "esp32_001",
    "activity": "walk",
    "confidence": 0.92
})

# Get activities
activities = client.activities.list(
    device_id="esp32_001",
    limit=100
)

# Real-time updates
def on_activity(activity):
    print(f"Activity detected: {activity['activity']}")

client.websocket.connect(on_activity)
```

### JavaScript SDK
```javascript
import WiFiSenseClient from 'wifi-sense-sdk';

// Initialize client
const client = new WiFiSenseClient({
    apiKey: 'your-api-key',
    baseUrl: 'https://api.wifi-sense.com/v1'
});

// Register device
const device = await client.devices.register({
    device_id: 'esp32_001',
    device_name: 'Living Room Sensor',
    device_type: 'wifi_sensor'
});

// Log activity
const activity = await client.activities.log({
    device_id: 'esp32_001',
    activity: 'walk',
    confidence: 0.92
});

// Get activities
const activities = await client.activities.list({
    device_id: 'esp32_001',
    limit: 100
});

// Real-time updates
client.websocket.on('activity_detected', (activity) => {
    console.log('Activity detected:', activity.activity);
});
```

### ESP32 C++ SDK
```cpp
#include "WiFiSenseClient.h"

// Initialize client
WiFiSenseClient client("your-api-key", "https://api.wifi-sense.com/v1");

// Register device
DeviceInfo device;
device.device_id = "esp32_001";
device.device_name = "Living Room Sensor";
device.device_type = "wifi_sensor";

if (client.registerDevice(device)) {
    Serial.println("Device registered successfully");
}

// Log activity
ActivityData activity;
activity.device_id = "esp32_001";
activity.activity = "walk";
activity.confidence = 0.92;
activity.timestamp = millis();

if (client.logActivity(activity)) {
    Serial.println("Activity logged successfully");
}

// Send heartbeat
HeartbeatData heartbeat;
heartbeat.device_id = "esp32_001";
heartbeat.status = "online";
heartbeat.free_heap = ESP.getFreeHeap();

client.sendHeartbeat(heartbeat);
```

---

*Last Updated: January 7, 2025*
*Version: 1.0*
*Status: API Documentation Complete*
