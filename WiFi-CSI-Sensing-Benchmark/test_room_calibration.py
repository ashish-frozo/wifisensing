#!/usr/bin/env python3
"""
Test Room Calibration System
============================

This script tests the room calibration functionality to ensure it's working correctly.
It simulates CSI data and verifies that the calibration system can properly:
1. Collect baseline data
2. Collect activity data
3. Calculate room characteristics
4. Apply calibration corrections

Usage:
    python3 test_room_calibration.py

Author: WiFi-Sense Team
"""

import os
import sys
import json
import time
import requests
import numpy as np
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt
from datetime import datetime

# Configuration
CALIBRATION_SERVER_URL = "http://localhost:5003"
TEST_ACTIVITIES = ['walk', 'run', 'fall', 'box', 'circle', 'clean']

class RoomCalibrationTester:
    """Test suite for room calibration system"""
    
    def __init__(self, server_url: str = CALIBRATION_SERVER_URL):
        self.server_url = server_url
        self.session = requests.Session()
        self.test_results = {}
        
    def generate_test_csi_data(self, activity: str = 'baseline', noise_level: float = 0.1) -> List[float]:
        """Generate synthetic CSI data for testing"""
        np.random.seed(42)  # For reproducible results
        
        # Base CSI pattern (simulating room characteristics)
        base_pattern = np.random.randn(2048) * 10 + 20  # Mean ~20, std ~10
        
        # Activity-specific patterns
        if activity == 'baseline':
            # Baseline: minimal variation
            activity_pattern = np.random.randn(2048) * 2
        elif activity == 'walk':
            # Walking: periodic patterns
            t = np.linspace(0, 10, 2048)
            activity_pattern = 5 * np.sin(2 * np.pi * t) + np.random.randn(2048) * 3
        elif activity == 'run':
            # Running: higher frequency, larger amplitude
            t = np.linspace(0, 10, 2048)
            activity_pattern = 8 * np.sin(4 * np.pi * t) + np.random.randn(2048) * 4
        elif activity == 'fall':
            # Fall: sudden large change
            activity_pattern = np.random.randn(2048) * 2
            activity_pattern[1000:1200] += 15  # Sudden spike
        elif activity == 'box':
            # Boxing: rapid fluctuations
            t = np.linspace(0, 10, 2048)
            activity_pattern = 3 * np.sin(8 * np.pi * t) + 2 * np.sin(12 * np.pi * t) + np.random.randn(2048) * 3
        elif activity == 'circle':
            # Circle: smooth periodic pattern
            t = np.linspace(0, 10, 2048)
            activity_pattern = 4 * np.sin(1.5 * np.pi * t) + np.random.randn(2048) * 2
        elif activity == 'clean':
            # Cleaning: irregular patterns
            activity_pattern = np.random.randn(2048) * 4
            # Add some structured noise
            for i in range(0, 2048, 200):
                activity_pattern[i:i+50] += 6
        else:
            activity_pattern = np.random.randn(2048) * 3
        
        # Combine patterns
        csi_data = base_pattern + activity_pattern
        
        # Add noise
        csi_data += np.random.randn(2048) * noise_level
        
        return csi_data.tolist()
    
    def test_server_connection(self) -> bool:
        """Test if calibration server is available"""
        try:
            print("🔍 Testing server connection...")
            response = self.session.get(f"{self.server_url}/")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Server connected successfully")
                print(f"   Model loaded: {data.get('model_loaded', 'unknown')}")
                print(f"   Activities: {data.get('activities', [])}")
                return True
            else:
                print(f"❌ Server responded with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to connect to server: {e}")
            return False
    
    def test_calibration_start(self) -> bool:
        """Test starting calibration process"""
        try:
            print("\n🚀 Testing calibration start...")
            response = self.session.post(f"{self.server_url}/api/v1/calibration/start")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Calibration started successfully")
                print(f"   Status: {data.get('status', 'unknown')}")
                print(f"   Message: {data.get('message', 'none')}")
                return True
            else:
                print(f"❌ Failed to start calibration: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error starting calibration: {e}")
            return False
    
    def test_baseline_collection(self, num_samples: int = 20) -> bool:
        """Test baseline data collection"""
        try:
            print(f"\n🏠 Testing baseline collection ({num_samples} samples)...")
            
            samples_added = 0
            for i in range(num_samples):
                csi_data = self.generate_test_csi_data('baseline')
                
                response = self.session.post(
                    f"{self.server_url}/api/v1/calibration/baseline",
                    json={"csi_data": csi_data}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    samples_added = data.get('samples_collected', 0)
                    progress = data.get('progress', 0)
                    
                    if i % 5 == 0:  # Print progress every 5 samples
                        print(f"   📊 Progress: {samples_added} samples ({progress:.1%})")
                else:
                    print(f"❌ Failed to add baseline sample {i+1}: {response.status_code}")
                    return False
            
            print(f"✅ Baseline collection complete: {samples_added} samples")
            return True
            
        except Exception as e:
            print(f"❌ Error during baseline collection: {e}")
            return False
    
    def test_activity_collection(self, activity: str, num_samples: int = 10) -> bool:
        """Test activity data collection"""
        try:
            print(f"\n🏃 Testing {activity} collection ({num_samples} samples)...")
            
            samples_added = 0
            for i in range(num_samples):
                csi_data = self.generate_test_csi_data(activity)
                
                response = self.session.post(
                    f"{self.server_url}/api/v1/calibration/activity",
                    json={"csi_data": csi_data, "activity": activity}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    samples_added = data.get('samples_collected', 0)
                    progress = data.get('progress', 0)
                    
                    if i % 3 == 0:  # Print progress every 3 samples
                        print(f"   📊 Progress: {samples_added} samples ({progress:.1%})")
                else:
                    print(f"❌ Failed to add {activity} sample {i+1}: {response.status_code}")
                    return False
            
            print(f"✅ {activity} collection complete: {samples_added} samples")
            return True
            
        except Exception as e:
            print(f"❌ Error during {activity} collection: {e}")
            return False
    
    def test_calibration_completion(self) -> Tuple[bool, Dict]:
        """Test calibration completion and get results"""
        try:
            print("\n🔄 Testing calibration completion...")
            
            response = self.session.post(f"{self.server_url}/api/v1/calibration/complete")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Calibration completed successfully")
                
                # Display results
                print(f"   📊 Results Summary:")
                print(f"      Baseline samples: {data.get('baseline_samples', 0)}")
                print(f"      Activity samples: {data.get('activity_samples', {})}")
                print(f"      Calibration file: {data.get('calibration_file', 'unknown')}")
                
                # Room characteristics
                room_chars = data.get('room_characteristics', {})
                if room_chars:
                    print(f"   🏠 Room Characteristics:")
                    print(f"      Mean CSI level: {room_chars.get('mean_csi_level', 0):.3f}")
                    print(f"      Noise level: {room_chars.get('noise_level', 0):.3f}")
                    print(f"      Dynamic range: {room_chars.get('dynamic_range', 0):.3f}")
                
                # Activity thresholds
                thresholds = data.get('activity_thresholds', {})
                if thresholds:
                    print(f"   🎯 Activity Thresholds:")
                    for activity, threshold in thresholds.items():
                        print(f"      {activity}: {threshold:.3f}")
                
                return True, data
            else:
                print(f"❌ Failed to complete calibration: {response.status_code}")
                return False, {}
                
        except Exception as e:
            print(f"❌ Error completing calibration: {e}")
            return False, {}
    
    def test_calibrated_inference(self, calibration_data: Dict) -> bool:
        """Test inference with calibration applied"""
        try:
            print("\n🧠 Testing calibrated inference...")
            
            # Test each activity
            test_results = {}
            
            for activity in TEST_ACTIVITIES:
                print(f"\n   Testing {activity} activity...")
                
                # Generate test data for this activity
                csi_data = self.generate_test_csi_data(activity)
                
                # Run inference
                response = self.session.post(
                    f"{self.server_url}/api/v1/inference",
                    json={"csi_data": csi_data, "device_id": "test_device"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    predicted = data.get('predicted_activity', 'unknown')
                    confidence = data.get('confidence', 0.0)
                    room_corrected = data.get('room_corrected', False)
                    
                    print(f"      Predicted: {predicted} (confidence: {confidence:.3f})")
                    print(f"      Room corrected: {room_corrected}")
                    
                    # Check if prediction matches expected activity
                    correct = predicted == activity
                    test_results[activity] = {
                        'predicted': predicted,
                        'confidence': confidence,
                        'correct': correct,
                        'room_corrected': room_corrected
                    }
                    
                    if correct:
                        print(f"      ✅ Correct prediction!")
                    else:
                        print(f"      ⚠️  Incorrect prediction (expected: {activity})")
                else:
                    print(f"      ❌ Inference failed: {response.status_code}")
                    test_results[activity] = {'error': response.status_code}
            
            # Calculate overall accuracy
            correct_predictions = sum(1 for result in test_results.values() 
                                    if result.get('correct', False))
            total_predictions = len(test_results)
            accuracy = correct_predictions / total_predictions if total_predictions > 0 else 0
            
            print(f"\n   📊 Overall Test Results:")
            print(f"      Correct predictions: {correct_predictions}/{total_predictions}")
            print(f"      Accuracy: {accuracy:.1%}")
            
            # Store results for analysis
            self.test_results['inference'] = test_results
            self.test_results['accuracy'] = accuracy
            
            return accuracy > 0.5  # Consider test passed if >50% accuracy
            
        except Exception as e:
            print(f"❌ Error during inference testing: {e}")
            return False
    
    def test_calibration_status(self) -> bool:
        """Test calibration status endpoint"""
        try:
            print("\n📊 Testing calibration status...")
            
            response = self.session.get(f"{self.server_url}/api/v1/calibration/status")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Status retrieved successfully")
                print(f"   Calibration active: {data.get('calibration_active', False)}")
                print(f"   Baseline samples: {data.get('baseline_samples', 0)}")
                print(f"   Activity samples: {data.get('activity_samples', {})}")
                return True
            else:
                print(f"❌ Failed to get status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error getting status: {e}")
            return False
    
    def generate_test_report(self, calibration_data: Dict) -> str:
        """Generate a comprehensive test report"""
        report = []
        report.append("=" * 60)
        report.append("WiFi-CSI Room Calibration Test Report")
        report.append("=" * 60)
        report.append(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Calibration results
        report.append("📊 Calibration Results:")
        report.append(f"   Baseline samples: {calibration_data.get('baseline_samples', 0)}")
        activity_samples = calibration_data.get('activity_samples', {})
        for activity, count in activity_samples.items():
            report.append(f"   {activity} samples: {count}")
        report.append("")
        
        # Room characteristics
        room_chars = calibration_data.get('room_characteristics', {})
        if room_chars:
            report.append("🏠 Room Characteristics:")
            report.append(f"   Mean CSI level: {room_chars.get('mean_csi_level', 0):.3f}")
            report.append(f"   Noise level: {room_chars.get('noise_level', 0):.3f}")
            report.append(f"   Dynamic range: {room_chars.get('dynamic_range', 0):.3f}")
            report.append("")
        
        # Activity thresholds
        thresholds = calibration_data.get('activity_thresholds', {})
        if thresholds:
            report.append("🎯 Activity Thresholds:")
            for activity, threshold in thresholds.items():
                report.append(f"   {activity}: {threshold:.3f}")
            report.append("")
        
        # Inference results
        if 'inference' in self.test_results:
            report.append("🧠 Inference Test Results:")
            for activity, result in self.test_results['inference'].items():
                if 'error' in result:
                    report.append(f"   {activity}: ERROR ({result['error']})")
                else:
                    correct = "✅" if result['correct'] else "❌"
                    report.append(f"   {activity}: {result['predicted']} ({result['confidence']:.3f}) {correct}")
            
            accuracy = self.test_results.get('accuracy', 0)
            report.append(f"   Overall accuracy: {accuracy:.1%}")
            report.append("")
        
        # Recommendations
        report.append("💡 Recommendations:")
        if self.test_results.get('accuracy', 0) < 0.6:
            report.append("   • Consider collecting more training data")
            report.append("   • Verify room setup and ESP32 positioning")
            report.append("   • Check for environmental interference")
        else:
            report.append("   • Calibration appears to be working well")
            report.append("   • Consider testing with real ESP32 data")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def run_full_test(self) -> bool:
        """Run complete calibration test suite"""
        print("🧪 WiFi-CSI Room Calibration Test Suite")
        print("=" * 50)
        
        # Step 1: Test server connection
        if not self.test_server_connection():
            print("❌ Test failed: Server connection")
            return False
        
        # Step 2: Test calibration start
        if not self.test_calibration_start():
            print("❌ Test failed: Calibration start")
            return False
        
        # Step 3: Test baseline collection
        if not self.test_baseline_collection():
            print("❌ Test failed: Baseline collection")
            return False
        
        # Step 4: Test activity collection
        for activity in TEST_ACTIVITIES:
            if not self.test_activity_collection(activity):
                print(f"❌ Test failed: {activity} collection")
                return False
        
        # Step 5: Test calibration completion
        success, calibration_data = self.test_calibration_completion()
        if not success:
            print("❌ Test failed: Calibration completion")
            return False
        
        # Step 6: Test calibrated inference
        if not self.test_calibrated_inference(calibration_data):
            print("❌ Test failed: Calibrated inference")
            return False
        
        # Step 7: Test status endpoint
        if not self.test_calibration_status():
            print("❌ Test failed: Status endpoint")
            return False
        
        # Generate test report
        report = self.generate_test_report(calibration_data)
        print("\n" + report)
        
        # Save report to file
        report_filename = f"calibration_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(report_filename, 'w') as f:
            f.write(report)
        
        print(f"\n📄 Test report saved to: {report_filename}")
        print("\n🎉 All tests passed successfully!")
        
        return True

def main():
    """Main function"""
    print("🧪 WiFi-CSI Room Calibration Test Suite")
    print("=" * 50)
    
    # Check if server is available
    tester = RoomCalibrationTester()
    
    print("This test suite will verify that the room calibration system is working correctly.")
    print("It uses synthetic CSI data to test all calibration functionality.")
    print("")
    print("Prerequisites:")
    print("  • Room calibration server running on localhost:5003")
    print("  • Python packages: requests, numpy, matplotlib")
    print("")
    
    if not input("Do you want to run the test suite? (y/N): ").lower().startswith('y'):
        print("❌ Test cancelled.")
        return
    
    # Run the test suite
    success = tester.run_full_test()
    
    if success:
        print("\n✅ Room calibration system is working correctly!")
        print("You can now proceed to calibrate your actual room using:")
        print("  python3 room_calibration_client.py")
    else:
        print("\n❌ Some tests failed. Please check the calibration server setup.")

if __name__ == '__main__':
    main() 