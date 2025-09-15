#!/usr/bin/env python3
"""
Comprehensive Model Diagnostic Script
=====================================

This script diagnoses why the NTU-Fi ResNet model is biased toward "circle" predictions.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import matplotlib.pyplot as plt
from wifi_sense_inference_server import NTU_Fi_ResNet18, Block

def load_model():
    """Load the trained model"""
    model = NTU_Fi_ResNet18(num_classes=6)
    checkpoint = torch.load('wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth', map_location='cpu')
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    return model, checkpoint

def test_model_layers(model, test_tensor):
    """Test intermediate layers of the model"""
    print(f"\n🔍 Layer-by-layer analysis:")
    print(f"Input shape: {test_tensor.shape}")
    print(f"Input stats: min={test_tensor.min():.3f}, max={test_tensor.max():.3f}, mean={test_tensor.mean():.3f}")
    
    with torch.no_grad():
        x = test_tensor
        
        # Reshape layer
        x = model.reshape(x)
        print(f"After reshape: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # Conv1 + BN + ReLU
        x = model.relu(model.batch_norm1(model.conv1(x)))
        print(f"After conv1: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # Max pool
        x = model.max_pool(x)
        print(f"After max_pool: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # ResNet layers
        x = model.layer1(x)
        print(f"After layer1: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        x = model.layer2(x)
        print(f"After layer2: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        x = model.layer3(x)
        print(f"After layer3: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        x = model.layer4(x)
        print(f"After layer4: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # Global average pooling
        x = model.avgpool(x)
        print(f"After avgpool: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # Flatten
        x = x.reshape(x.shape[0], -1)
        print(f"After flatten: {x.shape}, mean={x.mean():.3f}, std={x.std():.3f}")
        
        # Final classification
        x = model.fc(x)
        print(f"Final output: {x.shape}, values={x.squeeze().detach().numpy()}")
        
        # Softmax
        probabilities = F.softmax(x, dim=1)
        print(f"Probabilities: {probabilities.squeeze().detach().numpy()}")
        
        return x, probabilities

def test_different_inputs(model):
    """Test the model with different input distributions"""
    activity_names = ['box', 'circle', 'clean', 'fall', 'run', 'walk']
    
    print("\n🧪 Testing different input distributions:")
    
    test_cases = [
        ("All zeros", np.zeros((1, 3, 114, 500))),
        ("All ones", np.ones((1, 3, 114, 500))),
        ("Random normal (0,1)", np.random.normal(0, 1, (1, 3, 114, 500))),
        ("Random normal (100,50)", np.random.normal(100, 50, (1, 3, 114, 500))),
        ("Random normal (5000,1000)", np.random.normal(5000, 1000, (1, 3, 114, 500))),
        ("High values", np.full((1, 3, 114, 500), 10000)),
        ("Low values", np.full((1, 3, 114, 500), -10000)),
    ]
    
    for name, data in test_cases:
        # Apply NTU-Fi normalization
        normalized_data = (data - 42.3199) / 4.9802
        test_tensor = torch.from_numpy(normalized_data).float()
        
        with torch.no_grad():
            outputs = model(test_tensor)
            probabilities = F.softmax(outputs, dim=1)
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0][predicted_class].item()
            
        print(f"  {name:25} -> {activity_names[predicted_class]} ({confidence:.3f})")
        
        # Show top 3 predictions
        probs = probabilities.squeeze().detach().numpy()
        top_indices = np.argsort(probs)[::-1][:3]
        print(f"    Top 3: {', '.join([f'{activity_names[i]}({probs[i]:.3f})' for i in top_indices])}")

def analyze_model_weights(model):
    """Analyze the model weights for bias"""
    print("\n🔍 Analyzing model weights:")
    
    # Check final layer weights
    fc_weights = model.fc.weight.data
    fc_bias = model.fc.bias.data
    
    print(f"Final layer weights shape: {fc_weights.shape}")
    print(f"Final layer bias: {fc_bias}")
    
    # Check if any class has significantly higher bias
    activity_names = ['box', 'circle', 'clean', 'fall', 'run', 'walk']
    for i, (name, bias) in enumerate(zip(activity_names, fc_bias)):
        print(f"  {name:10}: bias={bias:.3f}, weight_norm={torch.norm(fc_weights[i]):.3f}")
    
    # Check if weights are reasonable
    print(f"\nWeight statistics:")
    print(f"  Mean: {fc_weights.mean():.3f}")
    print(f"  Std: {fc_weights.std():.3f}")
    print(f"  Min: {fc_weights.min():.3f}")
    print(f"  Max: {fc_weights.max():.3f}")

def check_training_info(checkpoint):
    """Check training information from checkpoint"""
    print("\n📊 Training information:")
    for key, value in checkpoint.items():
        if key != 'model_state_dict':
            print(f"  {key}: {value}")

def main():
    print("🔍 NTU-Fi ResNet Model Diagnostic")
    print("=" * 50)
    
    # Load model
    model, checkpoint = load_model()
    print("✅ Model loaded successfully!")
    
    # Check training info
    check_training_info(checkpoint)
    
    # Analyze model weights
    analyze_model_weights(model)
    
    # Test with different inputs
    test_different_inputs(model)
    
    # Detailed layer analysis with one example
    print("\n🔍 Detailed layer analysis:")
    test_data = np.random.normal(5000, 1000, (1, 3, 114, 500)).astype(np.float32)
    test_data = (test_data - 42.3199) / 4.9802
    test_tensor = torch.from_numpy(test_data).float()
    
    outputs, probabilities = test_model_layers(model, test_tensor)
    
    print("\n🎯 CONCLUSIONS:")
    print("=" * 30)
    print("Based on the analysis above, the model appears to be:")
    
    # Simple bias check
    if probabilities.squeeze()[1] > 0.4:  # circle class index
        print("❌ BIASED toward 'circle' class")
        print("   This suggests the model was not trained properly or")
        print("   the weights are from an undertrained/overfitted model")
    else:
        print("✅ Showing reasonable diversity in predictions")
        
if __name__ == "__main__":
    main() 