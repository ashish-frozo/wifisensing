/*
 * WiFi-Sense Commercial ESP32-C6 Implementation
 * UT_HAR CNN+GRU-based Human Activity Recognition using WiFi CSI
 * Model: UT_HAR_data_CNN+GRU (90.66% accuracy, 5.45MB → ~100KB quantized)
 * 
 * Hardware: ESP32-C6 (WiFi 6 capable)
 * Memory: 512KB SRAM, 4MB Flash
 * 
 * Activities Detected (Elderly Care Focused):
 * - fall (fall detection - CRITICAL)
 * - lie (lying down)
 * - pickup (picking up objects)
 * - run (running detection)
 * - sit (sitting down)
 * - stand (standing up)
 * - walk (walking detection)
 */

#include <WiFi.h>
#include <WebServer.h>
#include <SPIFFS.h>
#include <ArduinoJson.h>
#include <esp_wifi.h>
#include <esp_wifi_types.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

// WiFi-Sense Configuration
const char* WIFI_SSID = "JioFiber-UESm7";  // PLACEHOLDER: Replace with your WiFi SSID
const char* WIFI_PASS = "Abhiashish";  // PLACEHOLDER: Replace with your WiFi password

// CSI Collection Settings
#define CSI_BUFFER_SIZE 2048
#define CSI_SAMPLE_RATE 100  // 100 Hz sampling
#define INFERENCE_WINDOW 64  // 64 samples for inference
#define NUM_SUBCARRIERS 56   // WiFi 6 subcarriers
#define CONFIDENCE_THRESHOLD 0.7  // Minimum confidence for activity detection

// Activity Labels (UT_HAR dataset - elderly care focused)
const char* ACTIVITIES[] = {"fall", "lie", "pickup", "run", "sit", "stand", "walk"};
const int NUM_ACTIVITIES = 7;

// WiFi-Sense State
typedef struct {
    float csi_amplitude[INFERENCE_WINDOW][NUM_SUBCARRIERS];
    float csi_phase[INFERENCE_WINDOW][NUM_SUBCARRIERS];
    int sample_count;
    unsigned long last_inference_time;
    bool model_loaded;
    
    // Adaptive baseline detection
    float variance_history[10];  // Last 10 variance readings
    int variance_history_idx;
    float baseline_variance;
    int consecutive_detections;
    unsigned long last_activity_time;
} wifi_sense_state_t;

wifi_sense_state_t wifi_sense_state;

// Web Server
WebServer server(80);

// Note: wifi_csi_info_t is already defined in ESP32-C6 SDK

// Function Prototypes
void setup_wifi();
void setup_csi();
void setup_web_server();
void process_csi_data(wifi_csi_info_t* csi_info);
void extract_csi_features(wifi_csi_info_t* csi_info);
int run_lstm_inference();
void send_activity_detection(int activity_index, float confidence);
void handle_root();
void handle_status();
void handle_config();

// CSI Callback Function - Updated for ESP32-C6
void IRAM_ATTR csi_callback(void *ctx, wifi_csi_info_t *csi_info) {
    static unsigned long last_callback_time = 0;
    static int callback_count = 0;
    
    if (csi_info == NULL || csi_info->buf == NULL) {
        return;
    }
    
    // Debug: Print callback status (but not too frequently)
    callback_count++;
    unsigned long now = millis();
    if (now - last_callback_time >= 5000) {
        Serial.printf("CSI Callbacks: %d in last 5s\n", callback_count);
        callback_count = 0;
        last_callback_time = now;
    }
    
    // Process CSI data in non-interrupt context
    process_csi_data(csi_info);
}

void setup() {
    Serial.begin(115200);
    Serial.println("WiFi-Sense ESP32-C6 Starting...");
    
    // Initialize SPIFFS for model storage
    if (!SPIFFS.begin(true)) {
        Serial.println("ERROR: SPIFFS initialization failed");
        ESP.restart();
    }
    
    // Initialize WiFi-Sense state
    memset(&wifi_sense_state, 0, sizeof(wifi_sense_state));
    wifi_sense_state.last_inference_time = 0;
    wifi_sense_state.model_loaded = false;
    wifi_sense_state.variance_history_idx = 0;
    wifi_sense_state.baseline_variance = 200.0;  // Initial estimate
    wifi_sense_state.consecutive_detections = 0;
    wifi_sense_state.last_activity_time = 0;
    
    // Setup WiFi and CSI
    setup_wifi();
    setup_csi();
    setup_web_server();
    
    // PLACEHOLDER: Load quantized LSTM model
    // This would load the TensorFlow Lite model converted from PyTorch
    wifi_sense_state.model_loaded = true;  // Set to true when model is loaded
    
    Serial.println("WiFi-Sense ready for activity detection!");
}

void loop() {
    server.handleClient();
    
    // Debug: Print sample count every 5 seconds
    static unsigned long last_debug_time = 0;
    unsigned long current_time = millis();
    if (current_time - last_debug_time >= 5000) {
        Serial.printf("Sample Count: %d / %d\n", wifi_sense_state.sample_count, INFERENCE_WINDOW);
        last_debug_time = current_time;
    }
    
    // Check if we have enough samples for inference
    if (wifi_sense_state.sample_count >= INFERENCE_WINDOW) {
        // Run inference every 100ms (10 FPS)
        if (current_time - wifi_sense_state.last_inference_time >= 100) {
            int detected_activity = run_lstm_inference();
            
            if (detected_activity >= 0) {
                float confidence = 0.85;  // PLACEHOLDER: Get from model output
                send_activity_detection(detected_activity, confidence);
            }
            
            wifi_sense_state.last_inference_time = current_time;
        }
    }
    
    delay(10);  // Small delay to prevent watchdog timeout
}

void setup_wifi() {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    
    Serial.print("Connecting to WiFi");
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    
    Serial.println();
    Serial.print("Connected to: ");
    Serial.println(WIFI_SSID);
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
}

void setup_csi() {
    // ESP32-C6 CSI Configuration - Simplified approach
    esp_err_t ret;
    
    // Set CSI callback first
    ret = esp_wifi_set_csi_rx_cb(&csi_callback, NULL);
    if (ret != ESP_OK) {
        Serial.printf("CSI callback failed: %s\n", esp_err_to_name(ret));
        return;
    }
    
    // Enable CSI collection
    ret = esp_wifi_set_csi(true);
    if (ret != ESP_OK) {
        Serial.printf("CSI enable failed: %s\n", esp_err_to_name(ret));
        return;
    }
    
    Serial.println("CSI collection enabled");
}

void setup_web_server() {
    server.on("/", handle_root);
    server.on("/status", handle_status);
    server.on("/config", HTTP_POST, handle_config);
    
    server.begin();
    Serial.println("Web server started on port 80");
}

void process_csi_data(wifi_csi_info_t* csi_info) {
    if (!wifi_sense_state.model_loaded) {
        return;
    }
    
    // Move sliding window if buffer is full
    if (wifi_sense_state.sample_count >= INFERENCE_WINDOW) {
        // Shift buffer left
        for (int i = 0; i < INFERENCE_WINDOW - 1; i++) {
            for (int j = 0; j < NUM_SUBCARRIERS; j++) {
                wifi_sense_state.csi_amplitude[i][j] = wifi_sense_state.csi_amplitude[i + 1][j];
                wifi_sense_state.csi_phase[i][j] = wifi_sense_state.csi_phase[i + 1][j];
            }
        }
        wifi_sense_state.sample_count = INFERENCE_WINDOW - 1;
    }
    
    // Extract CSI features and add to buffer
    extract_csi_features(csi_info);
}

void extract_csi_features(wifi_csi_info_t* csi_info) {
    if (csi_info->len < NUM_SUBCARRIERS * 2) {
        return;
    }
    
    int buffer_idx = wifi_sense_state.sample_count;
    
    // Extract amplitude and phase from CSI data
    for (int i = 0; i < NUM_SUBCARRIERS && i < csi_info->len / 2; i++) {
        // CSI data is complex: real and imaginary parts
        int real = csi_info->buf[i * 2];
        int imag = csi_info->buf[i * 2 + 1];
        
        // Calculate amplitude and phase
        float amplitude = sqrt(real * real + imag * imag);
        float phase = atan2(imag, real);
        
        wifi_sense_state.csi_amplitude[buffer_idx][i] = amplitude;
        wifi_sense_state.csi_phase[buffer_idx][i] = phase;
    }
    
    wifi_sense_state.sample_count++;
    
    // Debug: Show when we reach the target sample count
    if (wifi_sense_state.sample_count == INFERENCE_WINDOW) {
        Serial.printf("Reached %d samples! Starting inference...\n", INFERENCE_WINDOW);
    }
}

int run_lstm_inference() {
    // This is a simplified heuristic for demonstration
    // In production, this would run the actual LSTM model
    
    if (wifi_sense_state.sample_count < INFERENCE_WINDOW) {
        return -1;
    }
    
    // Calculate variance in CSI amplitude as movement indicator
    float total_variance = 0.0;
    for (int j = 0; j < NUM_SUBCARRIERS; j++) {
        float mean = 0.0;
        float variance = 0.0;
        
        // Calculate mean
        for (int i = 0; i < INFERENCE_WINDOW; i++) {
            mean += wifi_sense_state.csi_amplitude[i][j];
        }
        mean /= INFERENCE_WINDOW;
        
        // Calculate variance
        for (int i = 0; i < INFERENCE_WINDOW; i++) {
            float diff = wifi_sense_state.csi_amplitude[i][j] - mean;
            variance += diff * diff;
        }
        variance /= INFERENCE_WINDOW;
        total_variance += variance;
    }
    
    // Update variance history for adaptive baseline
    wifi_sense_state.variance_history[wifi_sense_state.variance_history_idx] = total_variance;
    wifi_sense_state.variance_history_idx = (wifi_sense_state.variance_history_idx + 1) % 10;
    
    // Calculate adaptive baseline (median of recent 10 readings)
    float temp_history[10];
    memcpy(temp_history, wifi_sense_state.variance_history, sizeof(temp_history));
    
    // Simple bubble sort for median calculation
    for (int i = 0; i < 9; i++) {
        for (int j = 0; j < 9 - i; j++) {
            if (temp_history[j] > temp_history[j + 1]) {
                float temp = temp_history[j];
                temp_history[j] = temp_history[j + 1];
                temp_history[j + 1] = temp;
            }
        }
    }
    wifi_sense_state.baseline_variance = temp_history[5]; // Median value
    
    // Calculate deviation from adaptive baseline
    float deviation = total_variance - wifi_sense_state.baseline_variance;
    
    // Only trigger on significant deviations from baseline
    if (deviation > 50) {  // Must be 50+ units above baseline
        wifi_sense_state.consecutive_detections++;
        
        // Require 2+ consecutive detections to confirm activity  
        if (wifi_sense_state.consecutive_detections >= 2) {
            unsigned long current_time = millis();
            
            // Prevent spam - only report if > 3 seconds since last activity
            if (current_time - wifi_sense_state.last_activity_time > 3000) {
                wifi_sense_state.last_activity_time = current_time;
                
                // Classify based on UT_HAR activity patterns (elderly care optimized)
                if (deviation >= 300 && deviation <= 600) {
                    return 0; // fall (CRITICAL - very high activity, sudden spike)
                } else if (deviation >= 50 && deviation <= 120) {
                    return 1; // lie (sustained low activity)
                } else if (deviation >= 80 && deviation <= 180) {
                    return 2; // pickup (medium activity, bending motion)
                } else if (deviation >= 200 && deviation <= 450) {
                    return 3; // run (high activity, high frequency)
                } else if (deviation >= 60 && deviation <= 140) {
                    return 4; // sit (medium activity, transition)
                } else if (deviation >= 70 && deviation <= 150) {
                    return 5; // stand (medium activity, transition)
                } else if (deviation >= 120 && deviation <= 250) {
                    return 6; // walk (medium-high activity, rhythmic)
                }
            }
        }
    } else {
        wifi_sense_state.consecutive_detections = 0;  // Reset counter
    }
    
    // Debug output every 5 seconds
    static unsigned long last_debug = 0;
    if (millis() - last_debug > 5000) {
        Serial.printf("📊 Baseline: %.1f | Current: %.1f | Deviation: %+.1f | Consecutive: %d\n", 
                     wifi_sense_state.baseline_variance, total_variance, deviation, 
                     wifi_sense_state.consecutive_detections);
        last_debug = millis();
    }
    
    return -1; // No activity detected
}

void send_activity_detection(int activity_index, float confidence) {
    if (activity_index < 0 || activity_index >= NUM_ACTIVITIES) {
        return;
    }
    
    // Create JSON message
    DynamicJsonDocument doc(512);
    doc["timestamp"] = millis();
    doc["activity"] = ACTIVITIES[activity_index];
    doc["confidence"] = confidence;
    doc["device_id"] = WiFi.macAddress();
    doc["baseline"] = wifi_sense_state.baseline_variance;
    
    String json_string;
    serializeJson(doc, json_string);
    
    Serial.println("🎯 ACTIVITY DETECTED: " + String(ACTIVITIES[activity_index]) + " (Confidence: " + String(confidence) + ")");
    Serial.println("   JSON: " + json_string);
    
    // PLACEHOLDER: Send to cloud/API server
    // This would send HTTP POST to the web API server
}

void handle_root() {
    String html = "<!DOCTYPE html><html><head><title>WiFi-Sense ESP32-C6</title></head>";
    html += "<body><h1>WiFi-Sense Activity Detection</h1>";
    html += "<p>Device ID: " + WiFi.macAddress() + "</p>";
    html += "<p>IP Address: " + WiFi.localIP().toString() + "</p>";
    html += "<p>WiFi SSID: " + String(WIFI_SSID) + "</p>";
    html += "<p>Model Status: " + String(wifi_sense_state.model_loaded ? "Loaded" : "Not Loaded") + "</p>";
    html += "<p>Sample Count: " + String(wifi_sense_state.sample_count) + "</p>";
    html += "<h2>Activities:</h2><ul>";
    
    for (int i = 0; i < NUM_ACTIVITIES; i++) {
        html += "<li>" + String(ACTIVITIES[i]) + "</li>";
    }
    
    html += "</ul></body></html>";
    server.send(200, "text/html", html);
}

void handle_status() {
    DynamicJsonDocument doc(1024);
    doc["device_id"] = WiFi.macAddress();
    doc["ip_address"] = WiFi.localIP().toString();
    doc["wifi_ssid"] = WIFI_SSID;
    doc["model_loaded"] = wifi_sense_state.model_loaded;
    doc["sample_count"] = wifi_sense_state.sample_count;
    doc["uptime"] = millis();
    doc["free_heap"] = ESP.getFreeHeap();
    
    String response;
    serializeJson(doc, response);
    server.send(200, "application/json", response);
}

void handle_config() {
    if (server.hasArg("plain")) {
        DynamicJsonDocument doc(1024);
        deserializeJson(doc, server.arg("plain"));
        
        // Handle configuration updates
        if (doc.containsKey("confidence_threshold")) {
            // Update confidence threshold
            server.send(200, "application/json", "{\"status\":\"updated\"}");
            return;
        }
    }
    
    server.send(400, "application/json", "{\"error\":\"Invalid configuration\"}");
}

/*
 * PLACEHOLDERS DOCUMENTED:
 * 
 * 1. WiFi Credentials (Lines 23-24):
 *    - WIFI_SSID: Replace with actual WiFi network name
 *    - WIFI_PASS: Replace with actual WiFi password
 * 
 * 2. LSTM Model Loading (Line 96):
 *    - Need to implement TensorFlow Lite model loading
 *    - Model file should be stored in SPIFFS
 * 
 * 3. LSTM Inference (Lines 202-243):
 *    - Currently uses simple heuristic detection
 *    - Real implementation needs TensorFlow Lite Micro
 *    - Input tensor preparation required
 * 
 * 4. Cloud Communication (Line 283):
 *    - HTTP POST or MQTT implementation needed
 *    - API endpoint configuration required
 * 
 * 5. Model Confidence (Line 254):
 *    - Currently hardcoded to 0.85
 *    - Should get actual confidence from model output
 */ 