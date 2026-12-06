"""The serial loop of python -m hartsim.hartsim, with a scripted fake port."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hartsim import hartsim
from hartsim.devices import CONFIG_CHANGED_MASK
from hartsim.framingutils import FrameType, HartFrame, HartFrameBuilder

IDLE = 'idle'


class EndOfScript(Exception):
    pass


class FakePort:
    """Plays a script: bytes arrive from the master, callables run while the
    line is quiet (a control client), IDLE is a quiet poll."""

    def __init__(self, script):
        self.script = list(script)
        self.pending = b''
        self.written = []
        self.dtr = False

    @property
    def in_waiting(self):
        if self.pending:
            return len(self.pending)
        if not self.script:
            raise EndOfScript
        step = self.script.pop(0)
        if isinstance(step, bytes):
            self.pending = step
            return len(step)
        if callable(step):
            step()
        return 0

    def read_all(self):
        data, self.pending = self.pending, b''
        return data

    def write(self, data):
        self.written.append(bytes(data))

    def flush(self):
        pass


def frame(command: int, address: int = 0) -> bytes:
    request = HartFrame(FrameType.STX, command, False, address, 0, True, False, bytearray())
    return bytes([0xFF] * 5) + bytes(request.serialize())


def parse(wire: bytes) -> HartFrame:
    builder = HartFrameBuilder()
    assert builder.collect(iter(wire))
    return builder.dequeue()


class TestMainLoop(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.control_dir = Path(self.temp.name)
        self.count = 0

    def tearDown(self):
        self.temp.cleanup()

    def control(self, line: str):
        def drop():
            self.count += 1
            (self.control_dir / f'{self.count}.cmd').write_text(line + '\n', encoding='utf-8')
        return drop

    def run_loop(self, script) -> FakePort:
        port = FakePort(script)
        with mock.patch.dict(os.environ, {'HARTSIM_CONTROL_DIR': str(self.control_dir)}), \
                mock.patch.object(hartsim.serial, 'Serial', return_value=port), \
                mock.patch.object(hartsim, 'CONTROL_PERIOD_S', 0), \
                mock.patch('builtins.print'):
            with self.assertRaises(EndOfScript):
                hartsim.main()
        return port

    def test_second_master_silence_and_cut_reply_on_the_line(self):
        port = self.run_loop([
            IDLE,
            self.control('assign 0 0 1 2 3'), IDLE,
            frame(3),                                   # reply 1: flag set
            self.control('silent 0'), IDLE,
            frame(0),                                   # no reply
            frame(0, address=1),                        # reply 2: neighbour answers
            self.control('answer 0'), IDLE,
            self.control('cut 0 3 13'), IDLE,
            frame(3),                                   # reply 3: cut
        ])
        self.assertEqual(len(port.written), 3)
        replies = [parse(w) for w in port.written]

        self.assertEqual(replies[0].command_number, 3)
        self.assertTrue(replies[0].data[1] & CONFIG_CHANGED_MASK)
        self.assertEqual(replies[0].data[6], 12)  # PV is pressure (kPa) now

        self.assertEqual(replies[1].short_address, 1)

        cut = replies[2]
        self.assertTrue(cut.is_valid())
        self.assertEqual(len(cut.data), 13)
        self.assertEqual(port.written[2][3 + 3], 13)  # byte count after FF FF FF, delimiter, address, command
        answers = sorted(self.control_dir.glob('*.out'))
        self.assertEqual(len(answers), 4)


if __name__ == "__main__":
    unittest.main()
