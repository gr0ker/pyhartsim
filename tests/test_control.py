import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from hartsim.config import Configuration
from hartsim.control import ControlInput, execute, main, send_request
from hartsim.devices import CONFIG_CHANGED_MASK
from hartsim.framingutils import FrameType, HartFrame
from hartsim.simulator import Simulator
from hartsim.stand import create_devices


def primary_request(command: int, address: int = 0) -> HartFrame:
    return HartFrame(FrameType.STX, command, False, address, 0, True, False, bytearray())


class TestSecondMaster(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())
        self.device = self.simulator.by_polling_address(0)

    def test_assign_does_what_cmd51_from_the_other_master_does(self):
        answer = execute(self.simulator, 'assign 0 0 1 2 3')
        self.assertIn('PV..QV 0 1 2 3', answer)
        self.assertEqual(self.device.pv_selection.get_value(), 0)
        self.assertEqual(self.device.config_change_counter.get_value(), 1)
        # the primary master (the app) sees the flag in its next reply
        reply, _ = self.simulator.reply(primary_request(3))
        self.assertTrue(reply.data[1] & CONFIG_CHANGED_MASK)

    def test_send_cmd38_resets_only_the_second_masters_flag(self):
        execute(self.simulator, 'assign 0 0 1 2 3')
        answer = execute(self.simulator, 'send 0 38 0 1')
        self.assertIn('SEC no', answer)
        self.assertIn('PRI yes', answer)

    def test_send_prints_the_reply_bytes(self):
        answer = execute(self.simulator, 'send 0 50')
        self.assertIn('cmd 50 from the secondary master: 00 00 03 00 00 00', answer)

    def test_send_reports_an_error_response_code(self):
        answer = execute(self.simulator, 'send 0 38 0 9')
        self.assertTrue(answer.startswith('error: '))
        self.assertIn('response code 9', answer)

    def test_hex_numbers_are_accepted(self):
        answer = execute(self.simulator, 'send 0x00 0x32')
        self.assertIn('cmd 50', answer)


class TestFaults(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())
        self.device = self.simulator.by_polling_address(1)

    def test_silent_and_answer(self):
        self.assertIn('silent', execute(self.simulator, 'silent 1'))
        self.assertTrue(self.device.is_silent)
        self.assertIn('answers', execute(self.simulator, 'answer 1'))
        self.assertFalse(self.device.is_silent)

    def test_cut_and_off(self):
        self.assertIn('cmd 3 to 11 bytes', execute(self.simulator, 'cut 1 3 11'))
        self.assertEqual(self.device.reply_lengths, {3: 11})
        self.assertIn('cut none', execute(self.simulator, 'cut 1 3 off'))
        self.assertEqual(self.device.reply_lengths, {})

    def test_status_lists_every_device(self):
        lines = execute(self.simulator, 'status').splitlines()
        self.assertEqual(len(lines), len(self.simulator.devices))
        self.assertTrue(lines[0].startswith('#0 0x9972 HART 7'))


class TestControlErrors(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())

    def test_an_unexpected_failure_is_answered_not_raised(self):
        # command 31 without its extended command number
        answer = execute(self.simulator, 'send 0 31')
        self.assertTrue(answer.startswith('error: '))
        self.assertIn('StopIteration', answer)

    def test_assign_of_a_missing_slot_is_refused(self):
        answer = execute(self.simulator, 'assign 0 244 1 2 3')
        self.assertIn('response code 2', answer)
        reply, _ = self.simulator.reply(primary_request(3))
        self.assertEqual(reply.data[0], 0)

    def test_errors(self):
        for line, expected in [
                ('', 'empty command'),
                ('reboot 0', 'unknown command'),
                ('silent 9', 'no device at polling address 9'),
                ('silent x', 'not a number'),
                ('cut 0 3 300', 'out of 0..255'),
                ('assign 0 1 2', 'usage: assign'),
                ('send 0', 'usage: send')]:
            answer = execute(self.simulator, line)
            self.assertTrue(answer.startswith('error: '), line)
            self.assertIn(expected, answer, line)


class TestControlInput(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.simulator = Simulator(create_devices())

    def tearDown(self):
        self.temp.cleanup()

    def test_request_file_is_answered_and_removed(self):
        control = ControlInput(self.directory)
        (self.directory / '1.cmd').write_text('silent 0\nanswer 0\n', encoding='utf-8')
        done = control.process(self.simulator)
        self.assertEqual([line for line, _ in done], ['silent 0', 'answer 0'])
        self.assertFalse((self.directory / '1.cmd').exists())
        answer = (self.directory / '1.out').read_text(encoding='utf-8')
        self.assertEqual(len(answer.splitlines()), 2)

    def test_requests_left_from_a_previous_run_are_dropped(self):
        (self.directory / 'old.cmd').write_text('silent 0\n', encoding='utf-8')
        control = ControlInput(self.directory)
        self.assertEqual(control.process(self.simulator), [])
        self.assertFalse(self.simulator.by_polling_address(0).is_silent)

    def test_client_round_trip(self):
        control = ControlInput(self.directory)
        stop = threading.Event()

        def simulator_loop():
            while not stop.is_set():
                control.process(self.simulator)
                time.sleep(0.01)

        thread = threading.Thread(target=simulator_loop)
        thread.start()
        try:
            answer = send_request(self.directory, 'silent 2', timeout=5)
        finally:
            stop.set()
            thread.join()
        self.assertIn('#2', answer)
        self.assertTrue(self.simulator.by_polling_address(2).is_silent)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_client_without_simulator_times_out_and_cleans_up(self):
        with self.assertRaises(TimeoutError):
            send_request(self.directory, 'status', timeout=0.1)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_cli_exit_code_without_simulator(self):
        with mock.patch.dict(os.environ, {'HARTSIM_CONTROL_DIR': str(self.directory)}), \
                mock.patch('sys.stderr'):
            self.assertEqual(main(['--timeout', '0.1', 'status']), 2)


class TestControlDirectory(unittest.TestCase):
    def test_one_directory_per_port(self):
        with mock.patch.dict(os.environ, {}, clear=False) as env:
            env.pop('HARTSIM_CONTROL_DIR', None)
            com = Configuration(port='COM2').control_dir
            tty = Configuration(port='/dev/ttyV0').control_dir
        self.assertEqual(com.name, 'hartsim-control-COM2')
        self.assertEqual(tty.name, 'hartsim-control-dev-ttyV0')

    def test_environment_override(self):
        with mock.patch.dict(os.environ, {'HARTSIM_CONTROL_DIR': 'C:/x/ctl'}):
            self.assertEqual(Configuration(port='COM2').control_dir, Path('C:/x/ctl'))


if __name__ == "__main__":
    unittest.main()
