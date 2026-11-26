import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gripper_station import conveyor  # noqa: E402


class FlakyPort:
    """Fails the first `failures` opens like a CH340 on macOS, then answers the handshake."""
    opens = 0
    failures = 2

    def __init__(self, *args, **kwargs):
        type(self).opens += 1
        if type(self).opens <= self.failures:
            raise OSError("Could not configure port: (22, 'Invalid argument')")
        self.lines = [b"STATION 1 IDLE\n"]

    def write(self, data):
        pass

    def readline(self):
        return self.lines.pop() if self.lines else b""

    def close(self):
        pass


class SerialOpenTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(conveyor.time, "sleep", lambda s: None)
        patcher.start()
        self.addCleanup(patcher.stop)
        FlakyPort.opens = 0

    def test_transient_invalid_argument_is_retried(self):
        link = conveyor.SerialConveyor("/dev/cu.usbserial-test", serial_factory=FlakyPort)
        self.assertEqual(FlakyPort.opens, 3)
        link.close()

    def test_gives_a_clear_message_after_repeated_failures(self):
        FlakyPort.failures = 99
        self.addCleanup(setattr, FlakyPort, "failures", 2)
        with self.assertRaisesRegex(RuntimeError, "Unplug the Arduino"):
            conveyor.SerialConveyor("/dev/cu.usbserial-test", serial_factory=FlakyPort)

    def test_other_errors_are_not_retried(self):
        def missing(*args, **kwargs):
            raise OSError("No such file or directory")
        with self.assertRaises(OSError):
            conveyor.SerialConveyor("/dev/cu.usbserial-test", serial_factory=missing)


if __name__ == "__main__":
    unittest.main()
