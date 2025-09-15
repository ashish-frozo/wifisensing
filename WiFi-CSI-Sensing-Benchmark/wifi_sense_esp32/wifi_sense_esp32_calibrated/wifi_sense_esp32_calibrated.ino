         
         
         
         /*
 * WiFi-CSI ESP32 Client for Room-Calibrated Inference
 * ==================================================
 * 
 * This ESP32 client connects to the room calibration server
 * for maximum accuracy with environmental adaptation.
 * 
 * Features:
 * - Connects to room calibration server on port 5003
 * - Checks calibration status and displays it
 * - Uses room-calibrated inference for better accuracy
 * - Displays calibration status in CSI samples
 * 
 * Hardware: ESP32-C6 with WiFi CSI capability
 * Server: Room-calibrated PyTorch ResNet18 model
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

// Room Calibration Server Configuration
const char* CALIBRATION_SERVER_URL = "http://192.168.29.165:5003/api/v1/inference";
const char* CALIBRATION_STATUS_URL = "http://192.168.29.165:5003/api/v1/calibration/status";
const char* SERVER_BASE_URL = "http://192.168.29.165:5003";

// CSI Configuration
#define MAX_CSI_SAMPLES 64
#define NUM_SUBCARRIERS 32
#define INFERENCE_WINDOW 64
#define CONFIDENCE_THRESHOLD 0.25  // Lower threshold for calibrated inference

// Activity Configuration
const char* ACTIVITY_NAMES[] = {"box", "circle", "clean", "fall", "run", "walk"};
const int NUM_ACTIVITIES = 6;

// Device Configuration
String device_id;
bool room_calibrated = false;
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
unsigned long last_calibration_check = 0;
int inference_count = 0;

// Statistics
unsigned long total_inferences = 0;
unsigned long successful_inferences = 0;
unsigned long failed_inferences = 0;

// Forward declarations
void IRAM_ATTR csi_callback(void* ctx, wifi_csi_info_t* info);
void perform_calibrated_inference();
void process_server_response(String response);
void check_calibration_status();
void test_server_connectivity();
void reset_csi_buffer();
void setup_local_server();
void handle_root();
void handle_status();
void handle_calibration_status();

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
    
    // Debug output every 10 samples with calibration status
    if (csi_data.sample_count % 10 == 0) {
        float avg_amplitude = 0;
        for (int i = 0; i < NUM_SUBCARRIERS; i++) {
            avg_amplitude += csi_data.amplitude[csi_data.sample_count-1][i];
        }
        avg_amplitude /= NUM_SUBCARRIERS;
        
        Serial.printf("📈 CSI Sample #%d | Avg Amplitude: %.1f | Calibrated: %s\n", 
                     csi_data.sample_count, avg_amplitude, room_calibrated ? "✅" : "❌");
    }
}

void setup() {
    Serial.begin(115200);
    delay(2000);
    
    Serial.println("🏠 WiFi-CSI ESP32 Client for Room-Calibrated Inference");
    Serial.println("=======================================================");
    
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
    
    // Test server connectivity
    test_server_connectivity();
    
    // Check calibration status
    check_calibration_status();
    
    Serial.println("✅ ESP32 Client initialized successfully");
    Serial.printf("📱 Device ID: %s\n", device_id.c_str());
    Serial.printf("🌐 IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("🔗 Calibration Server: %s\n", SERVER_BASE_URL);
    Serial.printf("🏠 Room Calibrated: %s\n", room_calibrated ? "✅ YES" : "❌ NO");
    Serial.println("=======================================================");
}

void loop() {
    // Handle local web server
    local_server.handleClient();
    
    // Check calibration status every 60 seconds
    if (millis() - last_calibration_check > 60000) {
        check_calibration_status();
        last_calibration_check = millis();
    }
    
    // Check if we have enough CSI samples for inference
    if (csi_data.ready_for_inference && csi_data.sample_count >= INFERENCE_WINDOW) {
        perform_calibrated_inference();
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
    Serial.println("✅ WiFi connected");
    Serial.printf("🌐 IP Address: %s\n", WiFi.localIP().toString().c_str());
}

void setup_csi_monitoring() {
    // Initialize CSI configuration
    esp_err_t ret = esp_wifi_set_csi_rx_cb(csi_callback, NULL);
    if (ret != ESP_OK) {
        Serial.printf("❌ Failed to set CSI callback: %s\n", esp_err_to_name(ret));
        return;
    }
    
    // Enable CSI
    ret = esp_wifi_set_csi(true);
    if (ret != ESP_OK) {
        Serial.printf("❌ Failed to enable CSI: %s\n", esp_err_to_name(ret));
        return;
    }
    
    Serial.println("✅ CSI monitoring enabled");
}

void check_calibration_status() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("❌ WiFi not connected");
        return;
    }
    
    HTTPClient http;
    http.begin(CALIBRATION_STATUS_URL);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("User-Agent", "ESP32-WiFi-CSI-Client");
    http.setTimeout(10000);
    
    int httpCode = http.GET();
    
    if (httpCode > 0) {
        String response = http.getString();
        
        if (httpCode == 200) {
            // Parse simplified JSON response
            DynamicJsonDocument doc(512);  // Smaller buffer for simplified response
            DeserializationError error = deserializeJson(doc, response);
            
            if (!error) {
                bool prev_calibrated = room_calibrated;
                room_calibrated = doc["room_calibrated"] | false;
                
                if (room_calibrated != prev_calibrated) {
                    Serial.printf("🏠 Calibration status changed: %s\n", 
                                 room_calibrated ? "✅ CALIBRATED" : "❌ NOT CALIBRATED");
                }
                
                if (room_calibrated) {
                    int baseline_samples = doc["baseline_samples"] | 0;
                    int total_activity_samples = doc["total_activity_samples"] | 0;
                    Serial.printf("📊 Room calibration active - Baseline: %d, Activity: %d\n", 
                                 baseline_samples, total_activity_samples);
                }
            } else {
                Serial.printf("❌ Failed to parse calibration status: %s\n", error.c_str());
                Serial.printf("📄 Response: %s\n", response.c_str());
            }
        } else {
            Serial.printf("❌ HTTP error checking calibration status: %d\n", httpCode);
        }
    } else {
        Serial.printf("❌ Failed to connect to calibration server: %s\n", http.errorToString(httpCode).c_str());
        room_calibrated = false;
    }
    
    http.end();
}

void perform_calibrated_inference() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("❌ WiFi not connected");
        return;
    }
    
    // Prepare CSI data for transmission
    DynamicJsonDocument doc(8192);
    JsonArray csi_array = doc.createNestedArray("csi_data");
    
    // Flatten CSI data into a single array
    for (int sample = 0; sample < min(csi_data.sample_count, INFERENCE_WINDOW); sample++) {
        for (int subcarrier = 0; subcarrier < NUM_SUBCARRIERS; subcarrier++) {
            csi_array.add(csi_data.amplitude[sample][subcarrier]);
        }
    }
    
    doc["device_id"] = device_id;
    doc["timestamp"] = millis();
    doc["samples"] = min(csi_data.sample_count, INFERENCE_WINDOW);
    doc["subcarriers"] = NUM_SUBCARRIERS;
    
    String json_payload;
    serializeJson(doc, json_payload);
    
    // Send to calibration server
    HTTPClient http;
    http.begin(CALIBRATION_SERVER_URL);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("User-Agent", "ESP32-WiFi-CSI-Client");
    http.setTimeout(15000);
    
    int httpCode = http.POST(json_payload);
    
    if (httpCode > 0) {
        String response = http.getString();
        
        if (httpCode == 200) {
            successful_inferences++;
            process_server_response(response);
        } else {
            failed_inferences++;
            Serial.printf("❌ HTTP error: %d - %s\n", httpCode, response.c_str());
        }
    } else {
        failed_inferences++;
        Serial.printf("❌ Connection error: %s\n", http.errorToString(httpCode).c_str());
    }
    
    total_inferences++;
    http.end();
}

void process_server_response(String response) {
    DynamicJsonDocument doc(1024);
    DeserializationError error = deserializeJson(doc, response);
    
    if (error) {
        Serial.printf("❌ Failed to parse response: %s\n", error.c_str());
        return;
    }
    
    String predicted_activity = doc["predicted_activity"] | "unknown";
    float confidence = doc["confidence"] | 0.0;
    bool is_calibrated = doc["room_calibrated"] | false;
    
    inference_count++;
    
    // Display result with calibration indicator
    Serial.printf("🎯 Inference #%d: %s (%.1f%%) %s\n", 
                 inference_count, 
                 predicted_activity.c_str(), 
                 confidence * 100,
                 is_calibrated ? "🏠📊" : "📊");
    
    // Special handling for fall detection
    if (predicted_activity == "fall" && confidence > CONFIDENCE_THRESHOLD) {
        Serial.println("🚨 FALL DETECTED! Alert triggered!");
        // Add fall alert logic here
    }
    
    // Update calibration status from response
    room_calibrated = is_calibrated;
}

void test_server_connectivity() {
    Serial.println("🔍 Testing server connectivity...");
    
    HTTPClient http;
    http.begin(SERVER_BASE_URL);
    http.addHeader("User-Agent", "ESP32-WiFi-CSI-Client");
    http.setTimeout(5000);
    
    int httpCode = http.GET();
    
    if (httpCode > 0) {
        server_available = true;
        Serial.printf("✅ Server available (HTTP %d)\n", httpCode);
    } else {
        server_available = false;
        Serial.printf("❌ Server unavailable: %s\n", http.errorToString(httpCode).c_str());
    }
    
    http.end();
}

void reset_csi_buffer() {
    csi_data.sample_count = 0;
    csi_data.ready_for_inference = false;
    memset(csi_data.amplitude, 0, sizeof(csi_data.amplitude));
    memset(csi_data.timestamp, 0, sizeof(csi_data.timestamp));
}

void setup_local_server() {
    local_server.on("/", handle_root);
    local_server.on("/status", handle_status);
    local_server.on("/calibration", handle_calibration_status);
    local_server.begin();
    
    Serial.println("🌐 Local web server started on port 80");
}

void handle_root() {
    String html = "<!DOCTYPE html><html><head><title>WiFi-CSI ESP32 Client</title></head><body>";
    html += "<h1>🏠 WiFi-CSI Room-Calibrated Client</h1>";
    html += "<h2>Device Status</h2>";
    html += "<p><strong>Device ID:</strong> " + device_id + "</p>";
    html += "<p><strong>WiFi Status:</strong> ";
    html += (WiFi.status() == WL_CONNECTED ? "Connected" : "Disconnected");
    html += "</p>";
    html += "<p><strong>Server Status:</strong> ";
    html += (server_available ? "Available" : "Unavailable");
    html += "</p>";
    html += "<p><strong>Room Calibrated:</strong> ";
    html += (room_calibrated ? "✅ YES" : "❌ NO");
    html += "</p>";
    html += "<h2>Statistics</h2>";
    html += "<p><strong>Total Inferences:</strong> " + String(total_inferences) + "</p>";
    html += "<p><strong>Successful:</strong> " + String(successful_inferences) + "</p>";
    html += "<p><strong>Failed:</strong> " + String(failed_inferences) + "</p>";
    html += "<p><strong>CSI Samples:</strong> " + String(csi_data.sample_count) + "</p>";
    html += "<h2>Links</h2>";
    html += "<p><a href='/status'>JSON Status</a></p>";
    html += "<p><a href='/calibration'>Calibration Status</a></p>";
    html += "</body></html>";
    
    local_server.send(200, "text/html", html);
}

void handle_status() {
    DynamicJsonDocument doc(1024);
    doc["device_id"] = device_id;
    doc["wifi_connected"] = WiFi.status() == WL_CONNECTED;
    doc["server_available"] = server_available;
    doc["room_calibrated"] = room_calibrated;
    doc["total_inferences"] = total_inferences;
    doc["successful_inferences"] = successful_inferences;
    doc["failed_inferences"] = failed_inferences;
    doc["csi_samples"] = csi_data.sample_count;
    doc["uptime"] = millis();
    
    String json_string;
    serializeJson(doc, json_string);
    
    local_server.send(200, "application/json", json_string);
}

void handle_calibration_status() {
    DynamicJsonDocument doc(512);
    doc["room_calibrated"] = room_calibrated;
    doc["calibration_server"] = SERVER_BASE_URL;
    doc["last_check"] = millis() - last_calibration_check;
    
    String json_string;
    serializeJson(doc, json_string);
    
    local_server.send(200, "application/json", json_string);
} 