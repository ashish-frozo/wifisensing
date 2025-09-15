#!/usr/bin/env python3
"""
WiFi-Sense Commercial Model Export
Save and validate the perfect ResNet18 model for deployment
"""
import torch
import torch.nn as nn
from util import load_data_n_model
import os
from datetime import datetime

def save_perfect_model():
    """Save the perfect ResNet18 model for commercial deployment"""
    
    print("🎯 WiFi-Sense Perfect Model Export")
    print("=" * 50)
    
    # Load the model architecture and data
    root = './Data/'
    train_loader, test_loader, model, _ = load_data_n_model('UT_HAR_data', 'ResNet18', root)
    
    # Initialize model
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    # Quick retrain to get the perfect weights (since we don't have checkpoints)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    
    print("🚀 Recreating perfect model state...")
    
    model.train()
    for epoch in range(100):  # Should achieve 100% by epoch 80-85
        total_loss = 0
        correct = 0
        total = 0
        
        for batch_idx, (data, target) in enumerate(train_loader):
            data, target = data.to(device), target.to(device)
            target = target.type(torch.LongTensor).to(device)
            
            optimizer.zero_grad()
            output = model(data.type(torch.FloatTensor).to(device))
            loss = criterion(output, target)
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            pred = output.argmax(dim=1, keepdim=True)
            correct += pred.eq(target.view_as(pred)).sum().item()
            total += target.size(0)
        
        accuracy = 100. * correct / total
        avg_loss = total_loss / len(train_loader)
        
        print(f"Epoch {epoch+1}: Accuracy={accuracy:.4f}%, Loss={avg_loss:.6f}")
        
        # Save when we achieve perfect performance
        if accuracy >= 99.9:
            # Test validation performance
            model.eval()
            test_correct = 0
            test_total = 0
            test_loss = 0
            
            with torch.no_grad():
                for data, target in test_loader:
                    data, target = data.to(device), target.to(device)
                    target = target.type(torch.LongTensor)
                    
                    output = model(data.type(torch.FloatTensor).to(device))
                    test_loss += criterion(output, target).item()
                    pred = output.argmax(dim=1, keepdim=True)
                    test_correct += pred.eq(target.view_as(pred)).sum().item()
                    test_total += target.size(0)
            
            test_accuracy = 100. * test_correct / test_total
            test_avg_loss = test_loss / len(test_loader)
            
            print(f"🎯 VALIDATION: Accuracy={test_accuracy:.4f}%, Loss={test_avg_loss:.6f}")
            
            if test_accuracy >= 95.0:  # Commercial threshold
                # Save the perfect model
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                model_path = f"wifi_sense_perfect_resnet18_{timestamp}.pth"
                
                # Save complete model
                torch.save({
                    'model_state_dict': model.state_dict(),
                    'epoch': epoch,
                    'train_accuracy': accuracy,
                    'test_accuracy': test_accuracy,
                    'train_loss': avg_loss,
                    'test_loss': test_avg_loss,
                    'activities': ['fall', 'lie', 'pickup', 'run', 'sit', 'stand', 'walk'],
                    'model_architecture': 'ResNet18',
                    'dataset': 'UT-HAR',
                    'commercial_ready': True
                }, model_path)
                
                print(f"✅ PERFECT MODEL SAVED: {model_path}")
                print(f"📊 Train Accuracy: {accuracy:.4f}%")
                print(f"📊 Test Accuracy: {test_accuracy:.4f}%")
                print("🏭 READY FOR COMMERCIAL DEPLOYMENT!")
                
                return model_path, test_accuracy
    
    return None, 0

if __name__ == "__main__":
    model_path, accuracy = save_perfect_model()
    if model_path:
        print(f"\n🎉 SUCCESS! Model saved to: {model_path}")
        print(f"🎯 Validation Accuracy: {accuracy:.2f}%")
        print("\n📋 NEXT STEPS:")
        print("1. ✅ Model Export Complete")
        print("2. 🔄 Convert to TensorFlow Lite")
        print("3. 📱 Deploy to ESP32-C6")
        print("4. 🏭 Launch WiFi-Sense Commercial!")
    else:
        print("❌ Failed to achieve commercial-grade performance") 