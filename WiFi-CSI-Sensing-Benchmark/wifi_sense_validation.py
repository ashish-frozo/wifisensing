#!/usr/bin/env python3
"""
WiFi-Sense Comprehensive Software Validation
Test all trained models with detailed metrics and analysis
"""
import torch
import torch.nn as nn
import numpy as np
import time
import os
import json
from datetime import datetime
from util import load_data_n_model
import psutil
import warnings
warnings.filterwarnings('ignore')

class WiFiSenseValidator:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.results = {}
        print(f"🔧 Using device: {self.device}")
        
    def load_model_from_checkpoint(self, model_path, dataset_name, model_name):
        """Load a trained model from checkpoint"""
        try:
            # Load data and model architecture
            root = './Data/'
            train_loader, test_loader, model, num_classes = load_data_n_model(dataset_name, model_name, root)
            
            # Load trained weights
            checkpoint = torch.load(model_path, map_location=self.device)
            
            # Handle different checkpoint formats
            if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                # Complete checkpoint with metadata
                model.load_state_dict(checkpoint['model_state_dict'])
                print(f"   📊 Loaded checkpoint from epoch {checkpoint.get('epoch', 'unknown')}")
                if 'test_accuracy' in checkpoint:
                    print(f"   🎯 Checkpoint accuracy: {checkpoint['test_accuracy']:.2f}%")
            else:
                # Just the state dict
                model.load_state_dict(checkpoint)
            
            model.to(self.device)
            model.eval()
            
            return model, test_loader, num_classes
        except Exception as e:
            print(f"❌ Error loading {model_path}: {str(e)}")
            return None, None, None
    
    def measure_inference_speed(self, model, test_loader, num_samples=100):
        """Measure inference speed and latency"""
        model.eval()
        times = []
        
        with torch.no_grad():
            sample_count = 0
            for inputs, _ in test_loader:
                if sample_count >= num_samples:
                    break
                    
                inputs = inputs.to(self.device)
                
                # Measure inference time
                start_time = time.time()
                outputs = model(inputs)
                end_time = time.time()
                
                inference_time = (end_time - start_time) * 1000  # Convert to milliseconds
                times.append(inference_time)
                sample_count += inputs.size(0)
        
        return {
            'avg_inference_ms': np.mean(times),
            'min_inference_ms': np.min(times),
            'max_inference_ms': np.max(times),
            'std_inference_ms': np.std(times),
            'fps': 1000 / np.mean(times) if np.mean(times) > 0 else 0
        }
    
    def measure_memory_usage(self, model):
        """Measure model memory usage"""
        # Model parameters
        param_size = sum(p.numel() * p.element_size() for p in model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in model.buffers())
        model_size_mb = (param_size + buffer_size) / (1024 * 1024)
        
        # System memory
        memory_info = psutil.virtual_memory()
        
        return {
            'model_size_mb': model_size_mb,
            'num_parameters': sum(p.numel() for p in model.parameters()),
            'system_memory_usage_percent': memory_info.percent,
            'available_memory_gb': memory_info.available / (1024**3)
        }
    
    def analyze_confidence_scores(self, model, test_loader, num_samples=500):
        """Analyze confidence score distribution"""
        model.eval()
        all_confidences = []
        correct_confidences = []
        incorrect_confidences = []
        
        with torch.no_grad():
            sample_count = 0
            for inputs, targets in test_loader:
                if sample_count >= num_samples:
                    break
                    
                inputs = inputs.to(self.device)
                targets = targets.to(self.device)
                
                outputs = model(inputs)
                probabilities = torch.softmax(outputs, dim=1)
                confidences = torch.max(probabilities, dim=1)[0]
                predictions = torch.argmax(outputs, dim=1)
                
                # Store confidences
                for i in range(len(confidences)):
                    conf = confidences[i].item()
                    all_confidences.append(conf)
                    
                    if predictions[i] == targets[i]:
                        correct_confidences.append(conf)
                    else:
                        incorrect_confidences.append(conf)
                
                sample_count += inputs.size(0)
        
        return {
            'avg_confidence': np.mean(all_confidences),
            'correct_avg_confidence': np.mean(correct_confidences) if correct_confidences else 0,
            'incorrect_avg_confidence': np.mean(incorrect_confidences) if incorrect_confidences else 0,
            'high_confidence_threshold': np.percentile(all_confidences, 90),
            'low_confidence_threshold': np.percentile(all_confidences, 10)
        }
    
    def test_model_accuracy(self, model, test_loader):
        """Test model accuracy on test set"""
        model.eval()
        correct = 0
        total = 0
        class_correct = {}
        class_total = {}
        
        with torch.no_grad():
            for inputs, targets in test_loader:
                inputs = inputs.to(self.device)
                targets = targets.to(self.device)
                
                outputs = model(inputs)
                _, predicted = torch.max(outputs.data, 1)
                
                total += targets.size(0)
                correct += (predicted == targets).sum().item()
                
                # Per-class accuracy
                for i in range(len(targets)):
                    label = targets[i].item()
                    class_correct[label] = class_correct.get(label, 0) + (predicted[i] == targets[i]).item()
                    class_total[label] = class_total.get(label, 0) + 1
        
        accuracy = 100 * correct / total
        
        # Calculate per-class accuracy
        per_class_accuracy = {}
        for class_id in class_total:
            per_class_accuracy[class_id] = 100 * class_correct[class_id] / class_total[class_id]
        
        return {
            'overall_accuracy': accuracy,
            'per_class_accuracy': per_class_accuracy,
            'total_samples': total,
            'correct_predictions': correct
        }
    
    def simulate_realtime_performance(self, model, test_loader, target_fps=2):
        """Simulate real-time performance at target FPS"""
        model.eval()
        target_interval = 1.0 / target_fps  # seconds per frame
        
        performance_data = []
        
        with torch.no_grad():
            for i, (inputs, targets) in enumerate(test_loader):
                if i >= 50:  # Test 50 frames
                    break
                
                start_time = time.time()
                
                inputs = inputs.to(self.device)
                outputs = model(inputs)
                predictions = torch.argmax(outputs, dim=1)
                confidences = torch.max(torch.softmax(outputs, dim=1), dim=1)[0]
                
                inference_time = time.time() - start_time
                
                # Check if we can meet target FPS
                meets_target = inference_time <= target_interval
                
                performance_data.append({
                    'frame': i,
                    'inference_time': inference_time,
                    'meets_target': meets_target,
                    'avg_confidence': confidences.mean().item()
                })
                
                # Simulate real-time delay
                if inference_time < target_interval:
                    time.sleep(target_interval - inference_time)
        
        successful_frames = sum(1 for p in performance_data if p['meets_target'])
        realtime_success_rate = successful_frames / len(performance_data) * 100
        
        return {
            'target_fps': target_fps,
            'realtime_success_rate': realtime_success_rate,
            'avg_inference_time': np.mean([p['inference_time'] for p in performance_data]),
            'avg_confidence_realtime': np.mean([p['avg_confidence'] for p in performance_data])
        }
    
    def validate_model(self, model_path, dataset_name, model_name):
        """Complete validation of a single model"""
        print(f"\n🔍 Validating: {os.path.basename(model_path)}")
        print(f"📊 Dataset: {dataset_name} | Model: {model_name}")
        print("=" * 60)
        
        # Load model
        model, test_loader, num_classes = self.load_model_from_checkpoint(model_path, dataset_name, model_name)
        if model is None:
            return None
        
        validation_results = {
            'model_path': model_path,
            'dataset': dataset_name,
            'model_type': model_name,
            'num_classes': num_classes,
            'validation_time': datetime.now().isoformat()
        }
        
        # 1. Accuracy Testing
        print("📈 Testing accuracy...")
        accuracy_results = self.test_model_accuracy(model, test_loader)
        validation_results['accuracy'] = accuracy_results
        print(f"   ✅ Overall Accuracy: {accuracy_results['overall_accuracy']:.2f}%")
        
        # 2. Inference Speed
        print("⚡ Measuring inference speed...")
        speed_results = self.measure_inference_speed(model, test_loader)
        validation_results['performance'] = speed_results
        print(f"   ⚡ Average Inference: {speed_results['avg_inference_ms']:.2f}ms")
        print(f"   🎯 FPS Capability: {speed_results['fps']:.1f} FPS")
        
        # 3. Memory Usage
        print("🧠 Analyzing memory usage...")
        memory_results = self.measure_memory_usage(model)
        validation_results['memory'] = memory_results
        print(f"   💾 Model Size: {memory_results['model_size_mb']:.2f} MB")
        print(f"   🔢 Parameters: {memory_results['num_parameters']:,}")
        
        # 4. Confidence Analysis
        print("📊 Analyzing confidence scores...")
        confidence_results = self.analyze_confidence_scores(model, test_loader)
        validation_results['confidence'] = confidence_results
        print(f"   📈 Average Confidence: {confidence_results['avg_confidence']:.3f}")
        print(f"   ✅ Correct Predictions Confidence: {confidence_results['correct_avg_confidence']:.3f}")
        
        # 5. Real-time Simulation
        print("🎬 Simulating real-time performance...")
        realtime_results = self.simulate_realtime_performance(model, test_loader)
        validation_results['realtime'] = realtime_results
        print(f"   🎯 Real-time Success Rate: {realtime_results['realtime_success_rate']:.1f}%")
        
        # Commercial Readiness Assessment
        commercial_score = self.assess_commercial_readiness(validation_results)
        validation_results['commercial_assessment'] = commercial_score
        
        print(f"\n🏆 Commercial Readiness Score: {commercial_score['overall_score']}/100")
        print(f"📋 Recommendation: {commercial_score['recommendation']}")
        
        return validation_results
    
    def assess_commercial_readiness(self, results):
        """Assess commercial readiness based on validation results"""
        score = 0
        factors = []
        
        # Accuracy Score (40 points)
        accuracy = results['accuracy']['overall_accuracy']
        if accuracy >= 95:
            accuracy_score = 40
            factors.append("✅ Excellent accuracy")
        elif accuracy >= 90:
            accuracy_score = 35
            factors.append("✅ Good accuracy")
        elif accuracy >= 85:
            accuracy_score = 30
            factors.append("⚠️ Acceptable accuracy")
        else:
            accuracy_score = 20
            factors.append("❌ Poor accuracy")
        score += accuracy_score
        
        # Performance Score (25 points)
        fps = results['performance']['fps']
        if fps >= 10:
            perf_score = 25
            factors.append("✅ Excellent performance")
        elif fps >= 5:
            perf_score = 20
            factors.append("✅ Good performance")
        elif fps >= 2:
            perf_score = 15
            factors.append("⚠️ Acceptable performance")
        else:
            perf_score = 10
            factors.append("❌ Poor performance")
        score += perf_score
        
        # Memory Efficiency (20 points)
        model_size = results['memory']['model_size_mb']
        if model_size <= 10:
            memory_score = 20
            factors.append("✅ Excellent memory efficiency")
        elif model_size <= 50:
            memory_score = 15
            factors.append("✅ Good memory efficiency")
        elif model_size <= 100:
            memory_score = 10
            factors.append("⚠️ Acceptable memory usage")
        else:
            memory_score = 5
            factors.append("❌ High memory usage")
        score += memory_score
        
        # Confidence Score (15 points)
        conf_diff = results['confidence']['correct_avg_confidence'] - results['confidence']['incorrect_avg_confidence']
        if conf_diff >= 0.3:
            conf_score = 15
            factors.append("✅ Excellent confidence discrimination")
        elif conf_diff >= 0.2:
            conf_score = 12
            factors.append("✅ Good confidence discrimination")
        elif conf_diff >= 0.1:
            conf_score = 8
            factors.append("⚠️ Acceptable confidence discrimination")
        else:
            conf_score = 5
            factors.append("❌ Poor confidence discrimination")
        score += conf_score
        
        # Determine recommendation
        if score >= 85:
            recommendation = "🚀 DEPLOY IMMEDIATELY - Ready for commercial use"
        elif score >= 70:
            recommendation = "✅ READY FOR PILOT - Good for testing"
        elif score >= 55:
            recommendation = "⚠️ NEEDS IMPROVEMENT - Additional training recommended"
        else:
            recommendation = "❌ NOT READY - Significant improvements needed"
        
        return {
            'overall_score': score,
            'accuracy_score': accuracy_score,
            'performance_score': perf_score,
            'memory_score': memory_score,
            'confidence_score': conf_score,
            'factors': factors,
            'recommendation': recommendation
        }
    
    def run_comprehensive_validation(self):
        """Run validation on all available models"""
        print("🎯 WiFi-Sense Comprehensive Software Validation")
        print("=" * 60)
        print(f"🔧 Device: {self.device}")
        print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Define models to test
        models_to_test = [
            ('wifi_sense_perfect_resnet18_20250702_132041.pth', 'UT_HAR_data', 'ResNet18'),
            ('wifi_sense_UT_HAR_data_ResNet18_20250702_144743.pth', 'UT_HAR_data', 'ResNet18'),
            ('wifi_sense_UT_HAR_data_CNN+GRU_20250702_145842.pth', 'UT_HAR_data', 'CNN+GRU'),
            ('wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth', 'NTU-Fi_HAR', 'ResNet18'),
            ('wifi_sense_NTU-Fi_HAR_CNN+GRU_20250702_150806.pth', 'NTU-Fi_HAR', 'CNN+GRU'),
            ('wifi_sense_NTU-Fi_HAR_LSTM_20250702_150818.pth', 'NTU-Fi_HAR', 'LSTM'),
            ('wifi_sense_NTU-Fi-HumanID_ResNet18_20250702_151008.pth', 'NTU-Fi-HumanID', 'ResNet18'),
            ('wifi_sense_NTU-Fi-HumanID_CNN+GRU_20250702_151752.pth', 'NTU-Fi-HumanID', 'CNN+GRU'),
        ]
        
        all_results = []
        
        for model_path, dataset, model_type in models_to_test:
            if os.path.exists(model_path):
                result = self.validate_model(model_path, dataset, model_type)
                if result:
                    all_results.append(result)
                    self.results[model_path] = result
            else:
                print(f"⚠️ Model not found: {model_path}")
        
        # Generate comprehensive report
        self.generate_validation_report(all_results)
        
        return all_results
    
    def generate_validation_report(self, results):
        """Generate comprehensive validation report"""
        print("\n" + "="*80)
        print("📊 COMPREHENSIVE VALIDATION REPORT")
        print("="*80)
        
        # Summary table
        print("\n📋 MODEL PERFORMANCE SUMMARY")
        print("-" * 80)
        print(f"{'Model':<35} {'Accuracy':<10} {'FPS':<8} {'Size(MB)':<10} {'Score':<8}")
        print("-" * 80)
        
        best_models = {'accuracy': None, 'speed': None, 'efficiency': None, 'overall': None}
        best_values = {'accuracy': 0, 'speed': 0, 'efficiency': float('inf'), 'overall': 0}
        
        for result in results:
            model_name = os.path.basename(result['model_path']).replace('wifi_sense_', '').replace('.pth', '')[:30]
            accuracy = result['accuracy']['overall_accuracy']
            fps = result['performance']['fps']
            size = result['memory']['model_size_mb']
            score = result['commercial_assessment']['overall_score']
            
            print(f"{model_name:<35} {accuracy:<10.1f} {fps:<8.1f} {size:<10.1f} {score:<8}")
            
            # Track best models
            if accuracy > best_values['accuracy']:
                best_values['accuracy'] = accuracy
                best_models['accuracy'] = result
            
            if fps > best_values['speed']:
                best_values['speed'] = fps
                best_models['speed'] = result
                
            if size < best_values['efficiency']:
                best_values['efficiency'] = size
                best_models['efficiency'] = result
                
            if score > best_values['overall']:
                best_values['overall'] = score
                best_models['overall'] = result
        
        # Best model recommendations
        print("\n🏆 BEST MODEL RECOMMENDATIONS")
        print("-" * 50)
        
        if best_models['overall']:
            print(f"🥇 Best Overall: {os.path.basename(best_models['overall']['model_path'])}")
            print(f"   📊 Score: {best_models['overall']['commercial_assessment']['overall_score']}/100")
            print(f"   🎯 Recommendation: {best_models['overall']['commercial_assessment']['recommendation']}")
        
        if best_models['accuracy']:
            print(f"🎯 Highest Accuracy: {os.path.basename(best_models['accuracy']['model_path'])}")
            print(f"   📈 Accuracy: {best_models['accuracy']['accuracy']['overall_accuracy']:.1f}%")
        
        if best_models['speed']:
            print(f"⚡ Fastest: {os.path.basename(best_models['speed']['model_path'])}")
            print(f"   🚀 FPS: {best_models['speed']['performance']['fps']:.1f}")
        
        if best_models['efficiency']:
            print(f"💾 Most Efficient: {os.path.basename(best_models['efficiency']['model_path'])}")
            print(f"   📦 Size: {best_models['efficiency']['memory']['model_size_mb']:.1f} MB")
        
        # Save detailed results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"wifi_sense_validation_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump({
                'validation_timestamp': timestamp,
                'summary': {
                    'total_models_tested': len(results),
                    'best_models': {k: os.path.basename(v['model_path']) if v else None for k, v in best_models.items()}
                },
                'detailed_results': results
            }, f, indent=2)
        
        print(f"\n📁 Detailed report saved: {report_file}")
        print(f"🎯 Validation completed: {len(results)} models tested")

def main():
    """Main validation function"""
    validator = WiFiSenseValidator()
    results = validator.run_comprehensive_validation()
    
    print("\n🎉 Software validation completed!")
    print("💡 Next steps:")
    print("   1. Review the validation report")
    print("   2. Select best model for deployment")
    print("   3. Proceed with ESP32-C6 hardware testing")

if __name__ == "__main__":
    main() 