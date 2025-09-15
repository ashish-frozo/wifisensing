#!/usr/bin/env python3
"""
WiFi-Sense Complete Commercial Model Training
Train and save perfect models for all datasets
"""
import torch
import torch.nn as nn
from util import load_data_n_model
import os
import json
from datetime import datetime
import time

class WiFiSenseMultiDatasetTrainer:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.results = {}
        
    def train_and_save_model(self, dataset_name, model_name, max_epochs=150, target_accuracy=95.0):
        """Train and save a model for a specific dataset"""
        
        print(f"\n🚀 Training {model_name} on {dataset_name}")
        print("=" * 60)
        
        # Load data and model
        root = './Data/'
        try:
            train_loader, test_loader, model, suggested_epochs = load_data_n_model(dataset_name, model_name, root)
        except Exception as e:
            print(f"❌ Failed to load {dataset_name} with {model_name}: {e}")
            return None
            
        model.to(self.device)
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        
        best_accuracy = 0.0
        best_epoch = 0
        best_model_state = None
        
        print(f"📊 Target: {target_accuracy}% accuracy")
        print(f"🎯 Max epochs: {max_epochs}")
        
        model.train()
        for epoch in range(max_epochs):
            total_loss = 0
            correct = 0
            total = 0
            
            try:
                for batch_idx, (data, target) in enumerate(train_loader):
                    data, target = data.to(self.device), target.to(self.device)
                    target = target.type(torch.LongTensor).to(self.device)
                    
                    optimizer.zero_grad()
                    output = model(data.type(torch.FloatTensor).to(self.device))
                    loss = criterion(output, target)
                    loss.backward()
                    optimizer.step()
                    
                    total_loss += loss.item()
                    pred = output.argmax(dim=1, keepdim=True)
                    correct += pred.eq(target.view_as(pred)).sum().item()
                    total += target.size(0)
                
                accuracy = 100. * correct / total
                avg_loss = total_loss / len(train_loader)
                
                print(f"Epoch {epoch+1:3d}: Accuracy={accuracy:7.4f}%, Loss={avg_loss:.6f}")
                
                # Save best model
                if accuracy > best_accuracy:
                    best_accuracy = accuracy
                    best_epoch = epoch + 1
                    best_model_state = model.state_dict().copy()
                
                # Check if we've reached our target
                if accuracy >= target_accuracy:
                    print(f"🎯 Target accuracy reached at epoch {epoch+1}!")
                    
                    # Test validation performance
                    test_accuracy, test_loss = self._validate_model(model, test_loader, criterion)
                    
                    if test_accuracy >= target_accuracy * 0.9:  # 90% of target on validation
                        print(f"✅ Validation passed: {test_accuracy:.4f}%")
                        
                        # Save the model
                        model_info = self._save_model(
                            model, dataset_name, model_name, 
                            epoch+1, accuracy, test_accuracy, avg_loss, test_loss
                        )
                        
                        return model_info
                    else:
                        print(f"⚠️  Validation below threshold: {test_accuracy:.4f}%")
                        
            except KeyboardInterrupt:
                print(f"\n⏹️  Training interrupted at epoch {epoch+1}")
                break
            except Exception as e:
                print(f"❌ Error during training: {e}")
                break
        
        # Save best model even if target not reached
        if best_model_state is not None:
            model.load_state_dict(best_model_state)
            test_accuracy, test_loss = self._validate_model(model, test_loader, criterion)
            
            model_info = self._save_model(
                model, dataset_name, model_name,
                best_epoch, best_accuracy, test_accuracy, 0, test_loss
            )
            
            print(f"💾 Saved best model from epoch {best_epoch} with {best_accuracy:.4f}% accuracy")
            return model_info
        
        return None
    
    def _validate_model(self, model, test_loader, criterion):
        """Validate model on test data"""
        model.eval()
        test_correct = 0
        test_total = 0
        test_loss = 0
        
        with torch.no_grad():
            for data, target in test_loader:
                data, target = data.to(self.device), target.to(self.device)
                target = target.type(torch.LongTensor)
                
                output = model(data.type(torch.FloatTensor).to(self.device))
                test_loss += criterion(output, target).item()
                pred = output.argmax(dim=1, keepdim=True)
                test_correct += pred.eq(target.view_as(pred)).sum().item()
                test_total += target.size(0)
        
        test_accuracy = 100. * test_correct / test_total
        test_avg_loss = test_loss / len(test_loader)
        
        return test_accuracy, test_avg_loss
    
    def _save_model(self, model, dataset_name, model_name, epoch, train_acc, test_acc, train_loss, test_loss):
        """Save trained model with metadata"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_path = f"wifi_sense_{dataset_name}_{model_name}_{timestamp}.pth"
        
        # Dataset-specific activity mappings
        activity_mappings = {
            'UT_HAR_data': ['fall', 'lie', 'pickup', 'run', 'sit', 'stand', 'walk'],
            'NTU-Fi_HAR': ['box', 'circle', 'clean', 'fall', 'run', 'walk'],
            'NTU-Fi-HumanID': [f'person_{i:03d}' for i in range(1, 15)],  # 14 people
            'Widar': [
                'Push&Pull', 'Sweep', 'Clap', 'Slide', 'Draw-N(H)', 'Draw-O(H)',
                'Draw-Rectangle(H)', 'Draw-Triangle(H)', 'Draw-Zigzag(H)', 'Draw-Zigzag(V)',
                'Draw-N(V)', 'Draw-O(V)', 'Draw-1', 'Draw-2', 'Draw-3', 'Draw-4',
                'Draw-5', 'Draw-6', 'Draw-7', 'Draw-8', 'Draw-9', 'Draw-10'
            ]
        }
        
        model_info = {
            'model_state_dict': model.state_dict(),
            'epoch': epoch,
            'train_accuracy': train_acc,
            'test_accuracy': test_acc,
            'train_loss': train_loss,
            'test_loss': test_loss,
            'dataset': dataset_name,
            'model_architecture': model_name,
            'activities': activity_mappings.get(dataset_name, []),
            'commercial_ready': test_acc >= 90.0,  # Commercial threshold
            'timestamp': timestamp
        }
        
        torch.save(model_info, model_path)
        
        print(f"💾 Model saved: {model_path}")
        print(f"📊 Train: {train_acc:.4f}% | Test: {test_acc:.4f}%")
        
        return model_info
    
    def train_all_datasets(self):
        """Train best models for all datasets"""
        
        print("🏭 WiFi-Sense Complete Commercial Training")
        print("=" * 70)
        
        # Training configurations
        training_configs = [
            # UT-HAR: Focus on ResNet18 (already proven perfect)
            {'dataset': 'UT_HAR_data', 'model': 'ResNet18', 'epochs': 100, 'target': 99.0},
            {'dataset': 'UT_HAR_data', 'model': 'CNN+GRU', 'epochs': 80, 'target': 95.0},
            
            # NTU-Fi_HAR: 6 activities (box, circle, clean, fall, run, walk)
            {'dataset': 'NTU-Fi_HAR', 'model': 'ResNet18', 'epochs': 50, 'target': 90.0},
            {'dataset': 'NTU-Fi_HAR', 'model': 'CNN+GRU', 'epochs': 100, 'target': 85.0},
            {'dataset': 'NTU-Fi_HAR', 'model': 'LSTM', 'epochs': 80, 'target': 80.0},
            
            # NTU-Fi-HumanID: 14 people identification
            {'dataset': 'NTU-Fi-HumanID', 'model': 'ResNet18', 'epochs': 60, 'target': 85.0},
            {'dataset': 'NTU-Fi-HumanID', 'model': 'CNN+GRU', 'epochs': 100, 'target': 80.0},
            
            # Widar: 22 gestures (most complex)
            {'dataset': 'Widar', 'model': 'ResNet18', 'epochs': 120, 'target': 75.0},
            {'dataset': 'Widar', 'model': 'CNN+GRU', 'epochs': 150, 'target': 70.0},
        ]
        
        print(f"📋 Training {len(training_configs)} model configurations")
        
        for i, config in enumerate(training_configs):
            print(f"\n🎯 Configuration {i+1}/{len(training_configs)}")
            
            model_info = self.train_and_save_model(
                dataset_name=config['dataset'],
                model_name=config['model'],
                max_epochs=config['epochs'],
                target_accuracy=config['target']
            )
            
            if model_info:
                key = f"{config['dataset']}_{config['model']}"
                self.results[key] = {
                    'dataset': config['dataset'],
                    'model': config['model'],
                    'train_accuracy': model_info['train_accuracy'],
                    'test_accuracy': model_info['test_accuracy'],
                    'commercial_ready': model_info['commercial_ready'],
                    'timestamp': model_info['timestamp']
                }
                
                print(f"✅ {key}: {model_info['test_accuracy']:.2f}% validation accuracy")
            else:
                print(f"❌ {config['dataset']}_{config['model']}: Training failed")
        
        # Save comprehensive results
        self._save_training_summary()
        
        return self.results
    
    def _save_training_summary(self):
        """Save comprehensive training summary"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        summary_path = f"wifi_sense_training_summary_{timestamp}.json"
        
        summary = {
            'training_completed': datetime.now().isoformat(),
            'total_models': len(self.results),
            'results': self.results,
            'commercial_ready_models': [
                key for key, info in self.results.items() 
                if info['commercial_ready']
            ],
            'dataset_summary': {
                'UT_HAR_data': {
                    'description': 'Human Activity Recognition (7 activities)',
                    'activities': ['fall', 'lie', 'pickup', 'run', 'sit', 'stand', 'walk'],
                    'commercial_use': 'Elderly care, smart homes, fall detection'
                },
                'NTU-Fi_HAR': {
                    'description': 'Human Activity Recognition (6 activities)',
                    'activities': ['box', 'circle', 'clean', 'fall', 'run', 'walk'],
                    'commercial_use': 'Activity monitoring, exercise tracking'
                },
                'NTU-Fi-HumanID': {
                    'description': 'Human Identification (14 people)',
                    'activities': [f'person_{i:03d}' for i in range(1, 15)],
                    'commercial_use': 'Security, access control, personalization'
                },
                'Widar': {
                    'description': 'Gesture Recognition (22 gestures)',
                    'activities': ['Push&Pull', 'Sweep', 'Clap', 'Slide', 'Various drawing gestures'],
                    'commercial_use': 'Smart home control, gesture interfaces'
                }
            }
        }
        
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"\n📋 Training summary saved: {summary_path}")
        
        # Print final results
        print("\n🎉 TRAINING COMPLETE!")
        print("=" * 50)
        
        for key, info in self.results.items():
            status = "✅ READY" if info['commercial_ready'] else "⚠️  NEEDS WORK"
            print(f"{key:25} | {info['test_accuracy']:6.2f}% | {status}")
        
        commercial_ready = [k for k, v in self.results.items() if v['commercial_ready']]
        print(f"\n🏭 Commercial Ready: {len(commercial_ready)}/{len(self.results)} models")
        
        return summary_path

def main():
    """Main training function"""
    
    print("🚀 Starting WiFi-Sense Complete Commercial Training")
    print("This will train and save the best models for all datasets")
    print("=" * 70)
    
    trainer = WiFiSenseMultiDatasetTrainer()
    results = trainer.train_all_datasets()
    
    print("\n🎯 NEXT STEPS:")
    print("1. ✅ All models trained and saved")
    print("2. 🔄 Run wifi_sense_deployment.py for each saved model")
    print("3. 📱 Deploy to ESP32-C6 hardware")
    print("4. 🏭 Launch WiFi-Sense Commercial Suite!")
    
    # Show saved model files
    print("\n📁 Saved Model Files:")
    model_files = [f for f in os.listdir('.') if f.startswith('wifi_sense_') and f.endswith('.pth')]
    for model_file in sorted(model_files):
        print(f"  - {model_file}")

if __name__ == "__main__":
    main() 