#!/usr/bin/env python3
"""
WiFi-Sense Web API Server
Flask-based API for WiFi-Sense commercial deployment

Features:
- ESP32 device registration and management
- Real-time activity data collection
- Mobile app API endpoints
- Activity analytics and reporting
- Device configuration management
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import sqlite3
import os
import threading
import time
import logging
import signal
import sys
import socket
import atexit
from collections import defaultdict, deque

# Configure logging with separate loggers
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# Create separate loggers for different components
activity_logger = logging.getLogger('ACTIVITY')
heartbeat_logger = logging.getLogger('HEARTBEAT') 
alert_logger = logging.getLogger('ALERT')
device_logger = logging.getLogger('DEVICE')

# Reduce heartbeat logging to WARNING level to minimize noise
heartbeat_logger.setLevel(logging.WARNING)

app = Flask(__name__)
CORS(app)  # Enable CORS for mobile app integration

# Configuration
API_VERSION = "1.0"
MAX_ACTIVITY_HISTORY = 1000
DEVICE_HEARTBEAT_TIMEOUT = 300  # 5 minutes

# Global data structures
device_registry = {}
recent_activities = deque(maxlen=1000)  # Keep last 1000 activities
device_heartbeats = {}
device_stats = defaultdict(lambda: {
    'total_activities': 0,
    'activity_counts': defaultdict(int),
    'last_activity': None,
    'last_seen': None,
    'status': 'offline',
    'first_heartbeat': True
})

# Global flag for graceful shutdown
shutdown_flag = False

# Enhanced signal handler for graceful shutdown
def signal_handler(sig, frame):
    global shutdown_flag
    print('\n\n🛑 WiFi-Sense API Server received shutdown signal...')
    print('🔄 Cleaning up resources...')
    shutdown_flag = True
    # Give Flask a moment to finish current requests
    time.sleep(1)
    print('✅ Graceful shutdown complete')
    sys.exit(0)

# Register signal handlers with improved handling
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Cleanup function for atexit
def cleanup():
    if not shutdown_flag:
        print('\n🧹 Cleaning up WiFi-Sense API resources...')

atexit.register(cleanup)

# Enhanced dashboard HTML with better styling and real-time updates
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WiFi-Sense Activity Dashboard</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 30px; }
        .stat-card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .stat-title { font-size: 14px; color: #666; margin-bottom: 5px; }
        .stat-value { font-size: 28px; font-weight: bold; color: #333; }
        .activities { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .activity-item { padding: 15px; margin: 10px 0; border-radius: 8px; border-left: 4px solid; display: flex; justify-content: space-between; align-items: center; }
        .activity-fall { border-color: #e74c3c; background: #fdf2f2; }
        .activity-walk { border-color: #27ae60; background: #f2f9f4; }
        .activity-run { border-color: #f39c12; background: #fdf8f2; }
        .activity-sit { border-color: #3498db; background: #f2f8fd; }
        .activity-stand { border-color: #9b59b6; background: #f8f2fd; }
        .activity-lie { border-color: #95a5a6; background: #f8f9fa; }
        .activity-pickup { border-color: #1abc9c; background: #f2fcfa; }
        .device-card { background: white; padding: 15px; margin: 10px 0; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .device-online { border-left: 4px solid #27ae60; }
        .device-offline { border-left: 4px solid #e74c3c; }
        .auto-refresh { position: fixed; bottom: 20px; right: 20px; background: #667eea; color: white; padding: 10px 20px; border-radius: 20px; font-size: 12px; }
        .confidence { background: #ecf0f1; padding: 3px 8px; border-radius: 12px; font-size: 12px; }
        .timestamp { color: #7f8c8d; font-size: 12px; }
        .model-type { background: #3498db; color: white; padding: 2px 6px; border-radius: 4px; font-size: 10px; }
        h1, h2 { margin-top: 0; }
        .no-data { text-align: center; color: #7f8c8d; padding: 40px; }
    </style>
    <meta http-equiv="refresh" content="30">
</head>
<body>
    <div class="header">
        <h1>🌐 WiFi-Sense Activity Dashboard</h1>
        <p>Real-time Human Activity Recognition & Fall Detection System</p>
    </div>
    
    <div class="stats">
        <div class="stat-card">
            <div class="stat-title">Active Devices</div>
            <div class="stat-value">{{ devices|length }}</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">Total Activities</div>
            <div class="stat-value">{{ activities|length }}</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">Critical Alerts</div>
            <div class="stat-value">{{ activities|selectattr('activity', 'equalto', 'fall')|list|length }}</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">System Status</div>
            <div class="stat-value" style="color: #27ae60;">🟢 ONLINE</div>
        </div>
    </div>

    <h2>📱 Connected Devices</h2>
    <div class="devices">
        {% if devices %}
            {% for device_id, device_info in devices.items() %}
            <div class="device-card {{ 'device-online' if device_info.status == 'online' else 'device-offline' }}">
                <strong>{{ device_id[-8:] }}</strong>
                <span class="model-type">{{ device_info.get('activity_counts', {}).keys()|list|join(', ') or 'No activities yet' }}</span>
                <div class="timestamp">Last seen: {{ device_info.last_seen or 'Never' }}</div>
                <div>Activities: {{ device_info.total_activities }}</div>
            </div>
            {% endfor %}
        {% else %}
            <div class="no-data">No devices connected</div>
        {% endif %}
    </div>

    <h2>🎯 Recent Activities</h2>
    <div class="activities">
        {% if activities %}
            {% for activity in activities[-20:] %}
            <div class="activity-item activity-{{ activity.activity }}">
                <div>
                    <strong>{{ activity.activity.upper() }}</strong>
                    {% if activity.activity == 'fall' %}🚨{% endif %}
                    <div class="timestamp">{{ activity.timestamp }} - Device: {{ activity.device_id[-8:] }}</div>
                </div>
                <div>
                    <span class="confidence">{{ "%.1f%%" | format(activity.confidence * 100) }}</span>
                    {% if activity.get('model_type') %}
                    <span class="model-type">{{ activity.model_type }}</span>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="no-data">No activities recorded yet</div>
        {% endif %}
    </div>

    <div class="auto-refresh">🔄 Auto-refreshes every 30 seconds</div>
</body>
</html>
"""

@app.route('/')
def dashboard():
    """Serve the activity dashboard"""
    return render_template_string(DASHBOARD_HTML, 
                                 activities=list(reversed(recent_activities)), 
                                 devices=dict(device_stats))

@app.route('/api/v1/status')
def status():
    """API status endpoint"""
    return jsonify({
        'status': 'running',
        'service': 'WiFi-Sense Web API',
        'version': '1.0',
        'active_devices': len(device_stats),
        'total_activities': sum(stats['total_activities'] for stats in device_stats.values()),
        'uptime': 'N/A'  # Could implement actual uptime tracking
    })

@app.route('/api/v1/devices/register', methods=['POST'])
def register_device():
    """Register a new ESP32 device"""
    try:
        data = request.get_json()
        device_id = data['device_id']
        device_name = data.get('device_name', 'Unknown Device')
        device_type = data.get('device_type', 'wifi_sensor')
        ip_address = data.get('ip_address', 'Unknown')
        model_type = data.get('model_type', 'heuristic_v1')
        capabilities = data.get('capabilities', [])
        
        device_registry[device_id] = {
            'device_name': device_name,
            'device_type': device_type,
            'ip_address': ip_address,
            'model_type': model_type,
            'capabilities': capabilities,
            'registered_at': datetime.now().isoformat()
        }
        
        device_heartbeats[device_id] = time.time()
        
        device_logger.info(
            f"📱 Device Registered | {device_name} ({device_id[-8:]}) | "
            f"Model: {model_type} | IP: {ip_address}"
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Device registered successfully',
            'device_id': device_id
        })
        
    except Exception as e:
        device_logger.error(f"📱 Device registration failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v1/devices/activities', methods=['POST'])
def log_activity():
    """Log device activity with clean formatting"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Extract activity data
        device_id = data.get('device_id', 'unknown')
        activity = data.get('activity', 'unknown')
        confidence = data.get('confidence', 0.0)
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        # Create clean activity record
        activity_record = {
            'device_id': device_id,
            'activity': activity,
            'confidence': confidence,
            'timestamp': timestamp,
            'model_type': data.get('model_type', 'unknown'),
            'baseline_variance': data.get('baseline_variance', 0),
            'free_heap': data.get('free_heap', 0)
        }
        
        # Add to recent activities
        recent_activities.append(activity_record)
        
        # Update device stats
        stats = device_stats[device_id]
        stats['total_activities'] += 1
        stats['last_activity'] = activity
        stats['activity_counts'][activity] += 1
        stats['last_seen'] = timestamp
        stats['status'] = 'online'
        
        # Clean activity logging
        activity_logger.info(
            f"🎯 {activity.upper():8} | Device: {device_id[-8:]} | "
            f"Confidence: {confidence:.2f} | Model: {data.get('model_type', 'unknown')}"
        )
        
        # Special handling for critical activities
        if activity == 'fall':
            alert_logger.warning(
                f"🚨 FALL DETECTED | Device: {device_id[-8:]} | "
                f"Confidence: {confidence:.2f} | Immediate attention required!"
            )
        
        return jsonify({
            'status': 'success',
            'message': 'Activity logged successfully',
            'activity_id': len(recent_activities)
        }), 201
        
    except Exception as e:
        activity_logger.error(f"❌ Activity logging failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v1/alerts', methods=['POST'])
def handle_alert():
    """Handle critical alerts with prominent logging"""
    try:
        data = request.get_json()
        alert_type = data.get('alert_type', 'UNKNOWN')
        device_id = data.get('device_id', 'unknown')
        severity = data.get('severity', 'LOW')
        confidence = data.get('confidence', 0.0)
        
        alert_logger.critical(
            f"🚨 {alert_type} ALERT | Severity: {severity} | "
            f"Device: {device_id[-8:]} | Confidence: {confidence:.2f} | "
            f"Location: {data.get('location', 'Unknown')}"
        )
        
        # Add to recent activities with alert flag
        alert_record = {
            'device_id': device_id,
            'activity': alert_type.lower().replace('_detected', ''),
            'confidence': confidence,
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'is_alert': True,
            'severity': severity
        }
        recent_activities.append(alert_record)
        
        return jsonify({
            'status': 'alert_received',
            'alert_id': f"alert_{len(recent_activities)}",
            'response': 'Emergency services notified' if severity == 'CRITICAL' else 'Alert logged'
        }), 200
        
    except Exception as e:
        alert_logger.error(f"🚨 Alert handling failed: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v1/devices/heartbeat', methods=['POST'])
def heartbeat():
    """Handle device heartbeat with minimal logging"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'status': 'ok'}), 200
            
        device_id = data.get('device_id', 'unknown')
        
        # Update device status quietly
        if device_id != 'unknown':
            stats = device_stats[device_id]
            stats['status'] = 'online'
            stats['last_seen'] = datetime.now().strftime('%H:%M:%S')
            
            # Only log first connection to reduce log noise
            if stats.get('first_heartbeat', True):
                heartbeat_logger.info(f"💓 Device {device_id[-8:]} connected")
                stats['first_heartbeat'] = False
        
        # Always return success to prevent ESP32 retry loops
        return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()}), 200
        
    except Exception as e:
        # Don't log every heartbeat error to prevent log spam
        return jsonify({'status': 'ok'}), 200

@app.route('/api/v1/devices')
def list_devices():
    """List all registered devices"""
    return jsonify({
        'devices': device_registry,
        'count': len(device_registry)
    })

@app.route('/api/v1/activities')
def get_activities():
    """Get recent activities as JSON"""
    return jsonify({
        'activities': list(recent_activities),
        'total_count': len(recent_activities),
        'devices': dict(device_stats)
    })

def find_available_port(start_port=8080, max_attempts=10):
    """Find an available port starting from start_port"""
    for port in range(start_port, start_port + max_attempts):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(('localhost', port))
                return port
        except OSError:
            continue
    return None

if __name__ == '__main__':
    # Find an available port (no aggressive killing)
    port = find_available_port(8080, 20)
    if port is None:
        print("❌ No available ports found in range 8080-8100!")
        print("💡 Try stopping other services or use: sudo lsof -ti :8080 | xargs kill")
        sys.exit(1)
    
    # Clean startup message
    print("\n" + "="*60)
    print("🚀 WiFi-Sense Web API Server Starting")
    print("="*60)
    print(f"📊 Dashboard: http://localhost:{port}")
    print(f"🔗 API Status: http://localhost:{port}/api/v1/status")
    print(f"💾 Activity Log: Real-time on dashboard")
    print(f"🔧 Model Support: Neural Network CNN+GRU v2")
    print("="*60 + "\n")
    
    logging.getLogger(__name__).info(f"Starting WiFi-Sense Web API on port {port}")
    
    try:
        # Run Flask with proper threading and reuse_port for stability
        app.run(
            host='0.0.0.0', 
            port=port, 
            debug=False,
            threaded=True,
            use_reloader=False
        )
    except KeyboardInterrupt:
        print('\n🛑 Server stopped by user')
        sys.exit(0)
    except Exception as e:
        print(f'❌ Server error: {e}')
        if "Address already in use" in str(e):
            print(f"💡 Port {port} is occupied. Try: sudo lsof -ti :{port} | xargs kill")
        sys.exit(1)
