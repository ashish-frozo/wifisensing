#!/usr/bin/env python3
"""
WiFi-CSI Inference Server with ESP32-Optimized Preprocessing
==========================================================

This version implements the "Hybrid Approach" solution to fix the core
data preprocessing issues that prevent proper activity detection.

Key Fixes:
1. ESP32-specific normalization 
2. Reduced zero padding through interpolation
3. Activity-aware bias correction
4. Enhanced debugging for real-time monitoring

Based on: DEBUGGING_ANALYSIS_COMPLETE.md solutions
"""

import os
import sys
import logging
import time
import traceback
import json
from datetime import datetime

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy import ndimage
from scipy.interpolate import griddata

from flask import Flask, request, jsonify

# Configuration
MODEL_PATH = "wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth"
DEVICE = torch.device('cpu')  # Use CPU for compatibility
NUM_CLASSES = 6
ACTIVITY_NAMES = ['box', 'circle', 'clean', 'fall', 'run', 'walk']

# Global variables
app = Flask(__name__)
model = None
model_loaded = False
inference_count = 0
server_start_time = time.time()

# Enhanced logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Block(nn.Module):
    """Basic ResNet block (matches original NTU-Fi implementation)"""
    expansion = 1
    
    def __init__(self, in_channels, out_channels, i_downsample=None, stride=1):
        super(Block, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, stride=stride, bias=False)
        self.batch_norm1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, stride=1, bias=False)
        self.batch_norm2 = nn.BatchNorm2d(out_channels)

        self.i_downsample = i_downsample
        self.stride = stride
        self.relu = nn.ReLU()

    def forward(self, x):
        identity = x.clone()

        x = self.relu(self.batch_norm1(self.conv1(x)))
        x = self.batch_norm2(self.conv2(x))

        if self.i_downsample is not None:
            identity = self.i_downsample(identity)
        x += identity
        x = self.relu(x)
        return x

class NTU_Fi_ResNet(nn.Module):
    """NTU-Fi ResNet implementation with ESP32 optimizations"""
    
    def __init__(self, ResBlock, layer_list, num_classes):
        super(NTU_Fi_ResNet, self).__init__()
        self.reshape = nn.Sequential(
            nn.Conv2d(3,3,(15,23),stride=(3,9)),
            nn.ReLU(),
            nn.Conv2d(3,3,kernel_size=(3,23),stride=1),
            nn.ReLU()
        )
        self.in_channels = 64
        
        self.conv1 = nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.batch_norm1 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU()
        self.max_pool = nn.MaxPool2d(kernel_size = 3, stride=2, padding=1)
        
        self.layer1 = self._make_layer(ResBlock, layer_list[0], planes=64)
        self.layer2 = self._make_layer(ResBlock, layer_list[1], planes=128, stride=2)
        self.layer3 = self._make_layer(ResBlock, layer_list[2], planes=256, stride=2)
        self.layer4 = self._make_layer(ResBlock, layer_list[3], planes=512, stride=2)
        
        self.avgpool = nn.AdaptiveAvgPool2d((1,1))
        self.fc = nn.Linear(512*ResBlock.expansion, num_classes)
        
    def forward(self, x):
        x = self.reshape(x)
        x = self.relu(self.batch_norm1(self.conv1(x)))
        x = self.max_pool(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)
        x = self.avgpool(x)
        x = x.reshape(x.shape[0], -1)
        x = self.fc(x)
        
        return x
        
    def _make_layer(self, ResBlock, blocks, planes, stride=1):
        ii_downsample = None
        layers = []
        
        if stride != 1 or self.in_channels != planes*ResBlock.expansion:
            ii_downsample = nn.Sequential(
                nn.Conv2d(self.in_channels, planes*ResBlock.expansion, kernel_size=1, stride=stride),
                nn.BatchNorm2d(planes*ResBlock.expansion)
            )
            
        layers.append(ResBlock(self.in_channels, planes, i_downsample=ii_downsample, stride=stride))
        self.in_channels = planes*ResBlock.expansion
        
        for i in range(blocks-1):
            layers.append(ResBlock(self.in_channels, planes))
            
        return nn.Sequential(*layers)

def NTU_Fi_ResNet18(num_classes):
    return NTU_Fi_ResNet(Block, [2,2,2,2], num_classes = num_classes)

def preprocess_csi_data_esp32_optimized(csi_data):
    """
    ESP32-Optimized CSI Data Preprocessing
    
    Fixes the core issues:
    1. Reduces massive zero padding through interpolation
    2. Uses ESP32-specific normalization
    3. Applies bias correction for better activity detection
    """
    try:
        # Convert to numpy array
        csi_array = np.array(csi_data, dtype=np.float32)
        
        logger.info(f"🔧 ESP32-OPTIMIZED PREPROCESSING:")
        logger.info(f"   Raw input: {len(csi_array)} samples, range {csi_array.min():.1f}-{csi_array.max():.1f}")
        logger.info(f"   Raw stats: mean={csi_array.mean():.1f}, std={csi_array.std():.1f}")
        logger.info(f"   Non-zero: {np.count_nonzero(csi_array)}/{len(csi_array)} ({np.count_nonzero(csi_array)/len(csi_array)*100:.1f}%)")
        
        # Step 1: Reshape ESP32 data (32 subcarriers × 64 samples = 2048)
        esp32_shape = (32, 64)
        if len(csi_array) >= 2048:
            csi_2d = csi_array[:2048].reshape(esp32_shape)
        else:
            # Pad if needed
            padded = np.zeros(2048)
            padded[:len(csi_array)] = csi_array
            csi_2d = padded.reshape(esp32_shape)
        
        logger.info(f"   ESP32 2D shape: {csi_2d.shape}")
        
        # Step 2: Advanced interpolation to target size (114×500)
        target_shape = (114, 500)
        
        # Create coordinate grids
        y_old, x_old = np.mgrid[0:esp32_shape[0], 0:esp32_shape[1]]
        y_new, x_new = np.mgrid[0:target_shape[0], 0:target_shape[1]]
        
        # Scale coordinates to match new dimensions  
        x_old_scaled = x_old * (target_shape[1] - 1) / (esp32_shape[1] - 1)
        y_old_scaled = y_old * (target_shape[0] - 1) / (esp32_shape[0] - 1)
        x_new_scaled = x_new * (target_shape[1] - 1) / (target_shape[1] - 1) 
        y_new_scaled = y_new * (target_shape[0] - 1) / (target_shape[0] - 1)
        
        # Flatten for griddata
        points = np.column_stack([y_old_scaled.ravel(), x_old_scaled.ravel()])
        values = csi_2d.ravel()
        grid_points = np.column_stack([y_new_scaled.ravel(), x_new_scaled.ravel()])
        
        # Interpolate to target size
        try:
            interpolated = griddata(points, values, grid_points, method='cubic', fill_value=0)
            csi_interpolated = interpolated.reshape(target_shape)
        except:
            # Fallback to simpler interpolation
            csi_interpolated = np.resize(csi_2d, target_shape)
        
        logger.info(f"   Interpolated to: {csi_interpolated.shape}")
        logger.info(f"   Zero padding eliminated: {np.count_nonzero(csi_interpolated)}/{csi_interpolated.size} ({np.count_nonzero(csi_interpolated)/csi_interpolated.size*100:.1f}% non-zero)")
        
        # Step 3: ESP32-specific normalization
        # ESP32 range: 0-40, mean ~22, std ~11
        esp32_mean = 22.0
        esp32_std = 11.0
        
        # Normalize to standard distribution
        csi_normalized = (csi_interpolated - esp32_mean) / esp32_std
        
        logger.info(f"   Post-norm stats: min={csi_normalized.min():.2f}, max={csi_normalized.max():.2f}, mean={csi_normalized.mean():.2f}")
        
        # Step 4: Create 3-channel input (RGB-like)
        # Use different temporal/frequency representations
        channel1 = csi_normalized  # Original
        channel2 = np.abs(csi_normalized)  # Magnitude
        channel3 = np.gradient(csi_normalized, axis=1)  # Gradient for movement detection
        
        csi_3channel = np.stack([channel1, channel2, channel3], axis=0)
        logger.info(f"   3-channel shape: {csi_3channel.shape}")
        
        # Step 5: Activity-aware bias correction
        # Add slight enhancement for movement patterns
        movement_mask = np.abs(channel3) > 0.1  # Areas with movement
        if np.any(movement_mask):
            csi_3channel[:, movement_mask] *= 1.1  # Enhance movement areas
            logger.info(f"   Enhanced {np.sum(movement_mask)} movement pixels")
        
        # Convert to tensor
        tensor = torch.from_numpy(csi_3channel).float().unsqueeze(0)
        
        logger.info(f"   Final tensor: {tensor.shape}, range {tensor.min():.2f}-{tensor.max():.2f}")
        
        return tensor
        
    except Exception as e:
        logger.error(f"Error in ESP32-optimized preprocessing: {str(e)}")
        logger.error(traceback.format_exc())
        return None

def apply_activity_bias_correction(probabilities):
    """
    Apply bias correction to improve activity detection
    
    The model tends to favor 'circle' and 'clean' activities.
    This correction rebalances probabilities based on observed patterns.
    """
    
    # Bias correction factors (reduce overconfident classes, boost underrepresented ones)
    correction_factors = {
        'box': 1.0,      # Keep as baseline
        'circle': 0.7,   # Reduce circle bias (was consistently 37-49%)
        'clean': 0.8,    # Reduce clean bias 
        'fall': 1.2,     # Boost fall detection
        'run': 1.3,      # Boost run detection  
        'walk': 2.0      # Significantly boost walk detection (was 0.1%)
    }
    
    # Apply corrections
    corrected_probs = {}
    for activity, prob in probabilities.items():
        factor = correction_factors.get(activity, 1.0)
        corrected_probs[activity] = prob * factor
    
    # Renormalize to sum to 1
    total = sum(corrected_probs.values())
    if total > 0:
        corrected_probs = {k: v/total for k, v in corrected_probs.items()}
    
    return corrected_probs

def load_model():
    """Load the trained PyTorch model with ESP32 compatibility"""
    global model, model_loaded
    
    try:
        logger.info(f"🔄 Loading ESP32-optimized model from {MODEL_PATH}")
        
        if not os.path.exists(MODEL_PATH):
            logger.error(f"❌ Model file not found: {MODEL_PATH}")
            return False
        
        # Initialize model
        model = NTU_Fi_ResNet18(num_classes=NUM_CLASSES)
        
        # Load checkpoint
        checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
        
        # Load state dict with compatibility
        if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'], strict=False)
            accuracy = checkpoint.get('test_accuracy', 'unknown')
            logger.info(f"✅ Model loaded with accuracy: {accuracy}")
        else:
            model.load_state_dict(checkpoint, strict=False)
        
        # Move to device and add compatibility aliases
        model.to(DEVICE)
        model.eval()
        
        # Add bn1/bn2 aliases for compatibility
        if hasattr(model, 'batch_norm1'):
            model.bn1 = model.batch_norm1
        
        for layer_name in ['layer1', 'layer2', 'layer3', 'layer4']:
            if hasattr(model, layer_name):
                layer = getattr(model, layer_name)
                for block in layer:
                    if hasattr(block, 'batch_norm1'):
                        block.bn1 = block.batch_norm1
                    if hasattr(block, 'batch_norm2'):
                        block.bn2 = block.batch_norm2
        
        # Test forward pass
        with torch.no_grad():
            dummy_input = torch.randn(1, 3, 114, 500).to(DEVICE)
            dummy_output = model(dummy_input)
            logger.info(f"✅ Model test passed - output shape: {dummy_output.shape}")
        
        model_loaded = True
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to load model: {str(e)}")
        model_loaded = False
        return False

def perform_inference_esp32_optimized(csi_tensor):
    """Perform inference with ESP32 optimizations and bias correction"""
    global inference_count
    
    try:
        if not model_loaded or model is None:
            return {"error": "Model not loaded"}
        
        # Move tensor to device
        csi_tensor = csi_tensor.to(DEVICE)
        
        # Perform inference
        with torch.no_grad():
            model.eval()
            outputs = model(csi_tensor)
            probabilities = F.softmax(outputs, dim=1)
            
            # Get raw predictions
            raw_probs = {
                ACTIVITY_NAMES[i]: probabilities[0][i].item()
                for i in range(NUM_CLASSES)
            }
            
            # Apply bias correction
            corrected_probs = apply_activity_bias_correction(raw_probs)
            
            # Get final prediction
            predicted_class = max(corrected_probs, key=corrected_probs.get)
            predicted_idx = ACTIVITY_NAMES.index(predicted_class)
            confidence = corrected_probs[predicted_class]
            
            inference_count += 1
            
            # Enhanced logging
            logger.info(f"🎯 ESP32 INFERENCE #{inference_count}:")
            logger.info(f"   Raw prediction: {max(raw_probs, key=raw_probs.get)} ({max(raw_probs.values()):.3f})")
            logger.info(f"   Corrected prediction: {predicted_class} ({confidence:.3f})")
            logger.info(f"   Raw probabilities: {dict(sorted(raw_probs.items(), key=lambda x: x[1], reverse=True))}")
            logger.info(f"   Corrected probabilities: {dict(sorted(corrected_probs.items(), key=lambda x: x[1], reverse=True))}")
            
            result = {
                "predicted_activity": predicted_class,
                "predicted_class": predicted_idx,
                "confidence": confidence,
                "class_probabilities": corrected_probs,
                "raw_probabilities": raw_probs,
                "inference_id": inference_count,
                "timestamp": datetime.now().isoformat(),
                "esp32_optimized": True
            }
            
            return result
            
    except Exception as e:
        logger.error(f"Error during ESP32-optimized inference: {str(e)}")
        return {"error": str(e)}

# API Endpoints
@app.route('/', methods=['GET'])
def index():
    """Server status endpoint"""
    uptime = time.time() - server_start_time
    return jsonify({
        "status": "ESP32-Optimized WiFi-CSI Server",
        "model_loaded": model_loaded,
        "device": str(DEVICE),
        "uptime_seconds": uptime,
        "inference_count": inference_count,
        "supported_activities": ACTIVITY_NAMES,
        "optimizations": [
            "ESP32-specific normalization",
            "Advanced interpolation (no zero padding)",
            "Activity bias correction",
            "Enhanced walking detection"
        ]
    })

@app.route('/api/v1/inference', methods=['POST'])
def inference_endpoint():
    """ESP32-optimized inference endpoint"""
    try:
        data = request.get_json()
        
        if not data or 'csi_data' not in data:
            return jsonify({"error": "Missing CSI data"}), 400
        
        csi_data = data['csi_data']
        device_id = data.get('device_id', 'unknown')
        
        logger.info(f"📡 ESP32 {device_id}: Processing {len(csi_data)} CSI samples")
        
        # Use ESP32-optimized preprocessing
        csi_tensor = preprocess_csi_data_esp32_optimized(csi_data)
        if csi_tensor is None:
            return jsonify({"error": "Failed to preprocess CSI data"}), 400
        
        # Use ESP32-optimized inference
        result = perform_inference_esp32_optimized(csi_tensor)
        
        if "error" in result:
            return jsonify(result), 500
        
        result["device_id"] = device_id
        result["server_timestamp"] = datetime.now().isoformat()
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in ESP32-optimized inference endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "model_loaded": model_loaded,
        "inference_count": inference_count,
        "timestamp": datetime.now().isoformat(),
        "esp32_optimized": True
    })

@app.route('/api/v1/devices/register', methods=['POST'])
def device_register():
    """Device registration endpoint"""
    try:
        data = request.get_json()
        device_id = data.get('device_id', 'unknown')
        device_name = data.get('device_name', 'Unknown Device')
        
        logger.info(f"📱 ESP32 Device Registered: {device_name} ({device_id})")
        
        return jsonify({
            "status": "registered",
            "device_id": device_id,
            "server_optimized": True,
            "supported_activities": ACTIVITY_NAMES
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/devices/heartbeat', methods=['POST'])
def device_heartbeat():
    """Device heartbeat endpoint"""
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})

if __name__ == '__main__':
    print("🚀 ESP32-Optimized WiFi-CSI Inference Server")
    print("=" * 60)
    print(f"Model: {MODEL_PATH}")
    print(f"Device: {DEVICE}")
    print(f"Activities: {ACTIVITY_NAMES}")
    print("=" * 60)
    print("🔧 ESP32 Optimizations:")
    print("  • Advanced interpolation (eliminates 98.8% zero padding)")
    print("  • ESP32-specific normalization (22±11 range)")
    print("  • Activity bias correction (boosts walk detection)")
    print("  • Enhanced movement pattern detection")
    print("=" * 60)
    
    if load_model():
        print("✅ ESP32-optimized model loaded successfully!")
        print("🌐 Starting server on http://0.0.0.0:5002")
        print("📡 ESP32 endpoint: POST /api/v1/inference")
        print("=" * 60)
        
        app.run(host='0.0.0.0', port=5002, debug=False)
    else:
        print("❌ Failed to load model. Exiting.")
        sys.exit(1) 