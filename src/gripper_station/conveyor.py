"""Versioned serial transport for firmware/conveyor/conveyor.ino only."""

import math
import threading
import time
import uuid


class SerialConveyor:
    simulated = False

    def __init__(self, port, boot_timeout_s=6, serial_factory=None):
        if serial_factory is None:
            import serial  # optional; planning and simulation do not need pyserial
            serial_factory = serial.Serial
        self.link = self._open(serial_factory, port)
        self._input = b""
        self._write_lock = threading.Lock()
        try:
            deadline = time.monotonic() + boot_timeout_s
            next_hello = 0
            while time.monotonic() < deadline:
                if time.monotonic() >= next_hello:
                    self._send("HELLO")
                    next_hello = time.monotonic() + .3
                response = self._read()
                if response == "STATION 1 IDLE":
                    break
                if response.startswith("STATION 1 BUSY"):
                    raise RuntimeError("Conveyor already busy; inspect and stop it before reconnecting")
            else:
                raise RuntimeError("No STATION 1 handshake; upload the bounded-move firmware first")
            # Reverse support: firmware that knows BACK answers CAPS; older firmware
            # answers "ERROR invalid_command" and stays forward-only.
            self.can_reverse = False
            self._send("CAPS")
            caps_deadline = time.monotonic() + .6
            while time.monotonic() < caps_deadline:
                response = self._read()
                if response == "CAPS REVERSE":
                    self.can_reverse = True
                    break
                if response.startswith("ERROR"):
                    break
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _open(serial_factory, port, attempts=4, wait_s=.8):
        """Open the port, retrying the transient macOS USB-serial errors.

        CH340 (and some FTDI) adapters on macOS intermittently refuse the first
        open/configure with errno 22 "Invalid argument" or 16 "Resource busy",
        typically just after plugging in or after a previous connection closed.
        """
        last = None
        for attempt in range(attempts):
            try:
                return serial_factory(port, baudrate=115200, timeout=.05, write_timeout=1)
            except Exception as error:  # serial.SerialException wraps the OSError
                text = str(error)
                if not any(code in text for code in ("22", "Invalid argument", "16", "busy")):
                    raise
                last = error
                time.sleep(wait_s * (attempt + 1))
        raise RuntimeError(f"Could not open {port} after {attempts} tries ({last}). Unplug the Arduino USB cable, "
                           "wait 3 s, plug it back in, and make sure the Arduino IDE serial monitor is closed.") from last

    def _send(self, message):
        with self._write_lock:
            self.link.write((message + "\n").encode("ascii"))

    def _read(self):
        if b"\n" not in self._input:
            self._input += self.link.readline()
        if len(self._input) > 512:
            raise RuntimeError("Oversized conveyor protocol response")
        if b"\n" not in self._input:
            return ""
        line, self._input = self._input.split(b"\n", 1)
        return line.decode("ascii", errors="replace").strip()

    def move(self, spec, stop_event=None, on_progress=None):
        count, rate, accel = (spec[k] for k in ("pulses", "rate_pulses_s", "acceleration_pulses_s2"))
        reverse = spec.get("direction") == "reverse"
        if reverse and not getattr(self, "can_reverse", False):
            raise RuntimeError("This Arduino firmware cannot reverse; upload firmware/conveyor/conveyor.ino again")
        if any(type(x) is not int for x in (count, rate, accel)):
            raise ValueError("Pulse command values must be integers")
        if not 1 <= count <= 1000000 or not 1 <= rate <= 2000 or not 1 <= accel <= 20000:
            raise ValueError("Pulse command exceeds firmware limits")
        command_id = uuid.uuid4().hex[:8]
        peak = min(rate, math.sqrt(count * accel))
        # Generous bound for the initial low-rate prototype, still finite.
        started = time.monotonic()
        ideal_duration = count / peak + peak / accel
        deadline = started + 2 * ideal_duration + 5
        acknowledged = False
        # Stale replies (PING answers, an earlier status line) must not delay this ACK.
        self._input = b""
        try:
            self.link.reset_input_buffer()
        except Exception:
            pass
        ack_deadline = time.monotonic() + 3
        next_ping = time.monotonic() + .2
        try:
            if stop_event is not None and stop_event.is_set():
                raise RuntimeError("Move was cancelled before it started")
            self._send(f"{'BACK' if reverse else 'MOVE'} {command_id} {count} {rate} {accel}")
            while time.monotonic() < deadline:
                now = time.monotonic()
                if stop_event is not None and stop_event.is_set():
                    raise RuntimeError("Move stopped by the operator; belt position is unknown")
                if on_progress:
                    on_progress(min(.95, (now - started) / ideal_duration))
                if not acknowledged and now >= ack_deadline:
                    raise TimeoutError("Conveyor did not acknowledge the move within 3 s; check the USB cable")
                if now >= next_ping:
                    self._send("PING")
                    next_ping = now + .2
                line = self._read()
                if line == f"ACK {command_id}":
                    acknowledged = True
                elif line.startswith(f"DONE {command_id} "):
                    if not acknowledged or line != f"DONE {command_id} {count}":
                        raise RuntimeError("Move completion did not match acknowledged pulse count")
                    if on_progress:
                        on_progress(1)
                    return {"command_id": command_id, "pulses_emitted": count,
                            "position_feedback": "unavailable"}
                elif line.startswith(("ERROR", "FAULT", "STOPPED")):
                    raise RuntimeError(f"Conveyor aborted: {line}")
                elif line.startswith("BOOT "):
                    raise RuntimeError("Conveyor rebooted during motion; position is unknown")
                elif line.startswith("STATION ") and line != "STATION 1 IDLE":
                    raise RuntimeError(f"Conveyor reset or changed state: {line}")
            raise TimeoutError("Conveyor completion timed out; command will not be retried")
        except BaseException:
            try:
                self.stop()
            except Exception:
                pass  # preserve the fault; the firmware watchdog also stops pulses
            raise

    def stop(self):
        self._send("STOP")

    def close(self):
        self.link.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.stop()
        finally:
            self.close()
