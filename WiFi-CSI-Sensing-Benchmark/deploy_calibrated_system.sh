#!/bin/bash

# WiFi-CSI Calibrated System Deployment Script
# ============================================

echo "🏠 WiFi-CSI Calibrated System Deployment"
echo "========================================"

# Check if we're in the right directory
if [ ! -f "wifi_sense_room_calibration_server.py" ]; then
    echo "❌ Error: Please run this script from the WiFi-CSI-Sensing-Benchmark directory"
    exit 1
fi

echo "📋 Deployment Steps:"
echo "1. ✅ Room calibration server code (fixed JSON serialization)"
echo "2. ✅ ESP32 calibrated client code created"
echo "3. 🔄 Starting room calibration server..."

# Kill any existing servers
echo "🛑 Stopping existing servers..."
pkill -f "wifi_sense_.*server"
sleep 2

# Start the room calibration server
echo "🚀 Starting room calibration server on port 5003..."
python3 wifi_sense_room_calibration_server.py &
SERVER_PID=$!

# Wait for server to start
echo "⏳ Waiting for server to initialize..."
sleep 5

# Test server connectivity
echo "🔍 Testing server connectivity..."
if curl -s http://localhost:5003/ > /dev/null; then
    echo "✅ Room calibration server is running on port 5003"
else
    echo "❌ Server failed to start"
    kill $SERVER_PID 2>/dev/null
    exit 1
fi

# Test calibration status endpoint
echo "🔍 Testing calibration status endpoint..."
if curl -s http://localhost:5003/api/v1/calibration/status > /dev/null; then
    echo "✅ Calibration status endpoint working"
else
    echo "❌ Calibration status endpoint failed"
fi

echo ""
echo "🎯 System Status:"
echo "=================="
echo "✅ Room calibration server: Running on port 5003"
echo "📁 ESP32 client code: wifi_sense_esp32/wifi_sense_esp32_calibrated/"
echo "🔗 Server URL: http://localhost:5003"
echo "📊 Calibration status: http://localhost:5003/api/v1/calibration/status"
echo ""

echo "📱 Next Steps:"
echo "=============="
echo "1. Open Arduino IDE"
echo "2. Load: wifi_sense_esp32/wifi_sense_esp32_calibrated/wifi_sense_esp32_calibrated.ino"
echo "3. Upload to your ESP32-C6"
echo "4. Monitor Serial output for calibration status"
echo ""

echo "🏠 Expected ESP32 Output:"
echo "========================="
echo "📈 CSI Sample #10 | Avg Amplitude: 20.3 | Calibrated: ✅"
echo "📈 CSI Sample #20 | Avg Amplitude: 19.9 | Calibrated: ✅"
echo ""

echo "🔧 Troubleshooting:"
echo "==================="
echo "• If ESP32 shows 'Calibrated: ❌', check if calibration data is loaded"
echo "• Load calibration with: curl -X POST http://localhost:5003/api/v1/calibration/load -H 'Content-Type: application/json' -d '{\"filename\":\"room_calibration_20250707_163658.json\"}'"
echo "• Check ESP32 IP and server IP match in the Arduino code"
echo ""

echo "💡 The ESP32 will now show calibration status in CSI samples!"
echo "   When properly connected, you'll see 'Calibrated: ✅' instead of 'Calibrated: ❌'"

# Keep the script running and show server logs
echo ""
echo "📋 Room Calibration Server Logs:"
echo "================================"
echo "Press Ctrl+C to stop the server"
echo ""

# Follow the server process
wait $SERVER_PID 