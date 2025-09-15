/*
 * WiFi-Sense UT_HAR CNN+GRU Model with Real Trained Weights
 * Compact ESP32 implementation based on TensorFlow Lite conversion
 * Generated: 2025-07-04T11:16:00.000000
 * Source: wifi_sense_UT_HAR_data_CNN+GRU_20250702_145842.pth (90.66% accuracy)
 */

#ifndef WIFI_SENSE_LSTM_H
#define WIFI_SENSE_LSTM_H

#include <Arduino.h>

// Enable TensorFlow Lite model for real neural network inference
// #define USE_TENSORFLOW_LITE  // DISABLED: TensorFlow Lite Micro not installed

// Real TensorFlow Lite Micro implementation (DISABLED)
#ifdef USE_TENSORFLOW_LITE_DISABLED
#include <tensorflow/lite/micro/all_ops_resolver.h>
#include <tensorflow/lite/micro/micro_interpreter.h>
#include <tensorflow/lite/micro/tflite_bridge/micro_error_reporter.h>
#include <tensorflow/lite/schema/schema_generated.h>
#endif

// Model configuration (Updated to match TensorFlow Lite model)
#define WIFI_SENSE_INPUT_SIZE 250        // Features per timestep (CSI subcarriers)
#define WIFI_SENSE_SEQUENCE_LENGTH 32    // Temporal window (reduced for memory)
#define WIFI_SENSE_NUM_CLASSES 7         // UT_HAR activities

// Neural network architecture (Compact version of real model)
#define NUM_CNN_FILTERS 64               // Reduced from 250 for memory
#define CNN_KERNEL_SIZE_1 12            // First conv layer kernel  
#define CNN_KERNEL_SIZE_2 5             // Second conv layer kernel
#define CNN_KERNEL_SIZE_3 5             // Third conv layer kernel
#define GRU_HIDDEN_SIZE 32              // Reduced from 128 for memory

// Activity indices (UT_HAR dataset)
#define ACTIVITY_FALL 0
#define ACTIVITY_LIE 1
#define ACTIVITY_PICKUP 2
#define ACTIVITY_RUN 3
#define ACTIVITY_SIT 4
#define ACTIVITY_STAND 5
#define ACTIVITY_WALK 6

// Activity names
extern const char* WIFI_SENSE_ACTIVITY_NAMES[WIFI_SENSE_NUM_CLASSES];

// Main inference functions
int wifi_sense_classify_activity(float* csi_features, int feature_length);
float wifi_sense_get_confidence(int activity_class, float variance, float temporal_score);

// Model initialization
bool wifi_sense_init_model(void);
void wifi_sense_cleanup_model(void);

// Neural network layers (Based on real trained model)
void apply_cnn_layer_1(float* input_features, int feature_length, float* output);
void apply_cnn_layer_2(float* input_features, int feature_length, float* output);  
void apply_cnn_layer_3(float* input_features, int feature_length, float* output);
void apply_gru_layer(float* cnn_features, int sequence_pos, float* hidden_state);
void apply_fc_layer(float* hidden_state, float* class_scores);

// Activation functions
float relu(float x);
float sigmoid(float x);
float tanh_activation(float x);
void softmax(float* input, float* output, int length);

// Feature preprocessing (CSI normalization)
void normalize_csi_features(float* features, int length);
float calculate_feature_mean(float* features, int length);
float calculate_feature_std(float* features, int length, float mean);

// TensorFlow Lite integration (DISABLED)
#ifdef USE_TENSORFLOW_LITE_DISABLED
#include "wifi_sense_tflite_model.h"

// TensorFlow Lite global variables
extern tflite::MicroInterpreter* tflite_interpreter;
extern bool tflite_model_loaded;
extern const size_t kTensorArenaSize;

// TensorFlow Lite functions
bool tflite_init_model(void);
void tflite_cleanup_model(void);
bool tflite_inference_available(void);
int tflite_classify_activity(float* csi_features, float* confidence);

// Activity-specific scoring functions
float calculate_sudden_change_score(float* features, int length);
float calculate_consistency_score(float* features, int length);
float calculate_pickup_score(float* features, int length);
float calculate_high_energy_score(float* features, int length);
float calculate_transition_score(float* features, int length);
float calculate_stability_score(float* features, int length);
float calculate_rhythmic_score(float* features, int length);
#endif

#endif // WIFI_SENSE_LSTM_H
