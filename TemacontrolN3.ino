#include <SPI.h>
#include "max6675.h"

// ===========================================
// ============ CALIBRATION MACROS ===========
// ===========================================

// === FINAL APPROX CALIBRATION (SMOOTHED) ===

// TEMP1 calibration
#define TC1_OFFSET    -0.91
#define TC1_GAIN      1

// TEMP2 calibration
#define TC2_OFFSET    0
#define TC2_GAIN      1

// TEMP3 calibration
#define TC3_OFFSET    -2
#define TC3_GAIN      1


// Apply calibration formula
#define APPLY_CALIBRATION(raw, offset, gain)  ( ((raw) + (offset)) * (gain) )

// ===========================================
// ==== MAX6675 SHARED LINES (SCK + SO) ======
// ===========================================

#define MAX_SCK   13
#define MAX_SO    12

// === individual CS pins ===
#define MAX1_CS   7
#define MAX2_CS   8
#define MAX3_CS   9

// ===== Button =====
#define BUTTON_PIN1 4
#define BUTTON_PIN2 3

MAX6675 thermo1(MAX_SCK, MAX1_CS, MAX_SO);
MAX6675 thermo2(MAX_SCK, MAX2_CS, MAX_SO);
MAX6675 thermo3(MAX_SCK, MAX3_CS, MAX_SO);

void setup() {
  Serial.begin(9600);
  pinMode(BUTTON_PIN1, INPUT_PULLUP);
  pinMode(BUTTON_PIN2, INPUT_PULLUP);

  delay(500);
  Serial.println("Time(ms),Temp1(C),Temp2(C),Temp3(C),Button");
}

void loop() {
  unsigned long t = millis();

  // Read RAW temperatures
  double raw1 = thermo1.readCelsius();
  double raw2 = thermo2.readCelsius();
  double raw3 = thermo3.readCelsius();

  // Apply calibration
  double temp1 = APPLY_CALIBRATION(raw1, TC1_OFFSET, TC1_GAIN);
  double temp2 = APPLY_CALIBRATION(raw2, TC2_OFFSET, TC2_GAIN);
  double temp3 = APPLY_CALIBRATION(raw3, TC3_OFFSET, TC3_GAIN);

  int buttonState1 = (digitalRead(BUTTON_PIN1) == LOW) ? 1 : 0;
  int buttonState2 = (digitalRead(BUTTON_PIN2) == LOW) ? 1 : 0;

  Serial.print(t);
  Serial.print(",");
  Serial.print(temp1);
  Serial.print(",");
  Serial.print(temp2);
  Serial.print(",");
  Serial.print(temp3);
  Serial.print(",");
  Serial.print(buttonState1);
  Serial.print(",");
  Serial.println(buttonState2);

  delay(250);
}




