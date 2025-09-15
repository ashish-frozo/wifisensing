#!/bin/bash

# WiFi-Sense Commercial Training Pipeline
echo "🏭 WiFi-Sense Commercial Training Pipeline"
echo "============================================================"

# PHASE 1: Core Activity Recognition (UT-HAR)
echo "📊 PHASE 1: Core Activity Recognition (UT-HAR)"
echo "🚀 Training ResNet18 (Primary fall detection model)"
python3 run.py --model ResNet18 --dataset UT_HAR_data

echo ""
echo "🚀 Training CNN+GRU (Real-time activity recognition)"
python3 run.py --model CNN+GRU --dataset UT_HAR_data

echo ""
echo "🚀 Training LSTM (Movement pattern analysis)"
python3 run.py --model LSTM --dataset UT_HAR_data

# PHASE 2: Enhanced Recognition (NTU-Fi)
echo ""
echo "📊 PHASE 2: Enhanced Recognition (NTU-Fi)"
echo "🚀 Training ResNet18 (Cross-dataset validation)"
python3 run.py --model ResNet18 --dataset NTU-Fi_HAR

echo ""
echo "🚀 Training CNN+GRU (Additional patterns)"
python3 run.py --model CNN+GRU --dataset NTU-Fi_HAR

# PHASE 3: Future Gesture Control (Widar)
echo ""
echo "📊 PHASE 3: Future Gesture Control (Widar)"
echo "🚀 Training CNN+GRU (Gesture interface)"
python3 run.py --model CNN+GRU --dataset Widar

echo ""
echo "🚀 Training ViT (Advanced gesture recognition)"
python3 run.py --model ViT --dataset Widar

echo ""
echo "🎉 WiFi-Sense Commercial Training Pipeline Completed!"
echo "📄 Check individual training outputs above for results" 