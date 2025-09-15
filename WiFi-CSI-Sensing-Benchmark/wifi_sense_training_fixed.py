#!/usr/bin/env python3
"""
WiFi-Sense Commercial Training Script (Fixed Version)
====================================================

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
import os
from datetime import datetime

class WiFiSenseTrainer:
    def __init__(self):
        self.results = {}
        
    def log(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def train_model(self, model, dataset, description=""):
        """Train a single model with real-time output"""
        self.log(f"🚀 Starting training: {model} on {dataset}")
        self.log(f"   Purpose: {description}")
        self.log(f"   Expected duration: ~{self.get_expected_duration(model, dataset)} minutes")
        
        start_time = time.time()
        
        try:
            # Run training with real-time output
            process = subprocess.Popen([
                'python', 'run.py', 
                '--model', model, 
                '--dataset', dataset
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
               universal_newlines=True, bufsize=1)
            
            # Capture output
            stdout_lines = []
            stderr_lines = []
            
            # Read output in real-time
            while True:
                output = process.stdout.readline()
                error = process.stderr.readline()
                
                if output:
                    print(f"    {output.strip()}")
                    stdout_lines.append(output.strip())
                
                if error:
                    print(f"    ERROR: {error.strip()}")
                    stderr_lines.append(error.strip())
                
                if process.poll() is not None:
                    # Process finished, read remaining output
                    remaining_out = process.stdout.read()
                    remaining_err = process.stderr.read()
                    if remaining_out:
                        stdout_lines.extend(remaining_out.split('\n'))
                    if remaining_err:
                        stderr_lines.extend(remaining_err.split('\n'))
                    break
            
            end_time = time.time()
            duration = end_time - start_time
            
            if process.returncode == 0:
                self.log(f"✅ Completed: {model} on {dataset} ({duration:.1f}s)")
                
                # Extract final accuracy
                final_accuracy = self.extract_final_accuracy(stdout_lines)
                
                self.results[f"{model}_{dataset}"] = {
                    'status': 'success',
                    'duration': duration,
                    'final_accuracy': final_accuracy,
                    'output': '\n'.join(stdout_lines)
                }
            else:
                self.log(f"❌ Failed: {model} on {dataset} (Return code: {process.returncode})")
                self.results[f"{model}_{dataset}"] = {
                    'status': 'failed',
                    'duration': duration,
                    'error': '\n'.join(stderr_lines),
                    'return_code': process.returncode
                }
                
        except Exception as e:
            self.log(f"💥 Exception during training {model} on {dataset}: {str(e)}")
            self.results[f"{model}_{dataset}"] = {
                'status': 'exception',
                'error': str(e)
            }
    
    def extract_final_accuracy(self, output_lines):
        """Extract the final validation accuracy from output"""
        for line in reversed(output_lines):
            if 'validation accuracy' in line.lower():
                try:
                    # Extract accuracy percentage
                    import re
                    accuracy_match = re.search(r'accuracy[:\s]*([\d.]+)', line.lower())
                    if accuracy_match:
                        return float(accuracy_match.group(1))
                except:
                    pass
        return None
    
    def get_expected_duration(self, model, dataset):
        """Estimate training duration based on model and dataset"""
        duration_map = {
            ('CNN+GRU', 'UT_HAR_data'): 15,
            ('ResNet18', 'UT_HAR_data'): 20,
            ('LSTM', 'UT_HAR_data'): 12,
            ('CNN+GRU', 'NTU-Fi_HAR'): 8,
            ('ResNet18', 'NTU-Fi_HAR'): 10,
            ('CNN+GRU', 'Widar'): 25,
            ('ViT', 'Widar'): 30,
        }
        return duration_map.get((model, dataset), 15)
            
    def commercial_training_pipeline(self):
        """Execute the complete commercial training pipeline"""
        
        self.log("🏭 Starting WiFi-Sense Commercial Training Pipeline")
        self.log("=" * 60)
        
        training_configs = [
            # Phase 1: Core Activity Recognition (UT-HAR) - PRIORITY
            ("ResNet18", "UT_HAR_data", "🥇 PRIMARY: Fast & reliable fall detection"),
            ("CNN+GRU", "UT_HAR_data", "🥈 SECONDARY: Real-time activity recognition"),
            ("LSTM", "UT_HAR_data", "🥉 SPECIALIST: Movement pattern analysis"),
            
            # Phase 2: Enhanced Recognition (NTU-Fi) - VALIDATION
            ("ResNet18", "NTU-Fi_HAR", "🔍 VALIDATION: Cross-dataset robustness"),
            ("CNN+GRU", "NTU-Fi_HAR", "🔍 ENHANCED: Additional activity patterns"),
            
            # Phase 3: Future Gesture Control (Widar) - FUTURE
            ("CNN+GRU", "Widar", "🚀 FUTURE: Gesture control interface"),
            ("ViT", "Widar", "🧠 ADVANCED: Complex gesture recognition"),
        ]
        
        total_models = len(training_configs)
        for i, (model, dataset, description) in enumerate(training_configs, 1):
            self.log(f"📊 PHASE {i}/{total_models}: {description}")
            self.train_model(model, dataset, description)
            
            if i < total_models:  # Don't sleep after the last model
                self.log("⏳ Brief pause before next training...")
                time.sleep(3)
            
    def quick_training_pipeline(self):
        """Execute essential models only for quick validation"""
        self.log("🏃 Quick Training Mode - Essential Models Only")
        self.log("=" * 60)
        
        essential_configs = [
            ("ResNet18", "UT_HAR_data", "🥇 PRIMARY: Essential fall detection model"),
            ("CNN+GRU", "UT_HAR_data", "🥈 SECONDARY: Essential activity recognition"),
        ]
        
        for i, (model, dataset, desc) in enumerate(essential_configs, 1):
            self.log(f"📊 ESSENTIAL {i}/{len(essential_configs)}: {desc}")
            self.train_model(model, dataset, desc)
            if i < len(essential_configs):
                time.sleep(3)
                
    def generate_report(self):
        """Generate a comprehensive training report"""
        self.log("📋 Generating Comprehensive Training Report")
        self.log("=" * 60)
        
        report = []
        report.append("# 🏭 WiFi-Sense Commercial Training Results")
        report.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**Total Models Trained:** {len(self.results)}")
        report.append("")
        
        # Summary section
        successful = sum(1 for r in self.results.values() if r['status'] == 'success')
        failed = len(self.results) - successful
        
        report.append("## 📊 Training Summary")
        report.append(f"- ✅ **Successful:** {successful}")
        report.append(f"- ❌ **Failed:** {failed}")
        report.append(f"- 📈 **Success Rate:** {(successful/len(self.results)*100):.1f}%")
        report.append("")
        
        # Detailed results
        report.append("## 🔍 Detailed Results")
        
        for config, result in self.results.items():
            model, dataset = config.split('_', 1)
            report.append(f"### {model} on {dataset}")
            
            if result['status'] == 'success':
                report.append(f"- **Status:** ✅ SUCCESS")
                report.append(f"- **Duration:** {result['duration']:.1f} seconds")
                if result.get('final_accuracy'):
                    report.append(f"- **Final Accuracy:** {result['final_accuracy']:.2f}%")
                report.append("- **Commercial Viability:** HIGH ✅")
            else:
                report.append(f"- **Status:** ❌ {result['status'].upper()}")
                if 'duration' in result:
                    report.append(f"- **Duration:** {result['duration']:.1f} seconds")
                report.append("- **Commercial Viability:** NEEDS INVESTIGATION ⚠️")
            
            report.append("")
            
        # Commercial recommendations
        report.append("## 🚀 Commercial Deployment Recommendations")
        
        best_models = []
        for config, result in self.results.items():
            if result['status'] == 'success':
                model, dataset = config.split('_', 1)
                accuracy = result.get('final_accuracy', 0)
                best_models.append((model, dataset, accuracy, result['duration']))
        
        # Sort by accuracy (descending)
        best_models.sort(key=lambda x: x[2] if x[2] else 0, reverse=True)
        
        if best_models:
            report.append("### 🏆 Top Performing Models:")
            for i, (model, dataset, accuracy, duration) in enumerate(best_models[:3], 1):
                accuracy_str = f"{accuracy:.1f}%" if accuracy else "N/A"
                report.append(f"{i}. **{model}** on {dataset}: {accuracy_str} accuracy ({duration:.0f}s training)")
        
        report.append("")
        report.append("### 💼 Commercial Deployment Priority:")
        report.append("1. **Phase 1:** Use best performing UT_HAR model for core activities")
        report.append("2. **Phase 2:** Validate with NTU-Fi models for robustness")  
        report.append("3. **Phase 3:** Deploy Widar models for gesture control features")
        
        # Save report
        with open('wifi_sense_commercial_report.md', 'w') as f:
            f.write('\n'.join(report))
            
        self.log("📄 Comprehensive report saved to: wifi_sense_commercial_report.md")
        
        # Print summary to console
        self.log("📊 TRAINING COMPLETE - SUMMARY:")
        self.log(f"   ✅ Successful: {successful}/{len(self.results)} models")
        if best_models and best_models[0][2]:
            self.log(f"   🏆 Best Model: {best_models[0][0]} on {best_models[0][1]} ({best_models[0][2]:.1f}% accuracy)")

def main():
    parser = argparse.ArgumentParser(description='WiFi-Sense Commercial Training (Fixed)')
    parser.add_argument('--quick', action='store_true', 
                       help='Quick training with essential models only (2 models)')
    parser.add_argument('--full', action='store_true',
                       help='Full commercial pipeline (7 models)')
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
        trainer.quick_training_pipeline()
    elif args.full:
        # Full commercial pipeline
        trainer.commercial_training_pipeline()
    else:
        # Default: Quick training
        trainer.log("🔧 No specific mode selected, running QUICK training")
        trainer.quick_training_pipeline()
    
    trainer.generate_report()
    trainer.log("🎉 WiFi-Sense Training Pipeline Completed!")

if __name__ == "__main__":
    main() 