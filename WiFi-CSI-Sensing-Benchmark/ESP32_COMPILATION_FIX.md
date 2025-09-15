# ESP32 Compilation Fix Guide

## Error: `{build.partitions}.csv: No such file or directory`

This error occurs when the Arduino IDE can't properly expand partition table variables. Here are the solutions:

### **Solution 1: Correct Board Selection (RECOMMENDED)**

**In Arduino IDE:**
1. Go to `Tools > Board > ESP32 Arduino`
2. Select **"ESP32C6 Dev Module"** (not generic ESP32)
3. Set these options:
   - **Flash Size**: 4MB (or 8MB if available)
   - **Partition Scheme**: "Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)"
   - **Upload Speed**: 921600
   - **CPU Frequency**: 160MHz

### **Solution 2: Fix Partition Table Manually**

If Solution 1 doesn't work, create a custom partition table:

1. Create file `wifi_sense_esp32/partitions.csv`:
```csv
# Name,   Type, SubType, Offset,  Size, Flags
nvs,      data, nvs,     0x9000,  0x5000,
otadata,  data, ota,     0xe000,  0x2000,
app0,     app,  ota_0,   0x10000, 0x140000,
app1,     app,  ota_1,   0x150000,0x140000,
spiffs,   data, spiffs,  0x290000,0x160000,
```

2. Add this line to your sketch (after includes):
```cpp
#pragma once
```

### **Solution 3: Use ESP32-S3 Alternative**

If ESP32-C6 continues to have issues:
1. Select **"ESP32S3 Dev Module"** instead
2. Use same partition settings as above

### **Solution 4: Arduino IDE Reset**

If all else fails:
1. Close Arduino IDE
2. Delete preferences: `~/Library/Arduino15/preferences.txt`
3. Restart Arduino IDE
4. Re-install ESP32 boards (v3.2.1 or v2.0.17)

### **Solution 5: Use Arduino CLI (Alternative)**

Install Arduino CLI and compile directly:
```bash
arduino-cli core install esp32:esp32@3.2.1
arduino-cli compile --fqbn esp32:esp32:esp32c6 wifi_sense_esp32/
```

### **Verification Steps:**

After applying any solution:
1. Check compilation output for "Partition table" messages
2. Verify no `{build.partitions}` literal text appears
3. Upload should complete successfully

### **Quick Test:**

Try compiling a simple blink sketch first to verify board configuration is working.

---

**Most Common Cause**: Wrong board selection. ESP32-C6 is newer and requires specific board selection, not generic ESP32. 