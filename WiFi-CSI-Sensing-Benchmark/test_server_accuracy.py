#!/usr/bin/env python3
"""
Test script for high-accuracy WiFi-CSI inference server
======================================================

This script tests the server with realistic CSI data patterns
to verify that it's working correctly and providing high-confidence
predictions.
"""

import requests
import json
import numpy as np
import time

SERVER_URL = "http://localhost:5001"
INFERENCE_ENDPOINT = f"{SERVER_URL}/api/v1/inference"
HEALTH_ENDPOINT = f"{SERVER_URL}/api/v1/health"

def test_server_health():
    """Test server health"""
    try:
        response = requests.get(HEALTH_ENDPOINT)
        if response.status_code == 200:
            data = response.json()
            print("✅ Server health check passed")
            print(f"   Model loaded: {data['model_loaded']}")
            print(f"   Status: {data['status']}")
            print(f"   Inference count: {data['inference_count']}")
            return True
        else:
            print(f"❌ Server health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Server health check error: {e}")
        return False

def generate_realistic_csi_data(activity_type="random", length=2048):
    """Generate realistic CSI data patterns"""
    np.random.seed(42)  # For reproducible results
    
    # Base CSI amplitude patterns
    base_patterns = {
        "box": np.random.normal(5000, 1000, length),
        "circle": np.random.normal(4000, 1500, length),
        "clean": np.random.normal(3500, 800, length),
        "fall": np.random.normal(7000, 2000, length),  # Higher variance for fall
        "run": np.random.normal(6000, 1200, length),
        "walk": np.random.normal(4500, 900, length)
    }
    
    if activity_type == "random":
        activity_type = np.random.choice(list(base_patterns.keys()))
    
    # Generate base pattern
    csi_data = base_patterns.get(activity_type, base_patterns["walk"])
    
    # Add temporal patterns
    time_steps = np.linspace(0, 4*np.pi, length)
    if activity_type == "circle":
        csi_data += 500 * np.sin(time_steps)  # Circular motion pattern
    elif activity_type == "box":
        csi_data += 300 * np.sign(np.sin(time_steps))  # Box motion pattern
    elif activity_type == "fall":
        # Sharp change pattern for fall
        fall_point = length // 2
        csi_data[fall_point:] += 2000 * np.exp(-0.01 * np.arange(length - fall_point))
    elif activity_type == "run":
        csi_data += 800 * np.sin(8 * time_steps)  # Fast periodic motion
    elif activity_type == "walk":
        csi_data += 400 * np.sin(2 * time_steps)  # Slow periodic motion
    
    # Add noise
    noise = np.random.normal(0, 200, length)
    csi_data += noise
    
    # Ensure positive values (CSI amplitudes)
    csi_data = np.abs(csi_data)
    
    return csi_data.tolist(), activity_type

def test_inference(csi_data, expected_activity, device_id="test_device"):
    """Test inference with given CSI data"""
    payload = {
        "csi_data": csi_data,
        "device_id": device_id
    }
    
    try:
        start_time = time.time()
        response = requests.post(INFERENCE_ENDPOINT, json=payload)
        inference_time = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"📊 Inference Results:")
            print(f"   Expected: {expected_activity}")
            print(f"   Predicted: {result['predicted_activity']} ({result['confidence']:.3f})")
            print(f"   Inference time: {inference_time:.3f}s")
            
            # Show top 3 predictions
            probs = result['class_probabilities']
            sorted_probs = sorted(probs.items(), key=lambda x: x[1], reverse=True)
            print(f"   Top 3 predictions:")
            for i, (activity, prob) in enumerate(sorted_probs[:3]):
                print(f"     {i+1}. {activity}: {prob:.3f}")
            
            # Check if prediction is correct
            correct = result['predicted_activity'] == expected_activity
            confidence = result['confidence']
            
            print(f"   ✅ Correct prediction: {correct}")
            print(f"   ✅ High confidence: {confidence > 0.6}")
            
            return correct, confidence
        else:
            print(f"❌ Inference failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False, 0.0
            
    except Exception as e:
        print(f"❌ Inference error: {e}")
        return False, 0.0

def main():
    print("🧪 Testing High-Accuracy WiFi-CSI Inference Server")
    print("=" * 50)
    
    # Test server health
    if not test_server_health():
        print("❌ Server is not healthy. Exiting.")
        return
    
    print("\n🔍 Testing inference with realistic CSI data...")
    print("-" * 50)
    
    activities = ["box", "circle", "clean", "fall", "run", "walk"]
    correct_predictions = 0
    high_confidence_predictions = 0
    total_tests = len(activities)
    
    for i, activity in enumerate(activities):
        print(f"\n📋 Test {i+1}/{total_tests}: {activity.upper()}")
        
        # Generate realistic CSI data for this activity
        csi_data, expected = generate_realistic_csi_data(activity, length=2048)
        
        # Test inference
        correct, confidence = test_inference(csi_data, expected, f"test_{activity}")
        
        if correct:
            correct_predictions += 1
        if confidence > 0.6:
            high_confidence_predictions += 1
    
    print("\n📈 TEST RESULTS SUMMARY")
    print("=" * 50)
    print(f"✅ Correct predictions: {correct_predictions}/{total_tests} ({correct_predictions/total_tests*100:.1f}%)")
    print(f"🎯 High confidence (>60%): {high_confidence_predictions}/{total_tests} ({high_confidence_predictions/total_tests*100:.1f}%)")
    
    if correct_predictions >= total_tests * 0.8:
        print("🎉 EXCELLENT! Server is working with high accuracy!")
    elif correct_predictions >= total_tests * 0.6:
        print("✅ GOOD! Server is working reasonably well.")
    else:
        print("⚠️  Server needs improvement.")
    
    print("\n🔍 Testing random data (should show uncertainty)...")
    random_data = np.random.normal(0, 1000, 2048).tolist()
    test_inference(random_data, "unknown", "test_random")

if __name__ == "__main__":
    main() 