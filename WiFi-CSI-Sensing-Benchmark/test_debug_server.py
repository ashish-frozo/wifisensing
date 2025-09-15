#!/usr/bin/env python3
"""
Debug Test Script for WiFi-CSI Inference Server
===============================================

This script tests the enhanced debugging features of the inference server
to help identify issues with model performance and data processing.

Usage:
    python3 test_debug_server.py

Make sure the inference server is running on localhost:5001 before running this script.
"""

import requests
import json
import time
import numpy as np

SERVER_BASE_URL = "http://localhost:5001"

def test_server_status():
    """Test basic server connectivity"""
    print("🔍 Testing server status...")
    try:
        response = requests.get(f"{SERVER_BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Server is running")
            print(f"   Model loaded: {data.get('model_loaded', 'unknown')}")
            print(f"   Device: {data.get('device', 'unknown')}")
            print(f"   Inference count: {data.get('inference_count', 0)}")
            print(f"   Uptime: {data.get('uptime_seconds', 0):.1f}s")
            return True
        else:
            print(f"❌ Server responded with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to connect to server: {e}")
        return False

def test_health_check():
    """Test health check endpoint"""
    print("\n🔍 Testing health check...")
    try:
        response = requests.get(f"{SERVER_BASE_URL}/api/v1/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed")
            print(f"   Status: {data.get('status', 'unknown')}")
            print(f"   Model loaded: {data.get('model_loaded', 'unknown')}")
            return True
        else:
            print(f"❌ Health check failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_debug_inference(test_type="random", test_name=None):
    """Test debug inference endpoint with different data types"""
    if test_name is None:
        test_name = f"debug_{test_type}"
    
    print(f"\n🧪 Testing debug inference: {test_name}")
    
    try:
        payload = {
            "test_type": test_type,
            "test_name": test_name
        }
        
        response = requests.post(
            f"{SERVER_BASE_URL}/api/v1/debug/test",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Debug inference successful")
            print(f"   Test: {data.get('test_name', 'unknown')}")
            print(f"   Predicted: {data.get('predicted_activity', 'unknown')} (confidence: {data.get('confidence', 0):.3f})")
            print(f"   Inference ID: {data.get('inference_id', 'unknown')}")
            
            # Print class probabilities
            if 'class_probabilities' in data:
                print(f"   Class probabilities:")
                for activity, prob in data['class_probabilities'].items():
                    print(f"     {activity}: {prob:.4f}")
            
            # Print debug info if available
            if 'debug_info' in data:
                debug = data['debug_info']
                print(f"   Debug info:")
                print(f"     Probability std: {debug.get('probability_std', 0):.6f}")
                print(f"     Probability range: {debug.get('probability_range', 0):.6f}")
            
            # Print input stats
            if 'input_stats' in data:
                stats = data['input_stats']
                print(f"   Input stats:")
                print(f"     Length: {stats.get('length', 0)}")
                print(f"     Min/Max: {stats.get('min', 0):.3f}/{stats.get('max', 0):.3f}")
                print(f"     Mean/Std: {stats.get('mean', 0):.3f}/{stats.get('std', 0):.3f}")
            
            return True
        else:
            print(f"❌ Debug inference failed with status {response.status_code}")
            try:
                error_data = response.json()
                print(f"   Error: {error_data.get('error', 'Unknown error')}")
            except:
                print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Debug inference failed: {e}")
        return False

def test_real_csi_simulation():
    """Test with simulated realistic CSI data"""
    print(f"\n🧪 Testing with simulated CSI data")
    
    # Generate more realistic CSI data (complex numbers with phase and amplitude variation)
    num_subcarriers = 32
    num_samples = 64
    
    # Simulate CSI data with some realistic patterns
    real_parts = []
    imag_parts = []
    
    for i in range(num_samples):
        for sc in range(num_subcarriers):
            # Add some frequency-dependent attenuation and phase shift
            amplitude = 40 + 10 * np.sin(2 * np.pi * sc / num_subcarriers) + np.random.normal(0, 2)
            phase = np.pi * sc / num_subcarriers + np.random.normal(0, 0.1)
            
            real_parts.append(amplitude * np.cos(phase))
            imag_parts.append(amplitude * np.sin(phase))
    
    # Combine real and imaginary parts (alternating)
    csi_data = []
    for r, i in zip(real_parts, imag_parts):
        csi_data.extend([r, i])
    
    print(f"   Generated {len(csi_data)} CSI values")
    print(f"   Sample data: {csi_data[:10]}")
    
    try:
        payload = {
            "csi_data": csi_data,
            "test_name": "realistic_csi_simulation"
        }
        
        response = requests.post(
            f"{SERVER_BASE_URL}/api/v1/debug/test",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Realistic CSI test successful")
            print(f"   Predicted: {data.get('predicted_activity', 'unknown')} (confidence: {data.get('confidence', 0):.3f})")
            return True
        else:
            print(f"❌ Realistic CSI test failed with status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Realistic CSI test failed: {e}")
        return False

def run_comprehensive_test():
    """Run comprehensive debugging tests"""
    print("🚀 WiFi-CSI Server Debug Test Suite")
    print("=" * 50)
    
    # Test basic connectivity
    if not test_server_status():
        print("\n❌ Server is not accessible. Please make sure the inference server is running.")
        return False
    
    if not test_health_check():
        print("\n❌ Health check failed. Server may have issues.")
        return False
    
    # Test various debug scenarios
    test_scenarios = [
        ("random", "random_noise"),
        ("zeros", "all_zeros"),
        ("ones", "all_ones"),
        ("sine", "sine_wave_pattern")
    ]
    
    print(f"\n🧪 Running {len(test_scenarios)} debug inference tests...")
    success_count = 0
    
    for test_type, test_name in test_scenarios:
        if test_debug_inference(test_type, test_name):
            success_count += 1
        time.sleep(1)  # Small delay between tests
    
    # Test realistic CSI simulation
    if test_real_csi_simulation():
        success_count += 1
    
    total_tests = len(test_scenarios) + 1  # +1 for realistic CSI test
    
    print(f"\n📊 Test Results Summary:")
    print(f"   Total tests: {total_tests}")
    print(f"   Successful: {success_count}")
    print(f"   Failed: {total_tests - success_count}")
    print(f"   Success rate: {success_count/total_tests*100:.1f}%")
    
    if success_count == total_tests:
        print(f"\n✅ All tests passed! Server debugging features are working correctly.")
        print(f"💡 Check the server logs for detailed debugging information.")
        return True
    else:
        print(f"\n⚠️ Some tests failed. Check server logs for more details.")
        return False

def main():
    """Main function"""
    try:
        success = run_comprehensive_test()
        
        print(f"\n🔍 Next Steps:")
        if success:
            print(f"   • Review server logs for detailed debugging output")
            print(f"   • Check for any suspicious patterns in model predictions")
            print(f"   • Monitor probability distributions and confidence levels")
            print(f"   • Test with real ESP32 CSI data")
        else:
            print(f"   • Check if inference server is running: python3 wifi_sense_inference_server.py")
            print(f"   • Review server startup logs for model loading issues")
            print(f"   • Verify model file exists and is accessible")
        
        print(f"\n📡 ESP32 Testing:")
        print(f"   • Compile and upload the ESP32 client code")
        print(f"   • Monitor server logs for real CSI data analysis")
        print(f"   • Compare ESP32 predictions with debug test results")
        
    except KeyboardInterrupt:
        print(f"\n\n⏹️ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

if __name__ == "__main__":
    main() 