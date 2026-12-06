import unittest

from hartsim.devices import CONFIG_CHANGED_MASK
from hartsim.framingutils import FrameType, HartFrame, HartFrameBuilder
from hartsim.simulator import Simulator
from hartsim.stand import create_devices


def request(command: int, address: int = 0, data: bytes = b'',
            primary: bool = True, long_address: int | None = None) -> HartFrame:
    if long_address is None:
        return HartFrame(FrameType.STX, command, False, address, 0, primary, False, bytearray(data))
    return HartFrame(FrameType.STX, command, True, 0, long_address, primary, False, bytearray(data))


def on_the_line(frame: HartFrame) -> HartFrame:
    """What a master reads: the serialized frame parsed back."""
    builder = HartFrameBuilder()
    wire = bytearray([0xFF] * 5) + frame.serialize()
    assert builder.collect(iter(wire))
    return builder.dequeue()


class TestRouting(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())

    def test_short_address(self):
        reply, _ = self.simulator.reply(request(0, address=1))
        self.assertEqual(reply.short_address, 1)
        self.assertEqual(reply.type, FrameType.ACK)

    def test_long_address(self):
        device = self.simulator.by_polling_address(2)
        reply, _ = self.simulator.reply(request(0, long_address=device.long_address))
        self.assertEqual(reply.long_address, device.long_address)

    def test_unknown_address_gets_no_reply(self):
        reply, why = self.simulator.reply(request(0, address=17))
        self.assertIsNone(reply)
        self.assertIn('17', why)

    def test_reply_goes_to_the_master_that_asked(self):
        reply, _ = self.simulator.reply(request(0, primary=False))
        self.assertFalse(reply.is_primary_master)

    def test_status_bit_follows_the_requesting_master(self):
        device = self.simulator.by_polling_address(0)
        self.simulator.reply(request(51, data=bytes([1, 0, 2, 3]), primary=False))
        device.reset_config_changed(is_primary_master=True)
        primary, _ = self.simulator.reply(request(3, primary=True))
        secondary, _ = self.simulator.reply(request(3, primary=False))
        self.assertFalse(primary.data[1] & CONFIG_CHANGED_MASK)
        self.assertTrue(secondary.data[1] & CONFIG_CHANGED_MASK)


class TestSilentDevice(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())
        self.device = self.simulator.by_polling_address(0)

    def test_silent_device_does_not_answer(self):
        self.device.is_silent = True
        reply, why = self.simulator.reply(request(0))
        self.assertIsNone(reply)
        self.assertIn('silent', why)

    def test_silent_device_does_not_execute_the_request(self):
        self.device.is_silent = True
        self.simulator.reply(request(51, data=bytes([1, 0, 2, 3])))
        self.assertEqual(self.device.config_change_counter.get_value(), 0)

    def test_device_answers_again(self):
        self.device.is_silent = True
        self.device.is_silent = False
        reply, _ = self.simulator.reply(request(0))
        self.assertIsNotNone(reply)

    def test_neighbours_keep_answering(self):
        self.device.is_silent = True
        reply, _ = self.simulator.reply(request(0, address=1))
        self.assertIsNotNone(reply)


class TestCutReply(unittest.TestCase):
    def setUp(self):
        self.simulator = Simulator(create_devices())
        self.device = self.simulator.by_polling_address(0)

    def test_full_command3_reply_is_26_bytes(self):
        reply, note = self.simulator.reply(request(3))
        self.assertEqual(len(reply.data), 26)
        self.assertEqual(note, '')

    def test_short_reply_ends_on_an_element_boundary(self):
        # response code, status, loop current, PV units + value = 11 bytes
        self.device.reply_lengths[3] = 11
        reply, note = self.simulator.reply(request(3))
        self.assertEqual(len(reply.data), 11)
        self.assertIn('cut from 26 to 11', note)

    def test_cut_frame_is_valid_and_its_byte_count_matches(self):
        full, _ = self.simulator.reply(request(3))
        self.device.reply_lengths[3] = 13  # inside the PV value
        cut, _ = self.simulator.reply(request(3))
        wire = cut.serialize()
        byte_count = wire[3]  # delimiter, address, command, byte count
        self.assertEqual(byte_count, 13)
        self.assertEqual(len(wire), 4 + 13 + 1)
        parsed = on_the_line(cut)
        self.assertTrue(parsed.is_valid())
        self.assertEqual(list(parsed.data), list(cut.data))
        # only the data is shortened: the kept bytes are the reply's first bytes
        self.assertEqual(list(parsed.data[:2]), list(full.data[:2]))
        self.assertEqual(parsed.command_number, 3)

    def test_cut_to_two_bytes_keeps_response_code_and_status(self):
        self.device.reply_lengths[3] = 2
        reply, _ = self.simulator.reply(request(3))
        self.assertEqual(list(reply.data), [0, 0])

    def test_cut_applies_to_its_command_only(self):
        self.device.reply_lengths[3] = 11
        reply, _ = self.simulator.reply(request(0))
        self.assertEqual(len(reply.data), 24)

    def test_length_beyond_the_reply_changes_nothing(self):
        self.device.reply_lengths[3] = 200
        reply, note = self.simulator.reply(request(3))
        self.assertEqual(len(reply.data), 26)
        self.assertEqual(note, '')


class TestStandDevices(unittest.TestCase):
    def setUp(self):
        self.devices = create_devices()
        self.simulator = Simulator(self.devices)

    def test_addresses_are_unique(self):
        polling = [d.polling_address.get_value() for d in self.devices]
        long = [d.long_address for d in self.devices]
        self.assertEqual(len(set(polling)), len(polling))
        self.assertEqual(len(set(long)), len(long))

    def test_hart5_device_without_own_dd(self):
        reply, _ = self.simulator.reply(request(0, address=3))
        data = list(reply.data)
        # rc, status, 254, manufacturer, device type, preambles, UR, device rev
        self.assertEqual(data[2:5], [254, 0x99, 0xF0])
        self.assertEqual(data[6], 5)
        self.assertEqual(data[7], 1)

    def test_hart7_device_without_own_dd(self):
        reply, _ = self.simulator.reply(request(0, address=4))
        data = list(reply.data)
        self.assertEqual(data[3:5], [0x99, 0xF7])
        self.assertEqual(data[6], 7)
        self.assertEqual(data[7], 1)
        # manufacturer code in data bytes 17-18 (reply bytes 19-20)
        self.assertEqual(data[19:21], [0x00, 0x99])

    def test_devices_without_own_dd_send_all_four_dynamic_variables(self):
        for address in (3, 4):
            reply, _ = self.simulator.reply(request(3, address=address))
            self.assertEqual(len(reply.data), 26, address)

    def test_m150_pv_has_a_manufacturer_unit(self):
        reply, _ = self.simulator.reply(request(3, address=0))
        pv_units = reply.data[6]
        self.assertTrue(240 <= pv_units <= 249, pv_units)

    def test_every_call_builds_fresh_devices(self):
        first, second = create_devices(), create_devices()
        first[0].is_silent = True
        self.assertFalse(second[0].is_silent)


if __name__ == "__main__":
    unittest.main()
