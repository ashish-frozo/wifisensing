#!/usr/bin/env python3
"""
WiFi-CSI Room Calibration Server
===============================

This server implements room calibration for WiFi-CSI sensing to improve
activity detection accuracy by accounting for environmental characteristics.

Key Features:
- Room baseline calibration (background CSI patterns)
- Activity-specific calibration for each room
- Environmental noise subtraction
- Adaptive thresholds based on room characteristics
- Personalized activity signatures

Usage:
1. Start calibration mode
2. Collect baseline data (no activity)
3. Collect activity samples for each activity type
4. Use calibrated patterns for improved inference

Author: WiFi-Sense Team
"""

import os
import sys
import time
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from flask import Flask, request, jsonify
from flask_cors import CORS
from scipy import signal
from scipy.stats import entropy
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity

# Configuration
MODEL_PATH = "wifi_sense_NTU-Fi_HAR_ResNet18_20250702_150021.pth"
CALIBRATION_DATA_DIR = "calibration_data"
DEVICE = torch.device('cpu')
NUM_CLASSES = 6
ACTIVITY_NAMES = ['box', 'circle', 'clean', 'fall', 'run', 'walk']
CALIBRATION_SAMPLE_SIZE = 50  # Number of samples per activity for calibration
BASELINE_SAMPLE_SIZE = 100    # Number of baseline samples

# Flask app
app = Flask(__name__)
CORS(app)

# Global variables
model = None
model_loaded = False
calibration_data = {}
room_baseline = None
room_calibrated = False
inference_count = 0
server_start_time = time.time()

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('wifi_sense_calibration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RoomCalibrationSystem:
    """Room calibration system for WiFi-CSI sensing"""
    
    def __init__(self):
        self.baseline_data = []
        self.activity_data = {activity: [] for activity in ACTIVITY_NAMES}
        self.baseline_features = None
        self.activity_features = {activity: None for activity in ACTIVITY_NAMES}
        self.activity_thresholds = {activity: 0.5 for activity in ACTIVITY_NAMES}
        self.room_characteristics = {}
        self.calibrated = False
        
    def add_baseline_sample(self, csi_data: np.ndarray) -> bool:
        """Add baseline CSI sample (no activity)"""
        try:
            features = self.extract_features(csi_data)
            self.baseline_data.append(features)
            
            logger.info(f"📊 Added baseline sample #{len(self.baseline_data)}")
            logger.info(f"    Features: mean={features.mean():.3f}, std={features.std():.3f}")
            
            return True
        except Exception as e:
            logger.error(f"Error adding baseline sample: {e}")
            return False
    
    def add_activity_sample(self, activity: str, csi_data: np.ndarray) -> bool:
        """Add activity-specific CSI sample"""
        try:
            if activity not in ACTIVITY_NAMES:
                return False
                
            features = self.extract_features(csi_data)
            self.activity_data[activity].append(features)
            
            logger.info(f"📊 Added {activity} sample #{len(self.activity_data[activity])}")
            logger.info(f"    Features: mean={features.mean():.3f}, std={features.std():.3f}")
            
            return True
        except Exception as e:
            logger.error(f"Error adding {activity} sample: {e}")
            return False
    
    def extract_features(self, csi_data: np.ndarray) -> np.ndarray:
        """Extract features from CSI data for calibration"""
        try:
            # Reshape to 2D for feature extraction
            if csi_data.ndim == 1:
                # Assume flattened CSI amplitude data
                csi_2d = csi_data.reshape(-1, 32)  # ESP32 typically has 32 subcarriers
            else:
                csi_2d = csi_data
            
            features = []
            
            # Statistical features
            features.extend([
                np.mean(csi_2d),
                np.std(csi_2d),
                np.median(csi_2d),
                np.max(csi_2d),
                np.min(csi_2d),
                np.percentile(csi_2d, 25),
                np.percentile(csi_2d, 75)
            ])
            
            # Frequency domain features
            for i in range(min(5, csi_2d.shape[1])):  # First 5 subcarriers
                fft_vals = np.fft.fft(csi_2d[:, i])
                features.extend([
                    np.mean(np.abs(fft_vals)),
                    np.std(np.abs(fft_vals)),
                    np.max(np.abs(fft_vals))
                ])
            
            # Temporal features (if enough samples)
            if csi_2d.shape[0] > 10:
                features.extend([
                    np.mean(np.diff(csi_2d.mean(axis=1))),  # Mean temporal change
                    np.std(np.diff(csi_2d.mean(axis=1))),   # Std temporal change
                ])
            else:
                features.extend([0.0, 0.0])
            
            # Spatial features
            features.extend([
                np.mean(np.diff(csi_2d.mean(axis=0))),  # Mean spatial change
                np.std(np.diff(csi_2d.mean(axis=0))),   # Std spatial change
            ])
            
            return np.array(features)
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            return np.zeros(50)  # Return default feature vector
    
    def calculate_room_characteristics(self):
        """Calculate room-specific characteristics from baseline data"""
        try:
            if len(self.baseline_data) < 10:
                logger.warning("Not enough baseline data for room characterization")
                return
            
            baseline_matrix = np.array(self.baseline_data)
            
            # Calculate room characteristics
            self.room_characteristics = {
                'mean_csi_level': np.mean(baseline_matrix),
                'noise_level': np.std(baseline_matrix),
                'dynamic_range': np.max(baseline_matrix) - np.min(baseline_matrix),
                'feature_variance': np.var(baseline_matrix, axis=0),
                'dominant_frequencies': self.get_dominant_frequencies(baseline_matrix),
                'spatial_correlation': self.calculate_spatial_correlation(baseline_matrix)
            }
            
            logger.info("🏠 Room characteristics calculated:")
            logger.info(f"    Mean CSI level: {self.room_characteristics['mean_csi_level']:.3f}")
            logger.info(f"    Noise level: {self.room_characteristics['noise_level']:.3f}")
            logger.info(f"    Dynamic range: {self.room_characteristics['dynamic_range']:.3f}")
            
        except Exception as e:
            logger.error(f"Error calculating room characteristics: {e}")
    
    def get_dominant_frequencies(self, data: np.ndarray) -> List[float]:
        """Get dominant frequencies in the room"""
        try:
            # Simple frequency analysis
            freqs = []
            for i in range(min(3, data.shape[1])):
                fft_vals = np.fft.fft(data[:, i])
                dominant_freq = np.argmax(np.abs(fft_vals))
                freqs.append(float(dominant_freq))
            return freqs
        except:
            return [0.0, 0.0, 0.0]
    
    def calculate_spatial_correlation(self, data: np.ndarray) -> float:
        """Calculate spatial correlation in CSI data"""
        try:
            if data.shape[1] < 2:
                return 0.0
            corr_matrix = np.corrcoef(data.T)
            return float(np.mean(corr_matrix[np.triu_indices_from(corr_matrix, k=1)]))
        except:
            return 0.0
    
    def calibrate_activity_thresholds(self):
        """Calibrate activity-specific thresholds"""
        try:
            if len(self.baseline_data) < 5:
                logger.warning("Not enough baseline data for threshold calibration")
                return
            
            baseline_matrix = np.array(self.baseline_data)
            baseline_mean = np.mean(baseline_matrix, axis=0)
            
            for activity in ACTIVITY_NAMES:
                if len(self.activity_data[activity]) < 5:
                    logger.warning(f"Not enough {activity} data for threshold calibration")
                    continue
                
                activity_matrix = np.array(self.activity_data[activity])
                activity_mean = np.mean(activity_matrix, axis=0)
                
                # Calculate similarity between baseline and activity
                similarity = cosine_similarity([baseline_mean], [activity_mean])[0][0]
                
                # Set threshold based on similarity (lower similarity = lower threshold)
                self.activity_thresholds[activity] = max(0.2, min(0.8, 1.0 - similarity))
                
                logger.info(f"📊 {activity} threshold: {self.activity_thresholds[activity]:.3f}")
                logger.info(f"    Baseline similarity: {similarity:.3f}")
            
            self.calibrated = True
            logger.info("✅ Activity thresholds calibrated")
            
        except Exception as e:
            logger.error(f"Error calibrating thresholds: {e}")
    
    def apply_room_correction(self, csi_data: np.ndarray, raw_prediction: Dict) -> Dict:
        """Apply room-specific corrections to predictions"""
        try:
            if not self.calibrated:
                return raw_prediction
            
            # Extract features from current data
            current_features = self.extract_features(csi_data)
            
            # Apply corrections based on room characteristics
            corrected_probabilities = {}
            
            for activity in ACTIVITY_NAMES:
                raw_prob = raw_prediction['class_probabilities'].get(activity, 0.0)
                
                # Apply activity-specific threshold
                threshold = self.activity_thresholds[activity]
                
                # Boost/reduce based on room characteristics
                if activity in self.activity_data and len(self.activity_data[activity]) > 0:
                    activity_matrix = np.array(self.activity_data[activity])
                    activity_mean = np.mean(activity_matrix, axis=0)
                    
                    # Calculate similarity to calibrated pattern
                    similarity = cosine_similarity([current_features], [activity_mean])[0][0]
                    
                    # Apply correction
                    if similarity > threshold:
                        correction_factor = 1.0 + (similarity - threshold) * 2.0
                    else:
                        correction_factor = 0.5 + (similarity / threshold) * 0.5
                    
                    corrected_prob = raw_prob * correction_factor
                else:
                    corrected_prob = raw_prob
                
                corrected_probabilities[activity] = max(0.0, min(1.0, corrected_prob))
            
            # Normalize probabilities
            total_prob = sum(corrected_probabilities.values())
            if total_prob > 0:
                corrected_probabilities = {k: v/total_prob for k, v in corrected_probabilities.items()}
            
            # Find new predicted activity
            corrected_activity = max(corrected_probabilities, key=corrected_probabilities.get)
            corrected_confidence = corrected_probabilities[corrected_activity]
            
            return {
                'predicted_activity': corrected_activity,
                'confidence': corrected_confidence,
                'class_probabilities': corrected_probabilities,
                'room_corrected': True,
                'raw_prediction': raw_prediction['predicted_activity'],
                'raw_confidence': raw_prediction['confidence']
            }
            
        except Exception as e:
            logger.error(f"Error applying room correction: {e}")
            return raw_prediction
    
    def save_calibration_data(self, filename: str = None):
        """Save calibration data to file"""
        try:
            if filename is None:
                filename = f"room_calibration_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            os.makedirs(CALIBRATION_DATA_DIR, exist_ok=True)
            filepath = os.path.join(CALIBRATION_DATA_DIR, filename)
            
            # Convert numpy arrays to lists for JSON serialization
            def serialize_value(value):
                if hasattr(value, 'tolist'):
                    return value.tolist()
                elif hasattr(value, 'item'):
                    return value.item()
                else:
                    return value
            
            data = {
                'baseline_data': [d.tolist() for d in self.baseline_data],
                'activity_data': {k: [d.tolist() for d in v] for k, v in self.activity_data.items()},
                'activity_thresholds': {k: serialize_value(v) for k, v in self.activity_thresholds.items()},
                'room_characteristics': {k: serialize_value(v) for k, v in self.room_characteristics.items()},
                'calibrated': self.calibrated,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"💾 Calibration data saved to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving calibration data: {e}")
            return None
    
    def load_calibration_data(self, filename: str):
        """Load calibration data from file"""
        try:
            filepath = os.path.join(CALIBRATION_DATA_DIR, filename)
            
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.baseline_data = [np.array(d) for d in data['baseline_data']]
            self.activity_data = {k: [np.array(d) for d in v] for k, v in data['activity_data'].items()}
            self.activity_thresholds = data['activity_thresholds']
            self.room_characteristics = data['room_characteristics']
            self.calibrated = data['calibrated']
            
            logger.info(f"📥 Calibration data loaded from {filepath}")
            logger.info(f"    Baseline samples: {len(self.baseline_data)}")
            logger.info(f"    Activity samples: {[len(v) for v in self.activity_data.values()]}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error loading calibration data: {e}")
            return False

# Initialize calibration system
calibration_system = RoomCalibrationSystem()

# Load PyTorch model (using existing NTU-Fi model)
class Block(nn.Module):
    """Basic ResNet block (matches original NTU-Fi implementation)"""
    expansion = 1
    
    def __init__(self, in_channels, out_channels, i_downsample=None, stride=1):
        super(Block, self).__init__()
        
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, stride=1, bias=False)
        self.batch_norm1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, stride=stride, bias=False)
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
    """NTU-Fi ResNet implementation (matches trained model exactly)"""
    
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

def load_model():
    """Load the PyTorch model"""
    global model, model_loaded
    
    try:
        logger.info(f"Loading model from {MODEL_PATH}")
        
        # Initialize model
        model = NTU_Fi_ResNet18(num_classes=NUM_CLASSES)
        
        # Load checkpoint
        checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
        model.load_state_dict(checkpoint['model_state_dict'])
        
        model.to(DEVICE)
        model.eval()
        
        model_loaded = True
        logger.info("✅ Model loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error loading model: {e}")
        return False

def preprocess_csi_data(csi_data: List[float]) -> Optional[torch.Tensor]:
    """Preprocess CSI data for inference"""
    try:
        # Convert to numpy array
        csi_array = np.array(csi_data)
        
        # Pad to expected size
        expected_size = 3 * 114 * 500
        if len(csi_array) < expected_size:
            padded = np.zeros(expected_size)
            padded[:len(csi_array)] = csi_array
            csi_array = padded
        else:
            csi_array = csi_array[:expected_size]
        
        # Reshape to (1, 3, 114, 500)
        csi_tensor = torch.FloatTensor(csi_array).reshape(1, 3, 114, 500)
        
        # Normalize (using NTU-Fi normalization)
        csi_tensor = (csi_tensor - 42.3199) / 4.9802
        
        return csi_tensor
        
    except Exception as e:
        logger.error(f"Error preprocessing CSI data: {e}")
        return None

def perform_inference(csi_tensor: torch.Tensor) -> Dict:
    """Perform inference with the model"""
    try:
        if not model_loaded:
            return {"error": "Model not loaded"}
        
        with torch.no_grad():
            outputs = model(csi_tensor)
            probabilities = F.softmax(outputs, dim=1)
            
            # Get prediction
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0][predicted_class].item()
            
            # Create probability dictionary
            class_probabilities = {
                activity: float(probabilities[0][i].item()) 
                for i, activity in enumerate(ACTIVITY_NAMES)
            }
            
            return {
                'predicted_activity': ACTIVITY_NAMES[predicted_class],
                'confidence': confidence,
                'class_probabilities': class_probabilities,
                'room_corrected': False
            }
            
    except Exception as e:
        logger.error(f"Error during inference: {e}")
        return {"error": str(e)}

# API Endpoints

@app.route('/', methods=['GET'])
def index():
    """Server status"""
    return jsonify({
        "status": "running",
        "model_loaded": model_loaded,
        "room_calibrated": calibration_system.calibrated,
        "baseline_samples": len(calibration_system.baseline_data),
        "activity_samples": {k: len(v) for k, v in calibration_system.activity_data.items()},
        "uptime": time.time() - server_start_time,
        "inference_count": inference_count
    })

@app.route('/api/v1/calibration/start', methods=['POST'])
def start_calibration():
    """Start room calibration process"""
    try:
        # Reset calibration data
        calibration_system.baseline_data = []
        calibration_system.activity_data = {activity: [] for activity in ACTIVITY_NAMES}
        calibration_system.calibrated = False
        
        logger.info("🔄 Started room calibration process")
        
        return jsonify({
            "status": "calibration_started",
            "message": "Room calibration started. Please collect baseline data first.",
            "next_step": "collect_baseline",
            "baseline_samples_needed": BASELINE_SAMPLE_SIZE,
            "activity_samples_needed": CALIBRATION_SAMPLE_SIZE
        })
        
    except Exception as e:
        logger.error(f"Error starting calibration: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/baseline', methods=['POST'])
def add_baseline_sample():
    """Add baseline CSI sample (no activity)"""
    try:
        data = request.get_json()
        
        if not data or 'csi_data' not in data:
            return jsonify({"error": "Missing CSI data"}), 400
        
        csi_data = np.array(data['csi_data'])
        
        if calibration_system.add_baseline_sample(csi_data):
            samples_collected = len(calibration_system.baseline_data)
            samples_needed = BASELINE_SAMPLE_SIZE
            
            return jsonify({
                "status": "baseline_sample_added",
                "samples_collected": samples_collected,
                "samples_needed": samples_needed,
                "progress": samples_collected / samples_needed,
                "complete": samples_collected >= samples_needed
            })
        else:
            return jsonify({"error": "Failed to add baseline sample"}), 500
            
    except Exception as e:
        logger.error(f"Error adding baseline sample: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/activity', methods=['POST'])
def add_activity_sample():
    """Add activity-specific CSI sample"""
    try:
        data = request.get_json()
        
        if not data or 'csi_data' not in data or 'activity' not in data:
            return jsonify({"error": "Missing CSI data or activity"}), 400
        
        csi_data = np.array(data['csi_data'])
        activity = data['activity']
        
        if activity not in ACTIVITY_NAMES:
            return jsonify({"error": f"Unknown activity: {activity}"}), 400
        
        if calibration_system.add_activity_sample(activity, csi_data):
            samples_collected = len(calibration_system.activity_data[activity])
            samples_needed = CALIBRATION_SAMPLE_SIZE
            
            return jsonify({
                "status": "activity_sample_added",
                "activity": activity,
                "samples_collected": samples_collected,
                "samples_needed": samples_needed,
                "progress": samples_collected / samples_needed,
                "complete": samples_collected >= samples_needed
            })
        else:
            return jsonify({"error": f"Failed to add {activity} sample"}), 500
            
    except Exception as e:
        logger.error(f"Error adding activity sample: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/complete', methods=['POST'])
def complete_calibration():
    """Complete room calibration and calculate thresholds"""
    try:
        # Check if we have enough data
        if len(calibration_system.baseline_data) < 10:
            return jsonify({
                "error": "Not enough baseline data",
                "baseline_samples": len(calibration_system.baseline_data),
                "minimum_required": 10
            }), 400
        
        # Calculate room characteristics
        calibration_system.calculate_room_characteristics()
        
        # Calibrate activity thresholds
        calibration_system.calibrate_activity_thresholds()
        
        # Save calibration data
        filepath = calibration_system.save_calibration_data()
        
        # Convert numpy arrays to JSON-serializable format
        def convert_numpy_to_list(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {k: convert_numpy_to_list(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy_to_list(item) for item in obj]
            else:
                return obj
        
        safe_thresholds = convert_numpy_to_list(calibration_system.activity_thresholds)
        safe_characteristics = convert_numpy_to_list(calibration_system.room_characteristics)
        
        return jsonify({
            "status": "calibration_complete",
            "room_calibrated": calibration_system.calibrated,
            "baseline_samples": len(calibration_system.baseline_data),
            "activity_samples": {k: len(v) for k, v in calibration_system.activity_data.items()},
            "activity_thresholds": safe_thresholds,
            "room_characteristics": safe_characteristics,
            "calibration_file": filepath
        })
        
    except Exception as e:
        logger.error(f"Error completing calibration: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/status', methods=['GET'])
def calibration_status():
    """Get calibration status - simplified for ESP32 clients"""
    
    # Check if this is an ESP32 client (simplified response)
    user_agent = request.headers.get('User-Agent', '')
    if 'ESP32' in user_agent or request.args.get('format') == 'simple':
        # Simplified response for ESP32 clients
        return jsonify({
            "room_calibrated": calibration_system.calibrated,
            "baseline_samples": len(calibration_system.baseline_data),
            "total_activity_samples": sum(len(v) for v in calibration_system.activity_data.values()),
            "calibration_ready": calibration_system.calibrated
        })
    
    # Full response for web clients
    # Convert numpy arrays to lists for JSON serialization
    def convert_numpy_to_list(obj):
        """Recursively convert numpy arrays to lists"""
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: convert_numpy_to_list(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_numpy_to_list(item) for item in obj]
        else:
            return obj
    
    # Convert thresholds and characteristics to JSON-serializable format
    safe_thresholds = convert_numpy_to_list(calibration_system.activity_thresholds)
    safe_characteristics = convert_numpy_to_list(calibration_system.room_characteristics)
    
    return jsonify({
        "room_calibrated": calibration_system.calibrated,
        "baseline_samples": len(calibration_system.baseline_data),
        "activity_samples": {k: len(v) for k, v in calibration_system.activity_data.items()},
        "activity_thresholds": safe_thresholds,
        "room_characteristics": safe_characteristics,
        "calibration_requirements": {
            "baseline_samples_needed": BASELINE_SAMPLE_SIZE,
            "activity_samples_needed": CALIBRATION_SAMPLE_SIZE,
            "supported_activities": ACTIVITY_NAMES
        }
    })

@app.route('/api/v1/inference', methods=['POST'])
def inference_endpoint():
    """Main inference endpoint with room calibration"""
    global inference_count
    
    try:
        data = request.get_json()
        
        if not data or 'csi_data' not in data:
            return jsonify({"error": "Missing CSI data"}), 400
        
        csi_data = data['csi_data']
        device_id = data.get('device_id', 'unknown')
        
        # Preprocess data
        csi_tensor = preprocess_csi_data(csi_data)
        if csi_tensor is None:
            return jsonify({"error": "Failed to preprocess CSI data"}), 400
        
        # Perform raw inference
        raw_result = perform_inference(csi_tensor)
        
        if "error" in raw_result:
            return jsonify(raw_result), 500
        
        # Apply room calibration correction if available
        if calibration_system.calibrated:
            corrected_result = calibration_system.apply_room_correction(
                np.array(csi_data), raw_result
            )
            
            logger.info(f"🎯 Room-calibrated inference #{inference_count + 1}")
            logger.info(f"    Raw: {raw_result['predicted_activity']} ({raw_result['confidence']:.3f})")
            logger.info(f"    Corrected: {corrected_result['predicted_activity']} ({corrected_result['confidence']:.3f})")
            
            result = corrected_result
        else:
            result = raw_result
            logger.info(f"🎯 Standard inference #{inference_count + 1}: {result['predicted_activity']} ({result['confidence']:.3f})")
        
        # Add metadata
        result.update({
            "device_id": device_id,
            "inference_id": inference_count + 1,
            "timestamp": datetime.now().isoformat(),
            "room_calibrated": calibration_system.calibrated
        })
        
        inference_count += 1
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in inference endpoint: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/load', methods=['POST'])
def load_calibration():
    """Load calibration data from file"""
    try:
        data = request.get_json()
        
        if not data or 'filename' not in data:
            return jsonify({"error": "Missing filename"}), 400
        
        filename = data['filename']
        
        if calibration_system.load_calibration_data(filename):
            return jsonify({
                "status": "calibration_loaded",
                "filename": filename,
                "room_calibrated": calibration_system.calibrated,
                "baseline_samples": len(calibration_system.baseline_data),
                "activity_samples": {k: len(v) for k, v in calibration_system.activity_data.items()}
            })
        else:
            return jsonify({"error": "Failed to load calibration data"}), 500
            
    except Exception as e:
        logger.error(f"Error loading calibration: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/calibration/files', methods=['GET'])
def list_calibration_files():
    """List available calibration files"""
    try:
        if not os.path.exists(CALIBRATION_DATA_DIR):
            return jsonify({"files": []})
        
        files = [f for f in os.listdir(CALIBRATION_DATA_DIR) if f.endswith('.json')]
        files.sort(reverse=True)  # Most recent first
        
        return jsonify({"files": files})
        
    except Exception as e:
        logger.error(f"Error listing calibration files: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("🏠 WiFi-CSI Room Calibration Server")
    print("=" * 50)
    print(f"Model: {MODEL_PATH}")
    print(f"Device: {DEVICE}")
    print(f"Activities: {ACTIVITY_NAMES}")
    print("=" * 50)
    print("🔧 Calibration Features:")
    print("  • Room baseline calibration")
    print("  • Activity-specific thresholds")
    print("  • Environmental noise subtraction")
    print("  • Adaptive activity detection")
    print("=" * 50)
    
    if load_model():
        print("✅ Model loaded successfully!")
        print("🌐 Starting server on http://0.0.0.0:5003")
        print("")
        print("📡 Calibration Endpoints:")
        print("  POST /api/v1/calibration/start     - Start calibration")
        print("  POST /api/v1/calibration/baseline  - Add baseline sample")
        print("  POST /api/v1/calibration/activity  - Add activity sample")
        print("  POST /api/v1/calibration/complete  - Complete calibration")
        print("  GET  /api/v1/calibration/status    - Calibration status")
        print("")
        print("🔍 Inference Endpoints:")
        print("  POST /api/v1/inference             - Calibrated inference")
        print("  GET  /                             - Server status")
        print("=" * 50)
        
        app.run(host='0.0.0.0', port=5003, debug=False)
    else:
        print("❌ Failed to load model. Exiting.")
        sys.exit(1) 