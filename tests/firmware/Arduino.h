// Host-only Arduino shim for protocol/pulse-count regression checks.
#pragma once
#include <algorithm>
#include <deque>
#include <sstream>
#include <string>
using byte = unsigned char;
using std::min;
const int HIGH=1, LOW=0, OUTPUT=1;
extern unsigned long fakeUs, fallingEdges;
inline unsigned long micros() { return fakeUs; }
inline unsigned long millis() { return fakeUs / 1000; }
inline void delayMicroseconds(unsigned long n) { fakeUs += n; }
inline void pinMode(byte, int) {}
inline void digitalWrite(byte pin, int level) { if (pin==5 && level==LOW) fallingEdges++; }
struct FakeSerial {
  std::deque<char> input;
  std::ostringstream output;
  void begin(int) {}
  int available() { return input.size(); }
  char read() { char c=input.front(); input.pop_front(); return c; }
  template<class T> void print(T t) { output << t; }
  template<class T> void println(T t) { output << t << '\n'; }
  void feed(const std::string &s) { for(char c:s) input.push_back(c); }
};
extern FakeSerial Serial;
