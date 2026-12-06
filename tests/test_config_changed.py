import sys
import unittest

from hartsim import U8, U16, F32
from hartsim.commands import handle_request
from hartsim.devices import CONFIG_CHANGED_MASK, DeviceVariable, HartDevice

PRIMARY = True
SECONDARY = False


def make_device(**kwargs) -> HartDevice:
    def variable(units: int) -> DeviceVariable:
        return DeviceVariable(
            U8(units), U8(units), F32(1.0),
            F32(sys.float_info.min), F32(sys.float_info.max),
            F32(100), F32(0), U8(0), U8(192))

    return HartDevice(
        device_variables={0: variable(12), 1: variable(32),
                          2: variable(57), 3: variable(242)},
        dynamic_variables={0: 0, 1: 1, 2: 2, 3: 3},
        **kwargs)


def status(reply: list[int]) -> int:
    return reply[1]


def assign(device: HartDevice, master: bool = PRIMARY) -> list[int]:
    return handle_request(device, 51, bytearray([1, 0, 2, 3]), master)


def reset(device: HartDevice, data: list[int], master: bool = PRIMARY) -> list[int]:
    return handle_request(device, 38, bytearray(data), master)


def counter_bytes(device: HartDevice) -> list[int]:
    value = device.config_change_counter.get_value()
    return [value >> 8, value & 0xFF]


class TestConfigurationChangedFlag(unittest.TestCase):
    def test_no_flag_before_any_change(self):
        device = make_device()
        self.assertEqual(status(handle_request(device, 3, [], PRIMARY)) & CONFIG_CHANGED_MASK, 0)
        self.assertEqual(status(handle_request(device, 3, [], SECONDARY)) & CONFIG_CHANGED_MASK, 0)

    def test_cmd51_sets_the_flag_for_both_masters_and_moves_the_counter(self):
        device = make_device()
        reply = assign(device, PRIMARY)
        self.assertEqual(reply[0], 0)
        self.assertTrue(status(reply) & CONFIG_CHANGED_MASK)
        self.assertEqual(device.config_change_counter.get_value(), 1)
        self.assertTrue(status(handle_request(device, 3, [], PRIMARY)) & CONFIG_CHANGED_MASK)
        self.assertTrue(status(handle_request(device, 3, [], SECONDARY)) & CONFIG_CHANGED_MASK)

    def test_every_cmd51_moves_the_counter(self):
        device = make_device()
        assign(device)
        assign(device, SECONDARY)
        self.assertEqual(device.config_change_counter.get_value(), 2)

    def test_counter_wraps_after_65535(self):
        device = make_device(config_change_counter=U16(0xFFFF))
        assign(device)
        self.assertEqual(device.config_change_counter.get_value(), 0)

    def test_cmd0_reports_the_new_counter(self):
        device = make_device()
        assign(device)
        reply = handle_request(device, 0, [])
        # HART 7 command 0: counter in data bytes 14-15 (reply bytes 16-17)
        self.assertEqual(reply[16:18], [0, 1])

    def test_other_status_bits_are_kept(self):
        device = make_device(device_status=U8(0x10))
        assign(device)
        self.assertEqual(status(handle_request(device, 3, [])), 0x10 | CONFIG_CHANGED_MASK)


class TestInvalidSelection(unittest.TestCase):
    def test_cmd51_rejects_a_selection_the_device_does_not_have(self):
        device = make_device()
        reply = handle_request(device, 51, bytearray([4, 1, 2, 3]))
        self.assertEqual(reply[0], 2)
        self.assertEqual(device.pv_selection.get_value(), 0)
        self.assertEqual(device.config_change_counter.get_value(), 0)
        self.assertFalse(device.config_changed_primary)
        self.assertEqual(handle_request(device, 3, [])[0], 0)


class TestCommand38(unittest.TestCase):
    def test_resets_only_the_flag_of_the_sender(self):
        device = make_device()
        assign(device)
        reply = reset(device, counter_bytes(device), PRIMARY)
        self.assertEqual(reply[0], 0)
        self.assertFalse(status(reply) & CONFIG_CHANGED_MASK)
        self.assertFalse(status(handle_request(device, 3, [], PRIMARY)) & CONFIG_CHANGED_MASK)
        self.assertTrue(status(handle_request(device, 3, [], SECONDARY)) & CONFIG_CHANGED_MASK)

    def test_secondary_master_resets_its_own_flag(self):
        device = make_device()
        assign(device)
        reset(device, counter_bytes(device), SECONDARY)
        self.assertTrue(device.config_changed_primary)
        self.assertFalse(device.config_changed_secondary)

    def test_reply_carries_the_counter(self):
        device = make_device()
        assign(device)
        assign(device)
        reply = reset(device, [0, 2])
        self.assertEqual(reply[2:], [0, 2])

    def test_counter_mismatch_keeps_the_flag(self):
        device = make_device()
        assign(device)
        reply = reset(device, [0, 7])
        self.assertEqual(reply[0], 9)
        self.assertEqual(len(reply), 2)
        self.assertTrue(device.config_changed_primary)

    def test_no_data_from_an_older_master_resets_the_flag(self):
        device = make_device()
        assign(device)
        reply = reset(device, [])
        self.assertEqual(reply[0], 0)
        self.assertEqual(reply[2:], [0, 1])
        self.assertFalse(device.config_changed_primary)

    def test_one_data_byte_is_too_few(self):
        device = make_device()
        assign(device)
        reply = reset(device, [0])
        self.assertEqual(reply[0], 5)
        self.assertTrue(device.config_changed_primary)

    def test_hart5_device_returns_no_counter(self):
        device = make_device(universal_revision=U8(5))
        assign(device)
        reply = reset(device, [])
        self.assertEqual(reply[0], 0)
        self.assertEqual(len(reply), 2)
        self.assertFalse(device.config_changed_primary)

    def test_device_without_cmd38_answers_command_not_implemented(self):
        device = make_device(supports_cmd38=False)
        assign(device)
        reply = reset(device, counter_bytes(device))
        self.assertEqual(reply[0], 64)
        self.assertTrue(device.config_changed_primary)


class TestDevicesDoNotShareState(unittest.TestCase):
    def test_counter_of_one_device_does_not_move_another(self):
        first, second = make_device(), make_device()
        assign(first)
        self.assertEqual(second.config_change_counter.get_value(), 0)
        self.assertFalse(second.config_changed_primary)

    def test_assignment_of_one_device_does_not_change_another(self):
        first, second = make_device(), make_device()
        assign(first)
        self.assertEqual(first.pv_selection.get_value(), 1)
        self.assertEqual(second.pv_selection.get_value(), 0)


if __name__ == "__main__":
    unittest.main()
