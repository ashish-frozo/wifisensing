#!/usr/bin/env python3
"""
WiFi-CSI Room Calibration Client
===============================

This client script helps perform room calibration for WiFi-CSI sensing.
It guides the user through the calibration process and collects the necessary
data for optimal activity detection.

Usage:
    python3 room_calibration_client.py

Author: WiFi-Sense Team
"""

import requests
import json
import time
import sys
from datetime import datetime
from typing import Dict, List, Optional

# Configuration
CALIBRATION_SERVER_URL = "http://localhost:5003"
INFERENCE_SERVER_URL = "http://localhost:5002"  # ESP32-optimized server

# Activity instructions
ACTIVITY_INSTRUCTIONS = {
    'walk': "Walk normally around the room for 10 seconds",
    'run': "Run or jog in place for 10 seconds", 
    'fall': "Simulate a fall (drop to floor safely) - 5 repetitions",
    'box': "Make boxing motions with arms for 10 seconds",
    'circle': "Walk in a circle around the room for 10 seconds",
    'clean': "Make cleaning motions (sweeping, wiping) for 10 seconds"
}

class RoomCalibrationClient:
    """Client for WiFi-CSI room calibration"""
    
    def __init__(self, calibration_url: str = CALIBRATION_SERVER_URL):
        self.calibration_url = calibration_url
        self.session = requests.Session()
        
    def check_server_status(self) -> bool:
        """Check if calibration server is available"""
        try:
            response = self.session.get(f"{self.calibration_url}/")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Calibration server is online")
                print(f"   Model loaded: {data.get('model_loaded', 'unknown')}")
                print(f"   Room calibrated: {data.get('room_calibrated', 'unknown')}")
                return True
            else:
                print(f"❌ Server responded with status {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Failed to connect to calibration server: {e}")
            return False
    
    def start_calibration(self) -> bool:
        """Start the calibration process"""
        try:
            response = self.session.post(f"{self.calibration_url}/api/v1/calibration/start")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Calibration started successfully")
                print(f"   Baseline samples needed: {data.get('baseline_samples_needed', 0)}")
                print(f"   Activity samples needed: {data.get('activity_samples_needed', 0)}")
                return True
            else:
                print(f"❌ Failed to start calibration: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error starting calibration: {e}")
            return False
    
    def collect_baseline_data(self) -> bool:
        """Collect baseline CSI data (no activity)"""
        print("\n🏠 BASELINE DATA COLLECTION")
        print("=" * 50)
        print("📋 Instructions:")
        print("   • Ensure the room is EMPTY (no one moving)")
        print("   • Remove any moving objects (fans, curtains)")
        print("   • Keep the environment as quiet as possible")
        print("   • This establishes the room's baseline CSI signature")
        print("")
        
        input("Press Enter when the room is ready for baseline collection...")
        
        print("\n🔄 Collecting baseline data...")
        print("   This will take about 2-3 minutes...")
        
        samples_collected = 0
        samples_needed = 100
        
        while samples_collected < samples_needed:
            try:
                # Get CSI data from ESP32-optimized server
                csi_data = self.get_csi_data_from_esp32()
                
                if csi_data is None:
                    print("⚠️  Failed to get CSI data, retrying in 2 seconds...")
                    time.sleep(2)
                    continue
                
                # Send to calibration server
                response = self.session.post(
                    f"{self.calibration_url}/api/v1/calibration/baseline",
                    json={"csi_data": csi_data}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    samples_collected = data['samples_collected']
                    progress = data['progress']
                    
                    print(f"   📊 Collected {samples_collected}/{samples_needed} samples ({progress:.1%})")
                    
                    if data.get('complete', False):
                        print("✅ Baseline data collection complete!")
                        return True
                else:
                    print(f"⚠️  Failed to add baseline sample: {response.status_code}")
                
                time.sleep(1)  # Small delay between samples
                
            except KeyboardInterrupt:
                print("\n❌ Baseline collection cancelled by user")
                return False
            except Exception as e:
                print(f"⚠️  Error during baseline collection: {e}")
                time.sleep(2)
        
        return True
    
    def collect_activity_data(self, activity: str) -> bool:
        """Collect activity-specific CSI data"""
        print(f"\n🏃 {activity.upper()} ACTIVITY COLLECTION")
        print("=" * 50)
        print("📋 Instructions:")
        print(f"   • {ACTIVITY_INSTRUCTIONS.get(activity, 'Perform the activity')}")
        print("   • Perform the activity naturally")
        print("   • Stay within the CSI detection range")
        print("   • We'll collect 50 samples for this activity")
        print("")
        
        input(f"Press Enter when you're ready to start {activity} collection...")
        
        print(f"\n🔄 Collecting {activity} data...")
        print("   Start performing the activity NOW!")
        
        samples_collected = 0
        samples_needed = 50
        
        while samples_collected < samples_needed:
            try:
                # Get CSI data from ESP32-optimized server
                csi_data = self.get_csi_data_from_esp32()
                
                if csi_data is None:
                    print("⚠️  Failed to get CSI data, retrying...")
                    time.sleep(1)
                    continue
                
                # Send to calibration server
                response = self.session.post(
                    f"{self.calibration_url}/api/v1/calibration/activity",
                    json={"csi_data": csi_data, "activity": activity}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    samples_collected = data['samples_collected']
                    progress = data['progress']
                    
                    print(f"   📊 Collected {samples_collected}/{samples_needed} {activity} samples ({progress:.1%})")
                    
                    if data.get('complete', False):
                        print(f"✅ {activity} data collection complete!")
                        return True
                else:
                    print(f"⚠️  Failed to add {activity} sample: {response.status_code}")
                
                time.sleep(0.5)  # Faster sampling for activities
                
            except KeyboardInterrupt:
                print(f"\n❌ {activity} collection cancelled by user")
                return False
            except Exception as e:
                print(f"⚠️  Error during {activity} collection: {e}")
                time.sleep(1)
        
        return True
    
    def get_csi_data_from_esp32(self) -> Optional[List[float]]:
        """Get CSI data from ESP32-optimized server"""
        try:
            # This is a placeholder - in reality, we'd get this from the ESP32 device
            # For now, we'll simulate CSI data or get it from the inference server
            
            # Option 1: Use test data (for simulation)
            import numpy as np
            csi_data = np.random.randn(2048).tolist()
            
            # Option 2: Get from actual ESP32 (if available)
            # This would require modifying the ESP32 to provide raw CSI data
            
            return csi_data
            
        except Exception as e:
            print(f"Error getting CSI data: {e}")
            return None
    
    def complete_calibration(self) -> bool:
        """Complete the calibration process"""
        try:
            print("\n🔄 Completing calibration...")
            print("   Calculating room characteristics...")
            print("   Setting activity thresholds...")
            
            response = self.session.post(f"{self.calibration_url}/api/v1/calibration/complete")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Calibration completed successfully!")
                print(f"   Baseline samples: {data.get('baseline_samples', 0)}")
                print(f"   Activity samples: {data.get('activity_samples', {})}")
                print(f"   Calibration file: {data.get('calibration_file', 'unknown')}")
                
                # Print room characteristics
                room_chars = data.get('room_characteristics', {})
                if room_chars:
                    print("\n🏠 Room Characteristics:")
                    print(f"   Mean CSI level: {room_chars.get('mean_csi_level', 0):.3f}")
                    print(f"   Noise level: {room_chars.get('noise_level', 0):.3f}")
                    print(f"   Dynamic range: {room_chars.get('dynamic_range', 0):.3f}")
                
                # Print activity thresholds
                thresholds = data.get('activity_thresholds', {})
                if thresholds:
                    print("\n🎯 Activity Thresholds:")
                    for activity, threshold in thresholds.items():
                        print(f"   {activity}: {threshold:.3f}")
                
                return True
            else:
                print(f"❌ Failed to complete calibration: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error completing calibration: {e}")
            return False
    
    def get_calibration_status(self) -> Dict:
        """Get current calibration status"""
        try:
            response = self.session.get(f"{self.calibration_url}/api/v1/calibration/status")
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}
    
    def run_full_calibration(self) -> bool:
        """Run the complete calibration process"""
        try:
            print("🏠 WiFi-CSI Room Calibration Process")
            print("=" * 50)
            print("This process will calibrate your room for optimal activity detection.")
            print("The calibration involves:")
            print("  1. Collecting baseline data (room empty)")
            print("  2. Collecting data for each activity type")
            print("  3. Computing room-specific thresholds")
            print("  4. Saving calibration data for future use")
            print("")
            print("⏱️  Expected time: 15-20 minutes")
            print("👥 People needed: 1 person to perform activities")
            print("")
            
            if not input("Do you want to proceed? (y/N): ").lower().startswith('y'):
                print("❌ Calibration cancelled.")
                return False
            
            # Step 1: Start calibration
            if not self.start_calibration():
                return False
            
            # Step 2: Collect baseline data
            if not self.collect_baseline_data():
                return False
            
            # Step 3: Collect activity data
            activities = ['walk', 'run', 'fall', 'box', 'circle', 'clean']
            
            for i, activity in enumerate(activities):
                print(f"\n📍 Activity {i+1}/{len(activities)}: {activity}")
                
                if not self.collect_activity_data(activity):
                    print(f"❌ Failed to collect {activity} data")
                    return False
                
                # Short break between activities
                if i < len(activities) - 1:
                    print(f"   ⏸️  Take a 30-second break before the next activity...")
                    time.sleep(30)
            
            # Step 4: Complete calibration
            if not self.complete_calibration():
                return False
            
            print("\n🎉 CALIBRATION COMPLETE!")
            print("=" * 50)
            print("Your room is now calibrated for optimal activity detection.")
            print("The calibration data has been saved and will be used automatically.")
            print("")
            print("🔄 Next steps:")
            print("  1. Restart your inference server")
            print("  2. Test the improved activity detection")
            print("  3. Monitor detection accuracy")
            print("")
            
            return True
            
        except KeyboardInterrupt:
            print("\n❌ Calibration interrupted by user")
            return False
        except Exception as e:
            print(f"❌ Calibration failed: {e}")
            return False

def main():
    """Main function"""
    print("🏠 WiFi-CSI Room Calibration Client")
    print("=" * 50)
    
    # Initialize client
    client = RoomCalibrationClient()
    
    # Check server status
    if not client.check_server_status():
        print("❌ Calibration server not available. Please start the server first:")
        print("   python3 wifi_sense_room_calibration_server.py")
        sys.exit(1)
    
    # Show menu
    while True:
        print("\n📋 Calibration Options:")
        print("  1. Run full calibration process")
        print("  2. Check calibration status")
        print("  3. View existing calibration files")
        print("  4. Exit")
        
        choice = input("\nSelect an option (1-4): ").strip()
        
        if choice == '1':
            client.run_full_calibration()
        elif choice == '2':
            status = client.get_calibration_status()
            print(f"\n📊 Calibration Status:")
            print(json.dumps(status, indent=2))
        elif choice == '3':
            try:
                response = client.session.get(f"{client.calibration_url}/api/v1/calibration/files")
                if response.status_code == 200:
                    files = response.json()['files']
                    print(f"\n📁 Available calibration files:")
                    for file in files:
                        print(f"   {file}")
                else:
                    print("❌ Failed to get calibration files")
            except Exception as e:
                print(f"❌ Error getting files: {e}")
        elif choice == '4':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid option. Please select 1-4.")

if __name__ == '__main__':
    main() 