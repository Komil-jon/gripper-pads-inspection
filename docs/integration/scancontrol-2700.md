# Can the scanCONTROL 2700/100 be controlled through code?

**Yes.** The model-specific Micro-Epsilon manual describes a sensor-specific DLL
with descriptions and C++ examples in the supplied `Development/SDK` directory;
it also says the library can be used from C, Delphi and other languages (section
6.2, printed page 42). The original 2700 brochure identifies the communication
library as `LLT.dll` and describes direct software integration and calibrated
profile output. This supports implementing a controller and data receiver for
this model, rather than relying only on the graphical software.

Primary sources, checked on 13 November 2026:

- [scanCONTROL 2700/2710/2750 operating manual](https://www.micro-epsilon.pl/download/man--scancontrol-2700--en.pdf), sections 5.2.2–5.2.4 and 6.2.
- [Original scanCONTROL 2700 brochure](https://www.micro-epsilon.pl/download/dat--scanCONTROL-2700--en.pdf), software integration section.
- [Current Micro-Epsilon SDK/software download page](https://www.micro-epsilon.de/2d-3d-messtechnik/laser-profil-scanner/software/download/), lists Windows SDK (including Python) and Linux SDK. Listing a current SDK does **not** establish legacy 2700 compatibility.

## What must be checked on this physical unit

The manual distinguishes FireWire (IEEE1394) and Ethernet variants/options. Its
FireWire section describes driver installation; the Ethernet section describes
network setup and the appropriate cable. Identify the actual connector, option
label, serial number and existing working lab computer/software. Do not assume
a generic USB connection or that a newer SDK supports the installed firmware.
The current source research does not establish native macOS support for this
legacy scanner. Start on the lab host where the manufacturer's demo works; a
Windows acquisition service can later expose a documented interface to the Mac.

Use the sensor-matched SDK/driver and its working example before implementing
Python bindings. A Windows DLL must match the process architecture and actual
export signatures/calling convention. A small C/C++ receiver or Python wrapper
is practical once those are known; inventing ctypes signatures or register
constants is not a usable driver.

The manual also describes optional triggering/encoder functions and RS422
interfaces. Confirm this unit's fitted options and signal requirements before
designing a trigger/encoder connection. The Arduino's TTL pins must not simply
be treated as RS422 interfaces. This repository does not change scanner wiring.

## Division of control

| Component | Code should command | Code should receive |
| --- | --- | --- |
| Arduino + TB6600 | Bounded travel, pulse rate, ramp and stop | ACK, completion pulse count or fault |
| scanCONTROL | Measurement settings and acquisition start/stop/trigger as supported by its SDK | Calibrated profile samples, validity and timing/counter information |
| Laptop coordinator | Capture → plan → position → acquire while moving → save | Both motion status and scanner data |

The laser does not move the conveyor. A slower scan means commanding the
**conveyor's** mm/s while selecting and verifying suitable scanner exposure and
profile rate. A profile is a line of transverse X/Z points; the conveyor sweep
creates the longitudinal dimension of a surface scan.

For a measured profile rate `f` and steady belt speed `v`, nominal along-belt
sample spacing is `v/f`. At 5 mm/s and 100 Hz that is 0.05 mm per profile. The
100 Hz is the owner's meeting report and an initial configuration assumption,
not an independently measured rate for this unit. Sampling pitch does not equal
height accuracy, defect resolution or belt-position repeatability.

The scanner backend remains pending in the code. The simulated exporter is an
explicit development substitute and never presents its profiles as sensor data.
