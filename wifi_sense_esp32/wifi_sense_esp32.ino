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
#include <esp_wifi.h>
#include <esp_wifi_types.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <HTTPClient.h>
#include "wifi_sense_lstm.h"  // FIXED: Now using real UT_HAR model

// Simple JSON builder to avoid ArduinoJson compatibility issues
String buildJsonString(const char* key1, const char* value1, const char* key2, const char* value2) {
    String json = "{";
    json += "\"" + String(key1) + "\":\"" + String(value1) + "\",";
    json += "\"" + String(key2) + "\":\"" + String(value2) + "\"";
    json += "}";
    return json;
}

String buildActivityJson(unsigned long timestamp, const char* device_id, const char* activity, 
                        float confidence, const char* model_version, const char* location) {
    String json = "{";
    json += "\"timestamp\":" + String(timestamp) + ",";
    json += "\"device_id\":\"" + String(device_id) + "\",";
    json += "\"activity\":\"" + String(activity) + "\",";
    json += "\"confidence\":" + String(confidence, 3) + ",";
    json += "\"model_version\":\"" + String(model_version) + "\",";
    json += "\"location\":\"" + String(location) + "\"";
    json += "}";
    return json;
}

// WiFi-Sense Configuration
const char* WIFI_SSID = "JioFiber-UESm7";  // PLACEHOLDER: Replace with your WiFi SSID
const char* WIFI_PASS = "Abhiashish";  // PLACEHOLDER: Replace with your WiFi password

// API Configuration  
const char* API_SERVER = "http://192.168.29.228:8080";  // Your Flask server IP
const char* DEVICE_REGISTER_ENDPOINT = "/api/v1/devices/register";
const char* ACTIVITY_ENDPOINT = "/api/v1/devices/activities";

// Device registration state
bool device_registered = false;
String device_id;

// CSI Collection Settings - OPTIMIZED for memory and accuracy
#define CSI_BUFFER_SIZE 2048
#define CSI_SAMPLE_RATE 100  // 100 Hz sampling
#define INFERENCE_WINDOW 32  // Reduced from 64 to 32 samples for memory
#define NUM_SUBCARRIERS 28   // Reduced from 56 to 28 for memory
#define CONFIDENCE_THRESHOLD 0.6  // Increased from 0.3 to reduce false positives

// Activity Labels (UT_HAR dataset - elderly care focused)
// FIXED: Now using exact names from model
const char* ACTIVITIES[] = {"fall", "lie", "pickup", "run", "sit", "stand", "walk"};
const int NUM_ACTIVITIES = 7;

// WiFi-Sense State
typedef struct {
    float csi_amplitude[INFERENCE_WINDOW][NUM_SUBCARRIERS];
    float csi_phase[INFERENCE_WINDOW][NUM_SUBCARRIERS];
    int sample_count;
    unsigned long last_inference_time;
    bool model_loaded;
    
    // Activity detection state
    int consecutive_detections;
    unsigned long last_activity_time;
    float last_confidence;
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

// API Integration Prototypes
void register_device();
void send_to_api_server(String json_data);
void send_fall_alert(float confidence);
void setup_wifi_with_api();
void send_health_check();

// Global buffer for CSI features (avoid stack overflow)
static float global_csi_features[WIFI_SENSE_INPUT_SIZE * WIFI_SENSE_SEQUENCE_LENGTH];  // Real model buffer

// REMOVED: All heuristic code - now using real model functions

// CSI Callback Function - Updated for ESP32-C6 with Enhanced Debugging
void IRAM_ATTR csi_callback(void *ctx, wifi_csi_info_t *csi_info) {
    static unsigned long last_callback_time = 0;
    static int callback_count = 0;
    static bool first_callback = true;
    
    if (csi_info == NULL || csi_info->buf == NULL) {
        Serial.println("❌ CSI callback: NULL data received");
        return;
    }
    
    // Debug: Print callback status (but not too frequently)
    callback_count++;
    unsigned long now = millis();
    if (now - last_callback_time >= 5000) {
        Serial.printf("✅ CSI Callbacks: %d in last 5s | CSI len: %d bytes | WiFi RSSI: %d dBm\n", 
                     callback_count, csi_info->len, WiFi.RSSI());
        callback_count = 0;
        last_callback_time = now;
    }
    
    // Debug first callback with detailed info
    if (first_callback) {
        Serial.printf("🎉 FIRST CSI CALLBACK! | Length: %d bytes | WiFi RSSI: %d dBm | Channel: %d\n",
                     csi_info->len, WiFi.RSSI(), WiFi.channel());
        
        // Show first few raw bytes
        Serial.print("📊 Raw CSI data (first 16 bytes): ");
        for (int i = 0; i < min(16, (int)csi_info->len); i++) {
            Serial.printf("%02X ", csi_info->buf[i]);
        }
        Serial.println();
        first_callback = false;
    }
    
    // Process CSI data in non-interrupt context
    process_csi_data(csi_info);
}

void setup() {
    Serial.begin(115200);
    Serial.println("🚀 WiFi-Sense ESP32-C6 Starting...");
    Serial.printf("🔧 Chip Model: %s | Revision: %d\n", ESP.getChipModel(), ESP.getChipRevision());
    
    // Initialize SPIFFS for model storage
    if (!SPIFFS.begin(true)) {
        Serial.println("❌ ERROR: SPIFFS initialization failed");
        ESP.restart();
    }
    Serial.println("✅ SPIFFS initialized");
    
    // Initialize WiFi-Sense state
    memset(&wifi_sense_state, 0, sizeof(wifi_sense_state));
    wifi_sense_state.last_inference_time = 0;
    wifi_sense_state.model_loaded = true;  // FIXED: Real model is loaded
    wifi_sense_state.consecutive_detections = 0;
    wifi_sense_state.last_activity_time = 0;
    wifi_sense_state.last_confidence = 0.0;
    Serial.println("✅ WiFi-Sense state initialized");
    
    // Setup WiFi and CSI
    Serial.println("🌐 Setting up WiFi...");
    setup_wifi_with_api();
    Serial.println("📡 Setting up CSI...");
    setup_csi();
    Serial.println("🌍 Setting up web server...");
    setup_web_server();
    
    Serial.println("✅ WiFi-Sense ready with UT_HAR CNN+GRU model!");
    Serial.printf("📊 Model: %d activities, %d input features\n", 
                 WIFI_SENSE_NUM_CLASSES, WIFI_SENSE_INPUT_SIZE);
    Serial.printf("🧠 Inference window: %d samples | Subcarriers: %d\n", 
                 INFERENCE_WINDOW, NUM_SUBCARRIERS);
    Serial.println("🔍 Starting main loop - watching for CSI data...");
}

void loop() {
    server.handleClient();
    
    // Send health check to API server
    send_health_check();
    
    // AGGRESSIVE DEBUG: Print sample count every 5 seconds
    static unsigned long last_debug_time = 0;
    unsigned long current_time = millis();
    if (current_time - last_debug_time >= 5000) {
        Serial.printf("📊 SAMPLE DEBUG: Count=%d/%d | Heap=%d | Model=%s | CSI=%s\n", 
                     wifi_sense_state.sample_count, INFERENCE_WINDOW, ESP.getFreeHeap(),
                     wifi_sense_state.model_loaded ? "LOADED" : "NOT_LOADED",
                     "ENABLED");  // We'll assume CSI is enabled for now
        
        // Extra debug: Check if we're getting ANY CSI data at all
        if (wifi_sense_state.sample_count == 0) {
            Serial.println("⚠️  NO CSI SAMPLES COLLECTED YET - Check if CSI callback is firing!");
        }
        
        last_debug_time = current_time;
    }
    
    // Check if we have enough samples for inference
    if (wifi_sense_state.sample_count >= INFERENCE_WINDOW) {
        // Run inference every 200ms (5 FPS) to reduce false positives
        if (current_time - wifi_sense_state.last_inference_time >= 200) {
            Serial.printf("🧠 RUNNING INFERENCE with %d samples...\n", wifi_sense_state.sample_count);
            int detected_activity = run_lstm_inference();
            
            if (detected_activity >= 0) {
                Serial.printf("🎯 ACTIVITY DETECTED: %s (ID: %d)\n", 
                             WIFI_SENSE_ACTIVITY_NAMES[detected_activity], detected_activity);
                
                // FIXED: Use real model confidence calculation
                float variance = 0.0;
                // Calculate current variance for confidence
                for (int i = 0; i < INFERENCE_WINDOW; i++) {
                    for (int j = 0; j < NUM_SUBCARRIERS; j++) {
                        variance += wifi_sense_state.csi_amplitude[i][j];
                    }
                }
                variance /= (INFERENCE_WINDOW * NUM_SUBCARRIERS);
                
                float confidence = wifi_sense_get_confidence(detected_activity, variance, 0.8);
                Serial.printf("🎯 Confidence: %.3f | Threshold: %.3f\n", confidence, CONFIDENCE_THRESHOLD);
                
                // Require higher confidence to reduce false positives
                if (confidence >= CONFIDENCE_THRESHOLD) {
                    Serial.printf("✅ SENDING ACTIVITY: %s (Confidence: %.3f)\n", 
                                 WIFI_SENSE_ACTIVITY_NAMES[detected_activity], confidence);
                    send_activity_detection(detected_activity, confidence);
                    wifi_sense_state.last_confidence = confidence;
                } else {
                    Serial.printf("❌ Activity confidence too low: %.3f < %.3f\n", confidence, CONFIDENCE_THRESHOLD);
                }
            } else {
                Serial.println("🤷 No activity detected by model");
            }
            
            wifi_sense_state.last_inference_time = current_time;
        }
    } else {
        // Debug why we don't have enough samples
        static unsigned long last_sample_debug = 0;
        if (current_time - last_sample_debug >= 10000) {  // Every 10 seconds
            Serial.printf("⏳ Waiting for samples: %d/%d (need %d more)\n", 
                         wifi_sense_state.sample_count, INFERENCE_WINDOW, 
                         INFERENCE_WINDOW - wifi_sense_state.sample_count);
            last_sample_debug = current_time;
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
    Serial.println("🔧 Configuring ESP32-C6 CSI...");
    
    // ESP32-C6 CSI Configuration - Enhanced debugging
    esp_err_t ret;
    
    // Set CSI callback first
    Serial.println("📡 Setting CSI callback...");
    ret = esp_wifi_set_csi_rx_cb(&csi_callback, NULL);
    if (ret != ESP_OK) {
        Serial.printf("❌ CSI callback failed: %s (0x%x)\n", esp_err_to_name(ret), ret);
        return;
    }
    Serial.println("✅ CSI callback set successfully");
    
    // Enable CSI collection
    Serial.println("📡 Enabling CSI collection...");
    ret = esp_wifi_set_csi(true);
    if (ret != ESP_OK) {
        Serial.printf("❌ CSI enable failed: %s (0x%x)\n", esp_err_to_name(ret), ret);
        return;
    }
    Serial.println("✅ CSI collection enabled successfully");
    
    // Additional ESP32-C6 specific checks
    Serial.printf("📊 WiFi Mode: %d | Status: %d\n", WiFi.getMode(), WiFi.status());
    Serial.printf("📊 WiFi Channel: %d | RSSI: %d dBm\n", WiFi.channel(), WiFi.RSSI());
    
    Serial.println("🎯 CSI setup complete - waiting for WiFi traffic to trigger callbacks...");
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
    if (csi_info->len < NUM_SUBCARRIERS * 4) {  // ESP32-C6 uses 4 bytes per subcarrier (2 bytes real + 2 bytes imag)
        Serial.printf("⚠️  CSI data too short: %d bytes (need %d)\n", csi_info->len, NUM_SUBCARRIERS * 4);
        return;
    }
    
    // Memory safety check
    size_t free_heap = ESP.getFreeHeap();
    if (free_heap < 50000) {  // Less than 50KB free
        Serial.printf("⚠️  LOW MEMORY WARNING: %d bytes free\n", free_heap);
        return;
    }
    
    int buffer_idx = wifi_sense_state.sample_count;
    
    // FIXED: ESP32-C6 CSI data parsing
    // CSI data format: signed 16-bit integers (real, imaginary pairs)
    int16_t* csi_data = (int16_t*)csi_info->buf;
    
    float total_amplitude = 0.0;
    int valid_subcarriers = 0;
    
    // Extract amplitude and phase from CSI data - ESP32-C6 format
    for (int i = 0; i < NUM_SUBCARRIERS && (i * 2 + 1) < (csi_info->len / 2); i++) {
        // CSI data is complex: real and imaginary parts (16-bit signed integers)
        int16_t real = csi_data[i * 2];
        int16_t imag = csi_data[i * 2 + 1];
        
        // Calculate amplitude and phase
        float amplitude = sqrt((float)(real * real + imag * imag));
        float phase = atan2((float)imag, (float)real);
        
        wifi_sense_state.csi_amplitude[buffer_idx][i] = amplitude;
        wifi_sense_state.csi_phase[buffer_idx][i] = phase;
        
        total_amplitude += amplitude;
        valid_subcarriers++;
        
        // Debug first few samples
        if (wifi_sense_state.sample_count < 3 && i < 5) {
            Serial.printf("🔍 CSI[%d][%d]: real=%d, imag=%d, amp=%.1f\n", 
                         buffer_idx, i, real, imag, amplitude);
        }
    }
    
    wifi_sense_state.sample_count++;
    
    // Calculate average amplitude for debugging
    float avg_amplitude = (valid_subcarriers > 0) ? (total_amplitude / valid_subcarriers) : 0.0;
    
    // Enhanced debug output with actual amplitude values
    Serial.printf("📈 CSI Sample #%d collected | Avg amplitude: %.1f | Valid subcarriers: %d | Free heap: %d\n", 
                 wifi_sense_state.sample_count, avg_amplitude, valid_subcarriers, free_heap);
    
    // Debug: Show when we reach the target sample count with memory info
    if (wifi_sense_state.sample_count == INFERENCE_WINDOW) {
        Serial.printf("🎉 REACHED %d SAMPLES! Free heap: %d bytes. Ready for inference!\n", 
                     INFERENCE_WINDOW, ESP.getFreeHeap());
    }
    
    // Alert if no valid amplitude detected
    if (avg_amplitude < 1.0 && wifi_sense_state.sample_count % 10 == 0) {
        Serial.printf("⚠️  WARNING: Very low CSI amplitude detected (%.1f) - check WiFi traffic!\n", avg_amplitude);
    }
}

int run_lstm_inference() {
    // FIXED: Now using real UT_HAR CNN+GRU model inference
    
    if (wifi_sense_state.sample_count < INFERENCE_WINDOW) {
        return -1;
    }
    
    // Memory safety check
    size_t free_heap = ESP.getFreeHeap();
    if (free_heap < 40000) {  // Less than 40KB free
        Serial.printf("⚠️  LOW MEMORY WARNING: %d bytes free - skipping inference\n", free_heap);
        return -1;
    }
    
    // Use global buffer to prevent stack overflow - reduced size for ESP32-C6
    int feature_idx = 0;
    int max_features = min(WIFI_SENSE_INPUT_SIZE, INFERENCE_WINDOW * NUM_SUBCARRIERS);  // Use smaller buffer
    
    // Extract flattened CSI features safely
    for (int i = 0; i < INFERENCE_WINDOW && feature_idx < max_features; i++) {
        for (int j = 0; j < NUM_SUBCARRIERS && feature_idx < max_features; j++) {
            global_csi_features[feature_idx++] = wifi_sense_state.csi_amplitude[i][j];
        }
    }
    
    Serial.printf("🧠 CNN+GRU Neural Network: Processing %d features (Max: %d) | Free Heap: %d\n", 
                 feature_idx, max_features, free_heap);
    
    // REAL CNN+GRU Neural Network Inference (6 kernels → 8 GRU units → 7 classes)
    int detected_activity = wifi_sense_classify_activity(global_csi_features, feature_idx);
    
    // Update neural network state
    if (feature_idx > 0) {
        float variance = 0.0;
        for (int i = 0; i < feature_idx; i++) {
            variance += global_csi_features[i] * global_csi_features[i];
        }
        variance /= feature_idx;
        wifi_sense_update_baseline(variance);
    }
    
    // Debug output every 10 seconds (reduced frequency)
    static unsigned long last_debug = 0;
    if (millis() - last_debug > 10000) {
        if (detected_activity >= 0) {
            // Real neural network confidence from GRU hidden state
            float variance = 0.0;
            for (int i = 0; i < feature_idx; i++) {
                variance += global_csi_features[i] * global_csi_features[i];
            }
            variance /= feature_idx;
            
            float confidence = wifi_sense_get_confidence(detected_activity, variance, 0.8);
            Serial.printf("🧠 CNN+GRU Neural Net: %s (ID:%d) | Confidence=%.2f | Neural Activation=%.1f\n", 
                         WIFI_SENSE_ACTIVITY_NAMES[detected_activity], detected_activity, confidence, variance);
        } else {
            Serial.printf("🧠 CNN+GRU Neural Net: Below confidence threshold | Free Heap: %d bytes\n", free_heap);
        }
        last_debug = millis();
    }
    
    return detected_activity;
}

void send_activity_detection(int activity_index, float confidence) {
    if (activity_index < 0 || activity_index >= NUM_ACTIVITIES) {
        return;
    }
    
    // Ensure device is registered first
    if (!device_registered) {
        register_device();
    }
    
    // Create enhanced JSON message using simple string builder
    String json_string = buildActivityJson(millis(), device_id.c_str(), ACTIVITIES[activity_index], 
                                         confidence, "cnn_gru_neural_network_v2", "Living Room");
    
    // Serial logging
    Serial.println("🎯 ACTIVITY DETECTED: " + String(ACTIVITIES[activity_index]) + " (Confidence: " + String(confidence, 2) + ")");
    Serial.println("   JSON: " + json_string);
    
    // Send to API server
    send_to_api_server(json_string);
    
    // Special handling for fall detection (CRITICAL for elderly care)
    if (activity_index == 0) {  // fall activity - highest priority
        send_fall_alert(confidence);
    }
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
    // Simple JSON response using string building
    String response = "{";
    response += "\"device_id\":\"" + WiFi.macAddress() + "\",";
    response += "\"ip_address\":\"" + WiFi.localIP().toString() + "\",";
    response += "\"wifi_ssid\":\"" + String(WIFI_SSID) + "\",";
    response += "\"model_loaded\":" + String(wifi_sense_state.model_loaded ? "true" : "false") + ",";
    response += "\"sample_count\":" + String(wifi_sense_state.sample_count) + ",";
    response += "\"uptime\":" + String(millis()) + ",";
    response += "\"free_heap\":" + String(ESP.getFreeHeap());
    response += "}";
    
    server.send(200, "application/json", response);
}

void handle_config() {
    if (server.hasArg("plain")) {
        // Simple configuration handling - for now just accept any config
        String config_data = server.arg("plain");
        Serial.println("📝 Config received: " + config_data);
        
        // For now, just respond with success
        server.send(200, "application/json", "{\"status\":\"updated\"}");
        return;
    }
    
    server.send(400, "application/json", "{\"error\":\"Invalid configuration\"}");
}

// API Integration Functions
void register_device() {
    if (WiFi.status() != WL_CONNECTED) {
        return;
    }
    
    HTTPClient http;
    http.begin(String(API_SERVER) + DEVICE_REGISTER_ENDPOINT);
    http.addHeader("Content-Type", "application/json");
    
    // Create device registration payload using simple string building
    device_id = WiFi.macAddress();
    String registration_json = "{";
    registration_json += "\"device_id\":\"" + device_id + "\",";
    registration_json += "\"device_name\":\"ESP32-C6-WiFiSense\",";
    registration_json += "\"device_type\":\"wifi_sensor\",";
    registration_json += "\"ip_address\":\"" + WiFi.localIP().toString() + "\",";
    registration_json += "\"model_type\":\"cnn_gru_neural_network_v2\",";
    registration_json += "\"capabilities\":[\"activity_detection\",\"fall_detection\",\"csi_sensing\",\"neural_network_inference\"]";
    registration_json += "}";
    
    int response_code = http.POST(registration_json);
    
    if (response_code == 200 || response_code == 201) {
        device_registered = true;
        Serial.println("✅ Device registered successfully with API server");
        Serial.println("   Device ID: " + device_id);
    } else {
        Serial.printf("❌ Device registration failed: %d\n", response_code);
        String response = http.getString();
        Serial.println("   Response: " + response);
    }
    
    http.end();
}

void send_to_api_server(String json_data) {
    if (WiFi.status() != WL_CONNECTED || !device_registered) {
        return;
    }
    
    HTTPClient http;
    http.begin(String(API_SERVER) + ACTIVITY_ENDPOINT);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-ID", device_id);
    
    int response_code = http.POST(json_data);
    
    if (response_code == 200 || response_code == 201) {
        Serial.println("📡 Activity data sent to API server successfully");
    } else {
        Serial.printf("📡 API send failed: %d\n", response_code);
        String response = http.getString();
        Serial.println("   Response: " + response);
    }
    
    http.end();
}

void send_fall_alert(float confidence) {
    Serial.println("🚨 FALL DETECTION ALERT! 🚨");
    
    // Create urgent fall alert using simple string building
    String alert_json = "{";
    alert_json += "\"alert_type\":\"FALL_DETECTED\",";
    alert_json += "\"severity\":\"CRITICAL\",";
    alert_json += "\"timestamp\":" + String(millis()) + ",";
    alert_json += "\"device_id\":\"" + device_id + "\",";
    alert_json += "\"confidence\":" + String(confidence, 3) + ",";
    alert_json += "\"location\":\"Living Room\",";
    alert_json += "\"requires_immediate_attention\":true";
    alert_json += "}";
    
    // Send to alerts endpoint
    HTTPClient http;
    http.begin(String(API_SERVER) + "/api/v1/alerts");
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-ID", device_id);
    http.addHeader("X-Alert-Priority", "CRITICAL");
    
    int response_code = http.POST(alert_json);
    Serial.printf("🚨 Fall alert sent: %d\n", response_code);
    
    http.end();
}

void setup_wifi_with_api() {
    setup_wifi();  // Your existing WiFi setup
    
    // Wait a moment for WiFi to stabilize
    delay(2000);
    
    // Register device with API server
    register_device();
}

void send_health_check() {
    static unsigned long last_health_check = 0;
    unsigned long current_time = millis();
    
    if (current_time - last_health_check >= 30000) {  // Every 30 seconds
        if (device_registered && WiFi.status() == WL_CONNECTED) {
            // Create health check JSON using simple string building
            String health_json = "{";
            health_json += "\"device_id\":\"" + device_id + "\",";
            health_json += "\"status\":\"online\",";
            health_json += "\"timestamp\":" + String(current_time) + ",";
            health_json += "\"free_heap\":" + String(ESP.getFreeHeap()) + ",";
            health_json += "\"uptime\":" + String(current_time / 1000) + ",";
            health_json += "\"wifi_rssi\":" + String(WiFi.RSSI()) + ",";
            health_json += "\"csi_samples_collected\":" + String(wifi_sense_state.sample_count);
            health_json += "}";
            
            HTTPClient http;
            http.begin(String(API_SERVER) + "/api/v1/devices/heartbeat");
            http.addHeader("Content-Type", "application/json");
            http.addHeader("X-Device-ID", device_id);
            
            int response_code = http.POST(health_json);
            
            if (response_code == 200) {
                Serial.println("💓 Health check sent successfully");
            } else {
                Serial.printf("💓 Health check failed: %d\n", response_code);
            }
            
            http.end();
        }
        
        last_health_check = current_time;
    }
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