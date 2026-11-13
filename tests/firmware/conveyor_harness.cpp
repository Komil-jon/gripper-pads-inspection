#include "Arduino.h"
#include <cassert>
#include <iostream>
unsigned long fakeUs=0, fallingEdges=0;
FakeSerial Serial;
#include "../../firmware/conveyor/conveyor.ino"

void send(const std::string &s) {
  Serial.feed(s + "\n");
  while(Serial.available()) loop();
}
void advance(unsigned long duration, bool heartbeat=true) {
  unsigned long until=fakeUs+duration, nextBeat=fakeUs+200000;
  while(fakeUs<until) {
    fakeUs+=100;
    if(heartbeat && fakeUs>=nextBeat) { send("PING"); nextBeat=fakeUs+200000; }
    loop();
  }
}
int main() {
  setup();
  assert(!moving && fallingEdges==0);
  send("HELLO");
  assert(Serial.output.str().find("STATION 1 IDLE")!=std::string::npos);
  send("MOVE abc12345 400 80 400");
  assert(moving);
  advance(6000000);
  assert(!moving && emitted==400 && fallingEdges==400);
  assert(Serial.output.str().find("DONE abc12345 400")!=std::string::npos);
  send("MOVE abc12345 400 80 400");
  assert(!moving); // duplicate command cannot run again
  send("MOVE abc12346 10000 200 400");
  advance(1700000, false);
  assert(!moving && emitted<10000); // loss of heartbeat stops pulses
  unsigned long before=fallingEdges;
  advance(1000000, false);
  assert(fallingEdges==before);
  send("MOVE abc12347 1000 200 400");
  advance(100000);
  send("STOP");
  assert(!moving && emitted<1000);
  send("MOVE abc12348 0 200 400"); assert(!moving);
  send("MOVE abc12349 10 200 400 extra"); assert(!moving);
  send("MOVE abc12350 10 200 400"); assert(moving);
  send(std::string(100, 'x')); assert(!moving); // overflow also aborts
  std::cout << "Firmware host checks passed\n";
}
