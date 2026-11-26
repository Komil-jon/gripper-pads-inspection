// Arduino Uno / common-anode TB6600: D5=PUL-, D6=DIR-; PUL+/DIR+=5V.
// ENA is intentionally untouched. Upload separately; this never runs at boot.
// MOVE id n rate accel  -> n pulses forward (+s, DIR high)
// BACK id n rate accel  -> n pulses in reverse (DIR low); Studio uses it only to back a
//                          pad off after it passed the stop line, then re-approaches forward.
// CAPS                  -> "CAPS REVERSE" (firmware supports BACK)
// Software pulse timing is a prototype, not precision/encoder motion control.
#include <Arduino.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const byte STEP_PIN = 5, DIR_PIN = 6;
const unsigned long WATCHDOG_MS = 1500;
bool moving = false, overflowed = false;
unsigned long total = 0, emitted = 0, maxRate = 0, acceleration = 0;
unsigned long lastPulse = 0, lastHeartbeat = 0, intervalUs = 0;
char commandId[9] = "0", lastId[9] = "0", buffer[80];
byte used = 0;

void report(const char *kind) {
  Serial.print(kind); Serial.print(' '); Serial.print(commandId);
  Serial.print(' '); Serial.println(emitted);
}

void stopMotion(const char *reason) {
  moving = false;
  digitalWrite(STEP_PIN, HIGH);
  report(reason);
}

void nextInterval() {
  unsigned long toEdge = min(emitted + 1, total - emitted);
  float rate = min((float)maxRate, sqrtf(2.0f * acceleration * toEdge));
  intervalUs = (unsigned long)ceilf(1000000.0f / rate);
}

void command(char *line) {
  if (!strcmp(line, "STOP")) { stopMotion("STOPPED"); return; }
  if (!strcmp(line, "PING")) { lastHeartbeat = millis(); return; }
  if (!strcmp(line, "HELLO")) {
    Serial.println(moving ? "STATION 1 BUSY" : "STATION 1 IDLE"); return;
  }
  if (!strcmp(line, "CAPS")) { Serial.println("CAPS REVERSE"); return; }
  char id[9], extra;
  unsigned long n, rate, ramp;
  bool reverse = !strncmp(line, "BACK ", 5);
  int fields = sscanf(line + 5, "%8s %lu %lu %lu %c", id, &n, &rate, &ramp, &extra);
  bool validId = (reverse || !strncmp(line, "MOVE ", 5)) && fields == 4;
  if (validId) for (byte i = 0; id[i]; i++) {
    if (!((id[i] >= '0' && id[i] <= '9') || (id[i] >= 'a' && id[i] <= 'z'))) validId = false;
  }
  if (!validId || n < 1 || n > 1000000UL || rate < 1 || rate > 2000 || ramp < 1 || ramp > 20000) {
    if (moving) stopMotion("FAULT");
    Serial.println("ERROR invalid_command"); return;
  }
  if (moving) { Serial.println("ERROR busy"); return; }
  if (!strcmp(id, lastId)) { Serial.println("ERROR duplicate_id"); return; }
  strcpy(commandId, id); strcpy(lastId, id);
  digitalWrite(DIR_PIN, reverse ? LOW : HIGH);
  delayMicroseconds(50);  // TB6600 needs >= 5 us direction setup before the first pulse
  total = n; emitted = 0; maxRate = rate; acceleration = ramp;
  lastHeartbeat = millis(); lastPulse = micros();
  nextInterval(); moving = true;
  Serial.print("ACK "); Serial.println(commandId);
}

void setup() {
  digitalWrite(STEP_PIN, HIGH); pinMode(STEP_PIN, OUTPUT);
  digitalWrite(DIR_PIN, HIGH); pinMode(DIR_PIN, OUTPUT); // verify +s with an unloaded short move
  Serial.begin(115200);
  Serial.println("BOOT STATION 1");
}

void loop() {
  // Bounded parsing keeps pulse generation and STOP responsive.
  for (byte i = 0; i < 16 && Serial.available(); i++) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      buffer[used] = 0;
      if (overflowed) { if (moving) stopMotion("FAULT"); Serial.println("ERROR overflow"); }
      else if (used) command(buffer);
      used = 0; overflowed = false;
    } else if (used < sizeof(buffer) - 1 && !overflowed) buffer[used++] = c;
    else overflowed = true;
  }
  if (!moving) return;
  if ((unsigned long)(millis() - lastHeartbeat) > WATCHDOG_MS) { stopMotion("FAULT"); return; }
  unsigned long now = micros();
  if ((unsigned long)(now - lastPulse) >= intervalUs) {
    lastPulse = now; // never emit a catch-up burst after serial/CPU delay
    digitalWrite(STEP_PIN, LOW); delayMicroseconds(30); digitalWrite(STEP_PIN, HIGH);
    emitted++;
    if (emitted == total) stopMotion("DONE");
    else nextInterval();
  }
}
