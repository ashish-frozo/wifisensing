#!/bin/bash

# 🚀 WiFi-CSI High-Accuracy Sensing - Quick Start Script
# =====================================================

echo "🚀 Starting WiFi-CSI High-Accuracy Sensing System"
echo "=================================================="

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check if required packages are installed
echo "📦 Checking dependencies..."
python3 -c "import torch, numpy, flask, flask_cors" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Missing dependencies. Installing..."
    pip install -r requirements_inference_server.txt
fi

# Check if model file exists
if [ ! -f "wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth" ]; then
    echo "❌ Model file not found: wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth"
    echo "   Please ensure the model file is in the current directory."
    exit 1
fi

# Get local IP address
LOCAL_IP=$(ifconfig | grep -Eo 'inet (addr:)?([0-9]*\.){3}[0-9]*' | grep -Eo '([0-9]*\.){3}[0-9]*' | grep -v '127.0.0.1' | head -1)

echo "✅ Dependencies ready"
echo "🌐 Local IP address: $LOCAL_IP"
echo "📡 Server will be available at: http://$LOCAL_IP:5001"
echo ""
echo "📋 NEXT STEPS:"
echo "1. Update ESP32 code with server IP: http://$LOCAL_IP:5001/api/v1/inference"
echo "2. Upload ESP32 client code (wifi_sense_esp32_client.ino)"
echo "3. Monitor real-time activity detection!"
echo ""
echo "🔍 Health check: curl http://localhost:5001/api/v1/health"
echo "🧪 Test inference: curl -X POST http://localhost:5001/api/v1/inference -H 'Content-Type: application/json' -d '{\"csi_data\": [1,2,3,4,5], \"device_id\": \"test\"}'"
echo ""
echo "🚀 Starting high-accuracy inference server..."
echo "=================================================="

# Start the server
python3 wifi_sense_inference_server.py 