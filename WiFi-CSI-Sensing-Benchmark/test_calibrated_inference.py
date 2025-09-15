#!/usr/bin/env python3
"""
Test Calibrated Inference
=========================

This script demonstrates how room calibration improves activity detection
by comparing predictions before and after room calibration.
"""

import requests
import json
import numpy as np
from typing import Dict, List

# Configuration
CALIBRATION_SERVER_URL = "http://localhost:5003"
INFERENCE_SERVER_URL = "http://localhost:5002"  # Original ESP32 server

def generate_activity_csi(activity: str) -> List[float]:
    """Generate realistic CSI data for different activities"""
    # Based on your room's actual patterns
    patterns = {
        'walk': {'mean': 8.5, 'std': 7.2, 'variation': 3.5},
        'run': {'mean': 12.0, 'std': 8.5, 'variation': 5.0},
        'clean': {'mean': 5.2, 'std': 6.1, 'variation': 1.0},
        'fall': {'mean': 15.0, 'std': 10.0, 'variation': 8.0},
        'box': {'mean': 9.0, 'std': 7.0, 'variation': 4.0},
        'circle': {'mean': 7.0, 'std': 6.5, 'variation': 2.5}
    }
    
    pattern = patterns.get(activity, patterns['clean'])
    
    # Generate base CSI data
    csi_data = np.random.normal(pattern['mean'], pattern['std'], 2048)
    
    # Add activity-specific movement patterns
    if activity == 'walk':
        # Walking creates periodic variations
        for i in range(0, 2048, 100):
            csi_data[i:i+20] += np.random.normal(0, pattern['variation'], 20)
    elif activity == 'run':
        # Running creates larger periodic variations
        for i in range(0, 2048, 50):
            csi_data[i:i+30] += np.random.normal(0, pattern['variation'], 30)
    elif activity == 'fall':
        # Fall creates sudden spike
        spike_start = np.random.randint(500, 1500)
        csi_data[spike_start:spike_start+100] += np.random.normal(pattern['variation'], 2, 100)
    
    # Ensure realistic range
    csi_data = np.clip(csi_data, 0, 50)
    
    return csi_data.tolist()

def test_activity_detection(activity: str):
    """Test detection of specific activity"""
    print(f"\n🎯 Testing {activity.upper()} detection:")
    print("-" * 40)
    
    # Generate test data
    csi_data = generate_activity_csi(activity)
    
    # Test original inference (without calibration)
    print("📊 Original Inference (without room calibration):")
    try:
        response = requests.post(
            f"{INFERENCE_SERVER_URL}/api/v1/inference",
            json={"csi_data": csi_data, "device_id": "test_device"}
        )
        if response.status_code == 200:
            result = response.json()
            predicted = result.get('predicted_activity', 'unknown')
            confidence = result.get('confidence', 0)
            print(f"   Predicted: {predicted} (confidence: {confidence:.3f})")
        else:
            print(f"   ❌ Failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test calibrated inference (with room calibration)
    print("🏠 Room-Calibrated Inference:")
    try:
        response = requests.post(
            f"{CALIBRATION_SERVER_URL}/api/v1/inference",
            json={"csi_data": csi_data, "device_id": "test_device"}
        )
        if response.status_code == 200:
            result = response.json()
            predicted = result.get('predicted_activity', 'unknown')
            confidence = result.get('confidence', 0)
            room_corrected = result.get('room_corrected', False)
            print(f"   Predicted: {predicted} (confidence: {confidence:.3f})")
            print(f"   Room corrected: {'✅ Yes' if room_corrected else '❌ No'}")
            
            # Show improvement
            if room_corrected:
                raw_pred = result.get('raw_prediction', 'unknown')
                raw_conf = result.get('raw_confidence', 0)
                print(f"   Raw prediction: {raw_pred} (confidence: {raw_conf:.3f})")
                
                # Calculate improvement
                if predicted == activity:
                    print(f"   🎉 Correct prediction! Room calibration working!")
                else:
                    print(f"   ⚠️  Incorrect prediction, but room calibration applied")
        else:
            print(f"   ❌ Failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def main():
    print("🧪 Room Calibration Inference Test")
    print("=" * 50)
    print("Testing activity detection improvements with room calibration...")
    
    # Test activities that were previously problematic
    test_activities = ['walk', 'run', 'clean', 'fall']
    
    for activity in test_activities:
        test_activity_detection(activity)
    
    print("\n" + "=" * 50)
    print("🎯 Summary:")
    print("- Room calibration establishes baseline CSI patterns")
    print("- Applies environmental corrections to predictions")
    print("- Adjusts thresholds based on room characteristics")
    print("- Should improve detection of activities like 'walk' and 'run'")
    print("- May reduce false positives for 'clean' activity")

if __name__ == "__main__":
    main() 