// Simple ESP32-C6 Serial Test
void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("ESP32-C6 Serial Test Starting...");
  Serial.println("If you see this, serial communication is working!");
}

void loop() {
  static int counter = 0;
  Serial.print("Test message #");
  Serial.println(counter++);
  delay(2000);
} 