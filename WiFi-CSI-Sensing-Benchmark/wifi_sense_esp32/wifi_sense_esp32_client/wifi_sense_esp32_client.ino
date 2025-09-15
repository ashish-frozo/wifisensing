/*
 * WiFi-CSI ESP32 Client for High-Accuracy Server-Based Inference
 * ==============================================================
 * 
 * This ESP32 client collects CSI data and sends it to a server running
 * the actual PyTorch model for maximum accuracy (99.24%) inference.
 * 
 * Features:
 * - Collects high-quality CSI data
 * - Sends data to inference server via HTTP POST
 * - Receives accurate predictions from server
 * - Optimized for real-time activity detection
 * - Fall detection alerts for elderly care
 * 
 * Hardware: ESP32-C6 with WiFi CSI capability
 * Server: PyTorch ResNet18 model (99.24% accuracy)
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <WebServer.h>
#include <esp_wifi.h>
#include <esp_log.h>
#include <esp_err.h>

// Network Configuration
const char* WIFI_SSID = "JioFiber-UESm7";
const char* WIFI_PASSWORD = "Abhiashish";

// Server Configuration - ESP32-Optimized Server
const char* INFERENCE_SERVER_URL = "http://192.168.29.165:5002/api/v1/inference";
const char* REGISTER_SERVER_URL = "http://192.168.29.165:5002/api/v1/devices/register";
const char* HEARTBEAT_SERVER_URL = "http://192.168.29.165:5002/api/v1/devices/heartbeat";
const char* API_BASE_URL = "http://192.168.29.165:8080";
const char* API_REGISTER_ENDPOINT = "/api/v1/devices/register";
const char* API_ACTIVITY_ENDPOINT = "/api/v1/devices/activities";

// CSI Configuration
#define MAX_CSI_SAMPLES 64
#define NUM_SUBCARRIERS 32
#define INFERENCE_WINDOW 64
#define CONFIDENCE_THRESHOLD 0.60  // Higher threshold for server-based inference

// Activity Configuration
const char* ACTIVITY_NAMES[] = {"box", "circle", "clean", "fall", "run", "walk"};
const int NUM_ACTIVITIES = 6;

// Device Configuration
String device_id;
bool device_registered = false;
bool server_available = false;

// CSI Data Structure
struct CSIData {
    float amplitude[MAX_CSI_SAMPLES][NUM_SUBCARRIERS];
    int sample_count;
    unsigned long timestamp[MAX_CSI_SAMPLES];
    bool ready_for_inference;
};

// Global State
CSIData csi_data;
WebServer local_server(80);
unsigned long last_inference_time = 0;
unsigned long last_heartbeat = 0;
int inference_count = 0;

// Statistics
unsigned long total_inferences = 0;
unsigned long successful_inferences = 0;
unsigned long failed_inferences = 0;

// Forward declarations
void IRAM_ATTR csi_callback(void* ctx, wifi_csi_info_t* info);
void perform_server_inference();
void process_server_response(String response);
void send_activity_detection(int activity_index, float confidence);
void send_fall_alert(float confidence);
void test_server_connectivity();
void register_device();
void send_heartbeat();
void reset_csi_buffer();
void setup_local_server();
void handle_root();
void handle_status();
void handle_test_inference();

// CSI Configuration - Basic ESP32 Compatible

// CSI Callback Function
void IRAM_ATTR csi_callback(void* ctx, wifi_csi_info_t* info) {
    if (!info || !info->buf || info->len == 0) {
        return;
    }
    
    // Check if we have space for more samples
    if (csi_data.sample_count >= MAX_CSI_SAMPLES) {
        csi_data.ready_for_inference = true;
        return;
    }
    
    // Extract CSI data
    wifi_csi_info_t* csi_info = (wifi_csi_info_t*)info;
    int8_t* csi_raw = (int8_t*)csi_info->buf;
    
    // Calculate amplitude for each subcarrier
    for (int i = 0; i < NUM_SUBCARRIERS && i < info->len/2; i++) {
        int real = csi_raw[i*2];
        int imag = csi_raw[i*2 + 1];
        csi_data.amplitude[csi_data.sample_count][i] = sqrt(real*real + imag*imag);
    }
    
    // Store timestamp
    csi_data.timestamp[csi_data.sample_count] = millis();
    csi_data.sample_count++;
    
    // Check if we have enough samples
    if (csi_data.sample_count >= INFERENCE_WINDOW) {
        csi_data.ready_for_inference = true;
    }
    
    // Debug output every 10 samples
    if (csi_data.sample_count % 10 == 0) {
        float avg_amplitude = 0;
        for (int i = 0; i < NUM_SUBCARRIERS; i++) {
            avg_amplitude += csi_data.amplitude[csi_data.sample_count-1][i];
        }
        avg_amplitude /= NUM_SUBCARRIERS;
        
        Serial.printf("📈 CSI Sample #%d | Avg Amplitude: %.1f | Free Heap: %d\n", 
                     csi_data.sample_count, avg_amplitude, ESP.getFreeHeap());
    }
}

void setup() {
    Serial.begin(115200);
    delay(2000);
    
    Serial.println("🚀 WiFi-CSI ESP32 Client for High-Accuracy Inference");
    Serial.println("====================================================");
    
    // Initialize CSI data structure
    memset(&csi_data, 0, sizeof(csi_data));
    
    // Initialize WiFi
    setup_wifi();
    
    // Initialize device ID
    device_id = WiFi.macAddress();
    device_id.replace(":", "");
    
    // Initialize CSI monitoring
    setup_csi_monitoring();
    
    // Setup local web server
    setup_local_server();
    
    // Register with API server
    register_device();
    
    // Test server connectivity
    test_server_connectivity();
    
    Serial.println("✅ ESP32 Client initialized successfully");
    Serial.printf("📱 Device ID: %s\n", device_id.c_str());
    Serial.printf("🌐 IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("🔗 Inference Server: %s\n", INFERENCE_SERVER_URL);
    Serial.println("====================================================");
}

void loop() {
    // Handle local web server
    local_server.handleClient();
    
    // Send heartbeat every 30 seconds
    if (millis() - last_heartbeat > 30000) {
        send_heartbeat();
        last_heartbeat = millis();
    }
    
    // Check if we have enough CSI samples for inference
    if (csi_data.ready_for_inference && csi_data.sample_count >= INFERENCE_WINDOW) {
        perform_server_inference();
        reset_csi_buffer();
    }
    
    delay(50);
}

void setup_wifi() {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    
    Serial.print("🔗 Connecting to WiFi");
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    
    Serial.println();
    Serial.printf("✅ Connected to %s\n", WIFI_SSID);
    Serial.printf("📡 IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("📶 Signal Strength: %d dBm\n", WiFi.RSSI());
}

void setup_csi_monitoring() {
    Serial.println("📡 Initializing CSI monitoring...");
    
    // Set CSI callback first
    esp_err_t ret = esp_wifi_set_csi_rx_cb(csi_callback, NULL);
    if (ret != ESP_OK) {
        Serial.printf("❌ Failed to set CSI callback: %s (0x%x)\n", esp_err_to_name(ret), ret);
        Serial.println("⚠️ CSI callback failed - continuing anyway");
    } else {
        Serial.println("✅ CSI callback set successfully");
    }
    
    // Enable CSI (basic enablement without complex config)
    ret = esp_wifi_set_csi(true);
    if (ret != ESP_OK) {
        Serial.printf("❌ Failed to enable CSI: %s (0x%x)\n", esp_err_to_name(ret), ret);
        Serial.println("⚠️ CSI enablement failed - continuing anyway");
    } else {
        Serial.println("✅ CSI enabled successfully");
    }
    
    Serial.println("📡 CSI monitoring setup complete");
    Serial.println("📝 Note: Advanced CSI config skipped for ESP32-C6 compatibility");
}

void perform_server_inference() {
    if (!server_available) {
        Serial.println("⚠️ Server not available, skipping inference");
        return;
    }
    
    Serial.printf("🧠 Sending %d CSI samples to server for inference...\n", csi_data.sample_count);
    
    // Prepare CSI data for transmission
    DynamicJsonDocument doc(8192);
    JsonArray csi_array = doc.createNestedArray("csi_data");
    
    // Flatten the CSI data
    for (int i = 0; i < csi_data.sample_count; i++) {
        for (int j = 0; j < NUM_SUBCARRIERS; j++) {
            csi_array.add(csi_data.amplitude[i][j]);
        }
    }
    
    doc["device_id"] = device_id;
    doc["sample_count"] = csi_data.sample_count;
    doc["timestamp"] = millis();
    doc["inference_id"] = ++inference_count;
    
    // Convert to JSON string
    String json_string;
    serializeJson(doc, json_string);
    
    // Send to server
    HTTPClient http;
    http.begin(INFERENCE_SERVER_URL);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-ID", device_id);
    
    int response_code = http.POST(json_string);
    
    if (response_code == 200) {
        String response = http.getString();
        process_server_response(response);
        successful_inferences++;
    } else {
        Serial.printf("❌ Server inference failed: %d\n", response_code);
        failed_inferences++;
    }
    
    http.end();
    total_inferences++;
    
    // Statistics
    float success_rate = (float)successful_inferences / total_inferences * 100;
    Serial.printf("📊 Inference Stats: %lu total, %lu success (%.1f%%)\n", 
                 total_inferences, successful_inferences, success_rate);
}

void process_server_response(String response) {
    DynamicJsonDocument doc(2048);
    deserializeJson(doc, response);
    
    if (doc.containsKey("error")) {
        Serial.printf("❌ Server error: %s\n", doc["error"].as<String>().c_str());
        return;
    }
    
    String activity = doc["predicted_activity"];
    float confidence = doc["confidence"];
    int activity_class = doc["predicted_class"];
    
    Serial.printf("🎯 SERVER RESULT: %s (%.3f confidence)\n", activity.c_str(), confidence);
    
    // Show all class probabilities
    if (doc.containsKey("class_probabilities")) {
        JsonObject probs = doc["class_probabilities"];
        Serial.print("📊 Class Probabilities: ");
        for (JsonPair p : probs) {
            Serial.printf("%s=%.3f ", p.key().c_str(), p.value().as<float>());
        }
        Serial.println();
    }
    
    // Check confidence threshold
    if (confidence >= CONFIDENCE_THRESHOLD) {
        Serial.printf("✅ HIGH CONFIDENCE DETECTION: %s\n", activity.c_str());
        send_activity_detection(activity_class, confidence);
        
        // Special handling for fall detection
        if (activity == "fall") {
            send_fall_alert(confidence);
        }
    } else {
        Serial.printf("⚠️ Low confidence: %.3f < %.3f\n", confidence, CONFIDENCE_THRESHOLD);
    }
}

void send_activity_detection(int activity_index, float confidence) {
    if (activity_index < 0 || activity_index >= NUM_ACTIVITIES) {
        return;
    }
    
    // Create activity JSON
    DynamicJsonDocument doc(1024);
    doc["timestamp"] = millis();
    doc["device_id"] = device_id;
    doc["activity"] = ACTIVITY_NAMES[activity_index];
    doc["confidence"] = confidence;
    doc["model_type"] = "ntu_har_resnet18_server";
    doc["location"] = "Living Room";
    doc["inference_type"] = "server_based";
    
    String json_string;
    serializeJson(doc, json_string);
    
    // Send to API server
    HTTPClient http;
    http.begin(String(API_BASE_URL) + API_ACTIVITY_ENDPOINT);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-ID", device_id);
    
    int response_code = http.POST(json_string);
    
    if (response_code == 200 || response_code == 201) {
        Serial.println("📡 Activity sent to API server successfully");
    } else {
        Serial.printf("📡 API send failed: %d\n", response_code);
    }
    
    http.end();
}

void send_fall_alert(float confidence) {
    Serial.println("🚨 FALL DETECTION ALERT! 🚨");
    
    DynamicJsonDocument doc(1024);
    doc["alert_type"] = "FALL_DETECTED";
    doc["severity"] = "CRITICAL";
    doc["timestamp"] = millis();
    doc["device_id"] = device_id;
    doc["confidence"] = confidence;
    doc["location"] = "Living Room";
    doc["requires_immediate_attention"] = true;
    doc["inference_type"] = "server_based_high_accuracy";
    
    String json_string;
    serializeJson(doc, json_string);
    
    HTTPClient http;
    http.begin(String(API_BASE_URL) + "/api/v1/alerts");
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-ID", device_id);
    http.addHeader("X-Alert-Priority", "CRITICAL");
    
    int response_code = http.POST(json_string);
    Serial.printf("🚨 Fall alert sent: %d\n", response_code);
    
    http.end();
}

void test_server_connectivity() {
    Serial.println("🔍 Testing ESP32-optimized server connectivity...");
    
    HTTPClient http;
    http.begin("http://192.168.29.165:5002/api/v1/health");
    
    int response_code = http.GET();
    
    if (response_code == 200) {
        server_available = true;
        String response = http.getString();
        Serial.println("✅ ESP32-optimized inference server is available");
        Serial.printf("📊 Server response: %s\n", response.c_str());
    } else {
        server_available = false;
        Serial.printf("❌ ESP32-optimized inference server unavailable: %d\n", response_code);
    }
    
    http.end();
}

void register_device() {
    // Register with ESP32-optimized inference server
    HTTPClient http_inference;
    http_inference.begin(REGISTER_SERVER_URL);
    http_inference.addHeader("Content-Type", "application/json");
    
    DynamicJsonDocument doc_inference(1024);
    doc_inference["device_id"] = device_id;
    doc_inference["device_name"] = "ESP32-C6-WiFiSense-Client";
    doc_inference["device_type"] = "wifi_sensor_client";
    doc_inference["ip_address"] = WiFi.localIP().toString();
    doc_inference["model_type"] = "ntu_har_resnet18_esp32_optimized";
    doc_inference["inference_method"] = "esp32_optimized_server_based";
    
    String json_inference;
    serializeJson(doc_inference, json_inference);
    
    int response_inference = http_inference.POST(json_inference);
    
    if (response_inference == 200 || response_inference == 201) {
        Serial.println("✅ Device registered with ESP32-optimized server");
    } else {
        Serial.printf("⚠️ ESP32-optimized server registration failed: %d\n", response_inference);
    }
    
    http_inference.end();
    
    // Also register with legacy API server for compatibility
    HTTPClient http;
    http.begin(String(API_BASE_URL) + API_REGISTER_ENDPOINT);
    http.addHeader("Content-Type", "application/json");
    
    DynamicJsonDocument doc(1024);
    doc["device_id"] = device_id;
    doc["device_name"] = "ESP32-C6-WiFiSense-Client";
    doc["device_type"] = "wifi_sensor_client";
    doc["ip_address"] = WiFi.localIP().toString();
    doc["model_type"] = "ntu_har_resnet18_esp32_optimized";
    doc["inference_method"] = "esp32_optimized_server_based";
    
    JsonArray capabilities = doc.createNestedArray("capabilities");
    capabilities.add("csi_collection");
    capabilities.add("esp32_optimized_inference");
    capabilities.add("fall_detection");
    capabilities.add("activity_detection");
    capabilities.add("enhanced_walking_detection");
    
    String json_string;
    serializeJson(doc, json_string);
    
    int response_code = http.POST(json_string);
    
    if (response_code == 200 || response_code == 201) {
        device_registered = true;
        Serial.println("✅ Device registered with API server");
    } else {
        Serial.printf("⚠️ API server registration failed: %d\n", response_code);
        device_registered = true; // Continue anyway if inference server works
    }
    
    http.end();
}

void send_heartbeat() {
    if (!device_registered) return;
    
    // Send heartbeat to ESP32-optimized server
    HTTPClient http_optimized;
    http_optimized.begin(HEARTBEAT_SERVER_URL);
    http_optimized.addHeader("Content-Type", "application/json");
    
    DynamicJsonDocument doc_optimized(512);
    doc_optimized["device_id"] = device_id;
    doc_optimized["timestamp"] = millis();
    doc_optimized["status"] = "active";
    doc_optimized["inference_count"] = inference_count;
    doc_optimized["server_available"] = server_available;
    doc_optimized["esp32_optimized"] = true;
    
    String json_optimized;
    serializeJson(doc_optimized, json_optimized);
    
    http_optimized.POST(json_optimized);
    http_optimized.end();
    
    // Also send to legacy API server
    HTTPClient http;
    http.begin(String(API_BASE_URL) + "/api/v1/devices/heartbeat");
    http.addHeader("Content-Type", "application/json");
    
    DynamicJsonDocument doc(512);
    doc["device_id"] = device_id;
    doc["timestamp"] = millis();
    doc["status"] = "active";
    doc["inference_count"] = inference_count;
    doc["server_available"] = server_available;
    doc["esp32_optimized"] = true;
    
    String json_string;
    serializeJson(doc, json_string);
    
    http.POST(json_string);
    http.end();
}

void reset_csi_buffer() {
    memset(&csi_data, 0, sizeof(csi_data));
    csi_data.ready_for_inference = false;
}

void setup_local_server() {
    local_server.on("/", handle_root);
    local_server.on("/status", handle_status);
    local_server.on("/test", handle_test_inference);
    local_server.begin();
    
    Serial.printf("🌐 Local server started on http://%s\n", WiFi.localIP().toString().c_str());
}

void handle_root() {
    String html = "<!DOCTYPE html><html><head><title>WiFi-CSI ESP32 Client</title></head>";
    html += "<body><h1>WiFi-CSI High-Accuracy Client</h1>";
    html += "<p>Device ID: " + device_id + "</p>";
    html += "<p>IP Address: " + WiFi.localIP().toString() + "</p>";
    html += "<p>Inference Server: " + String(server_available ? "Available" : "Unavailable") + "</p>";
    html += "<p>Total Inferences: " + String(total_inferences) + "</p>";
    html += "<p>Success Rate: " + String((float)successful_inferences/total_inferences*100) + "%</p>";
    html += "<p>CSI Samples: " + String(csi_data.sample_count) + "</p>";
    html += "</body></html>";
    
    local_server.send(200, "text/html", html);
}

void handle_status() {
    DynamicJsonDocument doc(1024);
    doc["device_id"] = device_id;
    doc["server_available"] = server_available;
    doc["total_inferences"] = total_inferences;
    doc["successful_inferences"] = successful_inferences;
    doc["success_rate"] = (float)successful_inferences/total_inferences*100;
    doc["csi_samples"] = csi_data.sample_count;
    doc["free_heap"] = ESP.getFreeHeap();
    
    String json_string;
    serializeJson(doc, json_string);
    
    local_server.send(200, "application/json", json_string);
}

void handle_test_inference() {
    if (csi_data.sample_count >= 32) {
        perform_server_inference();
        local_server.send(200, "text/plain", "Test inference triggered");
    } else {
        local_server.send(400, "text/plain", "Not enough CSI samples");
    }
} 