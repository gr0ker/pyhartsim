"""Devices of the stand simulator (python -m hartsim.hartsim).

Polling address, device and what the DDEngine2 stand uses it for:

- #0 0x0099/0x9972 rev 7, HART 7, DD 9972.07.02: PV is device variable 3
  (totalizer) with the manufacturer unit 242 (codes 240-249 are defined by
  the manufacturer's DD, not by the common tables);
- #1 0x26/0x06 rev 9, HART 5, DD 0006.09.06;
- #2 0x00F9/0xF9F5 rev 3, HART 7, the sample test DD (waveforms);
- #3 0x99/0xF0 rev 1, HART 5 without own DD: the app opens it by the
  common DD 0082;
- #4 0x0099/0x99F7 rev 1, HART 7 without own DD: the app opens it by the
  common DD F982.
"""
import math
import sys

from .devices import DeviceVariable, HartDevice
from .payloads import F32, U8, U16, U24, Ascii, PackedAscii


def _variable(units: int, value: float, urv: float, lrv: float = 0.0) -> DeviceVariable:
    return DeviceVariable(U8(units), U8(units), F32(value),
                          F32(sys.float_info.min), F32(sys.float_info.max),
                          F32(urv), F32(lrv), U8(0), U8(192))


def _without_own_dd(universal_revision: int,
                    polling_address: int,
                    expanded_device_type: int,
                    device_id: int,
                    tag: str) -> HartDevice:
    """A device whose manufacturer, type and revision match no DD in the
    library: four variables, PV..QV = device variables 0..3."""
    return HartDevice(
        device_variables={
            0: _variable(12, 1.2345, 250),     # kPa
            1: _variable(32, 23.456, 100, -100),  # degC
            2: _variable(57, 45.67, 100),      # percent
            3: _variable(39, 12.0, 20, 4),     # mA
        },
        dynamic_variables={0: 0, 1: 1, 2: 2, 3: 3},
        pv_selection=U8(0),
        sv_selection=U8(1),
        tv_selection=U8(2),
        qv_selection=U8(3),
        universal_revision=U8(universal_revision),
        manufacturer_code=U16(0x0099),
        private_label_distributor=U16(0x0099),
        device_revision=U8(1),
        polling_address=U8(polling_address),
        long_address=0x3FFFFFFFFF & (expanded_device_type << 24 | device_id),
        expanded_device_type=U16(expanded_device_type),
        device_id=U24(device_id),
        hart_tag=PackedAscii(8, tag),
        hart_long_tag=Ascii(32, f'{tag} without own DD'.ljust(32)))


def create_devices() -> list[HartDevice]:
    """Builds a fresh set of the stand devices."""
    device3051 = HartDevice(
        device_variables={
            0: DeviceVariable(U8(12), U8(12), F32(1.2345), F32(sys.float_info.min), F32(sys.float_info.max), F32(250), F32(0), U8(65), U8(192)),
            1: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), F32(100), F32(-100), U8(0), U8(192)),
            2: DeviceVariable(U8(244), U8(244), F32(45.67), F32(sys.float_info.min), F32(sys.float_info.max), F32(200), F32(0), U8(0), U8(192)),
            3: DeviceVariable(U8(242), U8(242), F32(4567.8), F32(sys.float_info.min), F32(sys.float_info.max), F32(300), F32(0), U8(0), U8(192)),
            4: DeviceVariable(U8(45), U8(45), F32(5.6789), F32(sys.float_info.min), F32(sys.float_info.max), F32(400), F32(0), U8(0), U8(192)),
            5: DeviceVariable(U8(41), U8(41), F32(67.890), F32(sys.float_info.min), F32(sys.float_info.max), F32(500), F32(0), U8(0), U8(192)),
            6: DeviceVariable(U8(244), U8(244), F32(67.890), F32(sys.float_info.min), F32(sys.float_info.max), F32(600), F32(0), U8(0), U8(192)),
            7: DeviceVariable(U8(244), U8(244), F32(67.890), F32(sys.float_info.min), F32(sys.float_info.max), F32(700), F32(0), U8(0), U8(192)),
            8: DeviceVariable(U8(244), U8(244), F32(67.890), F32(sys.float_info.min), F32(sys.float_info.max), F32(800), F32(0), U8(0), U8(192)),
            9: DeviceVariable(U8(244), U8(244), F32(67.890), F32(sys.float_info.min), F32(sys.float_info.max), F32(900), F32(0), U8(0), U8(192)),
            244: DeviceVariable(U8(57), U8(57), F32(56.7890), F32(sys.float_info.min), F32(sys.float_info.max), F32(1000), F32(0), U8(0), U8(192)),
            245: DeviceVariable(U8(39), U8(39), F32(4.5678), F32(sys.float_info.min), F32(sys.float_info.max), F32(1100), F32(0), U8(0), U8(192)),
            246: DeviceVariable(U8(12), U8(12), F32(1.2345), F32(sys.float_info.min), F32(sys.float_info.max), F32(1200), F32(0), U8(65), U8(192)),
            247: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), F32(1300), F32(0), U8(0), U8(192)),
            248: DeviceVariable(U8(241), U8(241), F32(345.67), F32(sys.float_info.min), F32(sys.float_info.max), F32(1400), F32(0), U8(0), U8(192)),
            249: DeviceVariable(U8(244), U8(244), F32(4567.8), F32(sys.float_info.min), F32(sys.float_info.max), F32(1500), F32(0), U8(0), U8(192)),
        },
        dynamic_variables={
            0: 0,
            1: 1,
            2: 2,
            3: 3,
        },
        polling_address=U8(0),
        pv_selection=U8(3),
        # long_address=0x3FFFFFFFFF & 0x268F123456,
        # expanded_device_type=U16(0x268F),
        long_address=0x3FFFFFFFFF & 0x9972123456,
        expanded_device_type=U16(0x9972),
        device_id=U24(0x123456),
        hart_tag=PackedAscii(8, "M150 r7"),
        hart_long_tag=Ascii(32, "This is M150 rev 7              "),
        device_status=U8(0x00))

    device150 = HartDevice(
        device_variables={
            0: DeviceVariable(U8(12), U8(12), F32(1.2345), F32(sys.float_info.min), F32(sys.float_info.max), U8(65), U8(192)),
            1: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            2: DeviceVariable(U8(240), U8(240), F32(5.6789), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            244: DeviceVariable(U8(57), U8(57), F32(56.7890), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            245: DeviceVariable(U8(39), U8(39), F32(4.5678), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            246: DeviceVariable(U8(12), U8(12), F32(1.2345), F32(sys.float_info.min), F32(sys.float_info.max), U8(65), U8(192)),
            247: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            248: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            249: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(192)),
            254: DeviceVariable(U8(250), U8(250), F32(float("nan")), F32(sys.float_info.min), F32(sys.float_info.max), U8(0), U8(30)),
        },
        dynamic_variables={
            0: 0,
            1: 1,
            2: 1,
            3: 1,
        },
        universal_revision=U8(5),
        polling_address=U8(1),
        long_address=0x3FFFFFFFFF & 0x2606789ABC,
        expanded_device_type=U16(0x2606),
        device_revision=U8(9),
        device_id=U24(0x789ABC),
        hart_tag=PackedAscii(8, "3051 r9"),
        hart_long_tag=Ascii(32, "This is 3051 rev 9        "))

    # Waveform-данные для device_f9f5
    _lin_x = [4.0 + i * (16.0 / 9.0) for i in range(10)]
    _lin_y = [i * (100.0 / 9.0) for i in range(10)]
    _kp_idx = [0, 2, 4, 6, 9]
    _kp_x = [_lin_x[i] for i in _kp_idx]
    _kp_y = [_lin_y[i] for i in _kp_idx]
    _sen_x = list(_lin_x)
    _sen_y = [100.0 * ((x - 4.0) / 16.0) ** 2 for x in _sen_x]
    _yt = [50.0 + 40.0 * math.sin(i * 0.5) for i in range(20)]
    _ro_yt = [50.0 + 30.0 * math.cos(i * 0.5) for i in range(20)]

    device_f9f5 = HartDevice(
        device_variables={
            0: DeviceVariable(U8(12), U8(12), F32(1.2345), F32(sys.float_info.min), F32(sys.float_info.max), F32(250), F32(0), U8(65), U8(192)),
            1: DeviceVariable(U8(32), U8(32), F32(23.456), F32(sys.float_info.min), F32(sys.float_info.max), F32(100), F32(-100), U8(0), U8(192)),
        },
        dynamic_variables={
            0: 0,
            1: 1,
            2: 0,
            3: 1,
        },
        manufacturer_code=U16(0x00F9),
        device_revision=U8(3),
        private_label_distributor=U16(0x00F9),
        polling_address=U8(2),
        long_address=0x3FFFFFFFFF & 0xF9F5ABCDEF,
        expanded_device_type=U16(0xF9F5),
        device_id=U24(0xABCDEF),
        hart_tag=PackedAscii(8, "SAMPLE7"),
        hart_long_tag=Ascii(32, "Sample HART 7 DD device         "),
        device_status=U8(0x00),
        waveform_lin_x=_lin_x,
        waveform_lin_y=_lin_y,
        waveform_kp_x=_kp_x,
        waveform_kp_y=_kp_y,
        waveform_sen_x=_sen_x,
        waveform_sen_y=_sen_y,
        waveform_yt=_yt,
        waveform_ro_yt=_ro_yt,
        waveform_hi_alarm=90.0,
        waveform_lo_alarm=10.0,
        waveform_marker_1=8.0,
        waveform_marker_2=16.0,
        waveform_initialized=1.0)

    # HART 5: manufacturer 0x99 and device type 0xF0 are the two bytes of the
    # expanded device type; there is no 000099/00f0 in the DD library.
    device_hart5_no_dd = _without_own_dd(5, 3, 0x99F0, 0xA1B2C3, "NODD H5")
    # HART 7: there is no 000099/99f7 in the DD library.
    device_hart7_no_dd = _without_own_dd(7, 4, 0x99F7, 0xD4E5F6, "NODD H7")

    return [device3051, device150, device_f9f5,
            device_hart5_no_dd, device_hart7_no_dd]
