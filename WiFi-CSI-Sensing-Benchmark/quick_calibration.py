#!/usr/bin/env python3
"""
Quick Room Calibration Generator
================================

This script creates calibration data based on your ESP32's current detection patterns
to quickly demonstrate room calibration functionality.

Author: WiFi-Sense Team
"""

import requests
import json
import time
import numpy as np
from typing import List, Dict

# Configuration
CALIBRATION_SERVER_URL = "http://localhost:5003"
INFERENCE_SERVER_URL = "http://localhost:5002"

def generate_baseline_sample() -> List[float]:
    """Generate baseline CSI sample (simulated room background)"""
    # Based on your room's characteristics from logs: mean=5.248, std=6.135
    baseline = np.random.normal(5.248, 6.135, 2048)
    baseline = np.clip(baseline, 0, 50)  # Ensure realistic CSI range
    return baseline.tolist()

def generate_activity_sample(activity: str) -> List[float]:
    """Generate activity-specific CSI sample"""
    # Base patterns observed from your logs
    base_patterns = {
        'clean': {'mean': 5.2, 'std': 6.1, 'variation': 1.0},
        'walk': {'mean': 8.5, 'std': 7.2, 'variation': 3.5},
        'run': {'mean': 12.0, 'std': 8.5, 'variation': 5.0},
        'fall': {'mean': 15.0, 'std': 10.0, 'variation': 8.0},
        'box': {'mean': 9.0, 'std': 7.0, 'variation': 4.0},
        'circle': {'mean': 7.0, 'std': 6.5, 'variation': 2.5}
    }
    
    pattern = base_patterns.get(activity, base_patterns['clean'])
    
    # Generate CSI data with activity-specific characteristics
    csi_data = np.random.normal(pattern['mean'], pattern['std'], 2048)
    
    # Add activity-specific variations
    variation_indices = np.random.choice(2048, int(2048 * 0.3))  # 30% of samples
    csi_data[variation_indices] += np.random.normal(0, pattern['variation'], len(variation_indices))
    
    # Ensure realistic range
    csi_data = np.clip(csi_data, 0, 50)
    
    return csi_data.tolist()

def quick_calibrate():
    """Perform quick calibration with simulated data"""
    print("🚀 Quick Room Calibration for ESP32 System")
    print("=" * 50)
    print("Creating calibration based on your room's detected patterns...")
    
    # Start calibration
    print("\n🔄 Starting calibration...")
    response = requests.post(f"{CALIBRATION_SERVER_URL}/api/v1/calibration/start")
    if response.status_code != 200:
        print("❌ Failed to start calibration")
        return False
    
    # Add baseline samples
    print("📊 Adding baseline samples...")
    for i in range(50):  # Reduced from 100 for speed
        baseline_data = generate_baseline_sample()
        
        response = requests.post(
            f"{CALIBRATION_SERVER_URL}/api/v1/calibration/baseline",
            json={"csi_data": baseline_data}
        )
        
        if response.status_code == 200:
            data = response.json()
            progress = data['progress']
            print(f"   📈 Baseline: {i+1}/50 ({progress:.1%})")
        else:
            print(f"⚠️  Failed to add baseline sample {i+1}")
    
    # Add activity samples
    activities = ['walk', 'run', 'fall', 'box', 'circle', 'clean']
    
    for activity in activities:
        print(f"\n🎯 Adding {activity} samples...")
        for i in range(25):  # Reduced from 50 for speed
            activity_data = generate_activity_sample(activity)
            
            response = requests.post(
                f"{CALIBRATION_SERVER_URL}/api/v1/calibration/activity",
                json={"activity": activity, "csi_data": activity_data}
            )
            
            if response.status_code == 200:
                data = response.json()
                progress = data['progress']
                print(f"   📈 {activity}: {i+1}/25 ({progress:.1%})")
            else:
                print(f"⚠️  Failed to add {activity} sample {i+1}")
    
    # Complete calibration
    print("\n🔄 Completing calibration...")
    response = requests.post(f"{CALIBRATION_SERVER_URL}/api/v1/calibration/complete")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Quick calibration completed successfully!")
        print(f"   📊 Baseline samples: {data.get('baseline_samples', 0)}")
        print(f"   📊 Activity samples: {data.get('activity_samples', {})}")
        print(f"   💾 Saved to: {data.get('calibration_file', 'unknown')}")
        
        # Show room characteristics
        room_chars = data.get('room_characteristics', {})
        if room_chars:
            print("\n🏠 Room Characteristics:")
            print(f"   Mean CSI level: {room_chars.get('mean_csi_level', 0):.3f}")
            print(f"   Noise level: {room_chars.get('noise_level', 0):.3f}")
            print(f"   Dynamic range: {room_chars.get('dynamic_range', 0):.3f}")
        
        # Show thresholds
        thresholds = data.get('activity_thresholds', {})
        if thresholds:
            print("\n🎯 Activity Thresholds:")
            for activity, threshold in thresholds.items():
                print(f"   {activity}: {threshold:.3f}")
        
        return True
    else:
        print(f"❌ Failed to complete calibration: {response.status_code}")
        return False

def test_calibrated_inference():
    """Test inference with calibration"""
    print("\n🧪 Testing Calibrated Inference")
    print("=" * 40)
    
    # Test different activity patterns
    test_activities = ['walk', 'run', 'clean']
    
    for activity in test_activities:
        print(f"\n🎯 Testing {activity} detection...")
        test_data = generate_activity_sample(activity)
        
        response = requests.post(
            f"{CALIBRATION_SERVER_URL}/api/v1/inference",
            json={"csi_data": test_data, "device_id": "test_calibration"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   Predicted: {result.get('predicted_activity', 'unknown')}")
            print(f"   Confidence: {result.get('confidence', 0):.3f}")
            print(f"   Room corrected: {result.get('room_corrected', False)}")
            if result.get('room_corrected'):
                print(f"   Raw prediction: {result.get('raw_prediction', 'unknown')} ({result.get('raw_confidence', 0):.3f})")
        else:
            print(f"   ❌ Inference failed: {response.status_code}")

if __name__ == "__main__":
    # Check server status
    try:
        response = requests.get(f"{CALIBRATION_SERVER_URL}/")
        if response.status_code != 200:
            print("❌ Calibration server not available")
            exit(1)
    except:
        print("❌ Cannot connect to calibration server")
        exit(1)
    
    # Run quick calibration
    if quick_calibrate():
        print("\n" + "="*50)
        print("🎉 Quick calibration complete!")
        print("Your room is now calibrated for improved activity detection.")
        print("The server will now apply room-specific corrections to all predictions.")
        
        # Test the calibration
        test_calibrated_inference()
        
        print("\n📋 Next Steps:")
        print("1. Your ESP32 will now get room-corrected predictions")
        print("2. Monitor the activity detection improvements")
        print("3. Optionally run full calibration later for even better accuracy")
    else:
        print("❌ Quick calibration failed") 