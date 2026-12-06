import sys
import unittest

from hartsim import U8, F32
from hartsim.devices import DeviceVariable, HartDevice
from hartsim.commands import handle_request


def make_device():
    """Build a device mirroring device3051's PV-relevant config: the totalizer
    (device variable code 3, units 242) selected as the primary variable."""
    def variable(units: int) -> DeviceVariable:
        return DeviceVariable(
            U8(units), U8(units), F32(1.0),
            F32(sys.float_info.min), F32(sys.float_info.max),
            F32(100), F32(0), U8(0), U8(192))

    return HartDevice(
        device_variables={
            0: variable(12),    # pressure
            1: variable(32),    # temperature
            2: variable(244),   # flow
            3: variable(242),   # totalizer
        },
        dynamic_variables={0: 0, 1: 1, 2: 2, 3: 3},
        pv_selection=U8(3))


class TestPrimaryVariableAssignment(unittest.TestCase):
    def test_cmd50_reports_totalizer_as_pv(self):
        reply = handle_request(make_device(), 50, [])
        # response_code, device_status, pv_selection, sv, tv, qv
        self.assertEqual(reply[2], 3)

    def test_cmd1_pv_units_come_from_totalizer(self):
        reply = handle_request(make_device(), 1, [])
        # response_code, device_status, pv_units, pv_value(F32)
        self.assertEqual(reply[2], 242)

    def test_cmd51_can_reassign_pv(self):
        device = make_device()
        # Reassign PV from totalizer (3) to pressure (0); sv/tv/qv unchanged.
        reply = handle_request(device, 51, [0, 0, 0, 0])
        self.assertEqual(device.pv_selection.get_value(), 0)
        self.assertEqual(reply[2], 0)
        # Command 50 now reflects the new assignment.
        self.assertEqual(handle_request(device, 50, [])[2], 0)


if __name__ == "__main__":
    unittest.main()
