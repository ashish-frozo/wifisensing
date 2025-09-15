# WiFi-Sense Activity Testing Guide

## 🎯 **Testing Protocol for ESP32-C6 Smart LSTM System**

### **Setup Verification**
1. **Device Status Check:**
   ```
   http://192.168.29.131/status
   ```
   - Verify model_loaded: true
   - Check sample_count reaching 64
   - Monitor free_heap (should be >300KB)

2. **Web API Integration:**
   ```
   http://localhost:8080/api/v1/status
   ```

### **Activity Testing Sequence**

#### **Test 1: Baseline Calibration (2 minutes)**
- **Action:** Sit completely still near the ESP32-C6
- **Expected:** System should establish stable baseline (~200-220 based on your environment)
- **Monitor:** Serial output for baseline variance stabilization

#### **Test 2: Clean Activity (Light Movements)**
- **Actions:**
  - Slow arm movements while seated
  - Gentle hand gestures
  - Small body adjustments
- **Expected Detection:** `clean` activity
- **Signature:** 20-60 deviation above baseline

#### **Test 3: Circle Activity (Periodic Movements)**  
- **Actions:**
  - Draw large circles in the air with arm
  - Slow circular walking pattern
  - Repetitive circular motions
- **Expected Detection:** `circle` activity  
- **Signature:** 40-100 deviation, periodic patterns

#### **Test 4: Box Activity (Angular Movements)**
- **Actions:**
  - Boxing motions with arms
  - Sharp directional movements
  - Angular gestures (squares, rectangles)
- **Expected Detection:** `box` activity
- **Signature:** 60-140 deviation, angular patterns

#### **Test 5: Walk Activity (Rhythmic Movement)**
- **Actions:**
  - Normal walking in room
  - Pacing back and forth
  - Regular stepping motion
- **Expected Detection:** `walk` activity
- **Signature:** 100-200 deviation, rhythmic patterns

#### **Test 6: Run Activity (High-Frequency Movement)**
- **Actions:**
  - Jogging in place
  - Quick movements
  - High-energy activities
- **Expected Detection:** `run` activity
- **Signature:** 180-400 deviation, high-frequency patterns

#### **Test 7: Fall Detection (Critical Test)**
- **Actions:**
  - Quick dropping motion (safely)
  - Sudden large movement
  - Simulated fall (drop heavy object)
- **Expected Detection:** `fall` activity
- **Signature:** 250-500 deviation, sudden spike patterns

### **Performance Metrics to Monitor**

#### **Accuracy Metrics:**
- **True Positive Rate:** Activity correctly detected
- **False Positive Rate:** Incorrect activity detected  
- **Detection Latency:** Time from action to detection
- **Confidence Scores:** Range should be 0.3-1.0

#### **System Metrics:**
- **Memory Usage:** <10KB for smart LSTM
- **Inference Speed:** <5ms per sample
- **CSI Sample Rate:** ~100Hz collection
- **Detection Rate:** 10 FPS inference

### **Troubleshooting Guide**

#### **Issue: No Activity Detection**
```cpp
// Check CSI callback frequency
Serial.printf("CSI Callbacks: %d in last 5s\n", callback_count);
```
- **Solution:** Verify CSI collection enabled

#### **Issue: Random Activity Detection**  
```cpp  
// Check baseline stability
Serial.printf("Baseline: %.1f | Current: %.1f\n", baseline, current);
```
- **Solution:** Allow 2-3 minutes for baseline calibration

#### **Issue: Low Confidence Scores**
```cpp
// Monitor pattern matching
Serial.printf("Pattern Score: %.2f\n", temporal_score);
```
- **Solution:** Adjust activity signatures for your environment

### **Environment Tuning**

Based on your WiFi environment (baseline ~220), you may need to adjust:

```cpp
// In wifi_sense_lstm.c - adjust if needed
const activity_signature_t ACTIVITY_SIGNATURES[WIFI_SENSE_NUM_CLASSES] = {
    // Adjust min/max deviations based on your baseline
    {80.0, 160.0, 0.8, 2},  // box: +20 from documented values
    {60.0, 120.0, 0.9, 1},  // circle: +20 from documented values  
    {40.0, 80.0, 0.7, 0},   // clean: +20 from documented values
    {270.0, 520.0, 1.0, 5}, // fall: +20 from documented values
    {200.0, 420.0, 0.9, 4}, // run: +20 from documented values
    {120.0, 220.0, 0.8, 3}  // walk: +20 from documented values
};
```

### **Success Criteria**

#### **Commercial Readiness Indicators:**
- ✅ **Baseline Stability:** <5% variance over 5 minutes
- ✅ **Detection Accuracy:** >80% correct classifications
- ✅ **Low False Positives:** <2 false detections per minute
- ✅ **Fall Detection:** 100% detection rate (critical)
- ✅ **Response Time:** <1 second from action to detection
- ✅ **System Stability:** >24 hours continuous operation

### **Data Collection for Optimization**

Log key metrics for analysis:
```json
{
  "timestamp": 1736789123,
  "activity": "walk",
  "confidence": 0.87,
  "baseline": 218.5,
  "variance": 156.3,
  "deviation": 62.2,
  "pattern_score": 0.92,
  "consecutive_count": 3
}
```

### **Next Phase: Mobile App Integration**

Once activities test successfully:
1. **API Integration:** Connect detections to Flask server
2. **Real-time Dashboard:** View live activities on mobile app
3. **Notification System:** Fall detection alerts
4. **Historical Analytics:** Activity patterns over time

## 🎯 **Expected Results with Smart LSTM**

- **Accuracy:** 75-85% (vs 89.4% full model)
- **Memory:** <10KB (vs 50-100KB TFLite)  
- **Speed:** 10 FPS real-time detection
- **Stability:** Adaptive baseline prevents false positives
- **Commercial Viability:** Excellent for pilot deployment 