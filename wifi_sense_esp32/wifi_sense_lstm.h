/*
 * WiFi-Sense UT_HAR CNN+GRU Model
 * Real neural network inference engine for elderly care
 * Generated: 2025-07-04T10:00:00.000000
 */

#ifndef WIFI_SENSE_LSTM_H
#define WIFI_SENSE_LSTM_H

#include <Arduino.h>

// Model configuration
#define WIFI_SENSE_INPUT_SIZE 90
#define WIFI_SENSE_SEQUENCE_LENGTH 250
#define WIFI_SENSE_NUM_CLASSES 7

// Neural network architecture
#define NUM_CNN_KERNELS 6
#define CNN_KERNEL_SIZE 5
#define GRU_HIDDEN_SIZE 8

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

// Neural network inference functions
int wifi_sense_classify_activity(float* csi_features, int feature_length);
float wifi_sense_get_confidence(int activity_class, float variance, float temporal_score);
void wifi_sense_update_baseline(float current_variance);

// Neural network layers
void apply_cnn_layer(float* csi_features, int feature_length, float* cnn_output);
void apply_gru_layer(float* cnn_features, float* hidden_state);
void apply_fc_layer(float* hidden_state, float* class_scores);

// Activation functions
float relu(float x);
float sigmoid(float x);
float tanh_activation(float x);
void softmax(float* input, float* output, int length);

#endif // WIFI_SENSE_LSTM_H
