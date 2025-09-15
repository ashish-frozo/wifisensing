#!/usr/bin/env python3
"""
WiFi-Sense Commercial Training Script
====================================

This script trains models specifically for the WiFi-Sense commercial product
focusing on the most relevant use cases:
- Fall detection
- Activity recognition  
- Presence detection
- Motion sensing
"""

import subprocess
import time
import argparse
from datetime import datetime

class WiFiSenseTrainer:
    def __init__(self):
        self.results = {}
        
    def log(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def train_model(self, model, dataset, description=""):
        """Train a single model and capture results"""
        self.log(f"🚀 Starting training: {model} on {dataset}")
        self.log(f"   Purpose: {description}")
        
        start_time = time.time()
        
        try:
            # Run training
            result = subprocess.run([
                'python', 'run.py', 
                '--model', model, 
                '--dataset', dataset
            ], capture_output=True, text=True, timeout=7200)  # 2 hour timeout
            
            end_time = time.time()
            duration = end_time - start_time
            
            if result.returncode == 0:
                self.log(f"✅ Completed: {model} on {dataset} ({duration:.1f}s)")
                self.results[f"{model}_{dataset}"] = {
                    'status': 'success',
                    'duration': duration,
                    'output': result.stdout
                }
            else:
                self.log(f"❌ Failed: {model} on {dataset}")
                self.results[f"{model}_{dataset}"] = {
                    'status': 'failed',
                    'error': result.stderr
                }
                
        except subprocess.TimeoutExpired:
            self.log(f"⏰ Timeout: {model} on {dataset}")
            self.results[f"{model}_{dataset}"] = {
                'status': 'timeout'
            }
            
    def commercial_training_pipeline(self):
        """Execute the complete commercial training pipeline"""
        
        self.log("🏭 Starting WiFi-Sense Commercial Training Pipeline")
        self.log("=" * 60)
        
        # Phase 1: Core Activity Recognition (UT-HAR)
        self.log("📊 PHASE 1: Core Activity Recognition")
        
        training_configs = [
            # Primary commercial models
            ("CNN+GRU", "UT_HAR_data", "Primary: Real-time activity recognition"),
            ("ResNet18", "UT_HAR_data", "Backup: Reliable fall detection"),
            ("LSTM", "UT_HAR_data", "Specialist: Movement pattern analysis"),
            
            # Phase 2: Enhanced Recognition (NTU-Fi)
            ("CNN+GRU", "NTU-Fi_HAR", "Enhanced: Additional activity patterns"),
            ("ResNet18", "NTU-Fi_HAR", "Validation: Cross-dataset robustness"),
            
            # Phase 3: Future Gesture Control (Widar)
            ("CNN+GRU", "Widar", "Future: Gesture control interface"),
            ("ViT", "Widar", "Advanced: Complex gesture recognition"),
        ]
        
        for model, dataset, description in training_configs:
            self.train_model(model, dataset, description)
            time.sleep(2)  # Brief pause between trainings
            
    def generate_report(self):
        """Generate a comprehensive training report"""
        self.log("📋 Generating Training Report")
        self.log("=" * 60)
        
        report = []
        report.append("# WiFi-Sense Training Results\n")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        for config, result in self.results.items():
            model, dataset = config.split('_', 1)
            report.append(f"## {model} on {dataset}")
            report.append(f"Status: {result['status']}")
            
            if result['status'] == 'success':
                report.append(f"Duration: {result['duration']:.1f}s")
                # Extract accuracy from output if available
                if 'validation accuracy' in result['output']:
                    lines = result['output'].split('\n')
                    for line in lines:
                        if 'validation accuracy' in line.lower():
                            report.append(f"Result: {line.strip()}")
                            break
            report.append("")
            
        with open('wifi_sense_training_report.md', 'w') as f:
            f.write('\n'.join(report))
            
        self.log("📄 Report saved to: wifi_sense_training_report.md")

def main():
    parser = argparse.ArgumentParser(description='WiFi-Sense Commercial Training')
    parser.add_argument('--quick', action='store_true', 
                       help='Quick training with essential models only')
    parser.add_argument('--model', type=str, 
                       help='Train specific model only')
    parser.add_argument('--dataset', type=str, 
                       help='Use specific dataset only')
    
    args = parser.parse_args()
    
    trainer = WiFiSenseTrainer()
    
    if args.model and args.dataset:
        # Single model training
        trainer.train_model(args.model, args.dataset, "Single model training")
    elif args.quick:
        # Quick training - essential models only
        trainer.log("🏃 Quick Training Mode")
        essential_configs = [
            ("CNN+GRU", "UT_HAR_data", "Primary commercial model"),
            ("ResNet18", "UT_HAR_data", "Backup commercial model"),
        ]
        for model, dataset, desc in essential_configs:
            trainer.train_model(model, dataset, desc)
    else:
        # Full commercial pipeline
        trainer.commercial_training_pipeline()
    
    trainer.generate_report()
    trainer.log("🎉 Training pipeline completed!")

if __name__ == "__main__":
    main() 