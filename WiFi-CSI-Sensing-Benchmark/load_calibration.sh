#!/bin/bash

# Load Existing Calibration Data
# ==============================

echo "🔄 Loading existing calibration data..."

# Load the most recent calibration file
curl -X POST http://localhost:5003/api/v1/calibration/load \
     -H "Content-Type: application/json" \
     -d '{"filename":"room_calibration_20250707_163658.json"}'

echo ""
echo "✅ Calibration data loaded!"
echo "🏠 ESP32 should now show 'Calibrated: ✅' in CSI samples" 