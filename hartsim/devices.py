import copy
import math
import sys
import time
from array import array
from dataclasses import dataclass, field, fields
from .payloads import F32, U16, U24, U8, Ascii, PackedAscii, Payload

# Device Status bit 6: Configuration Changed (TS20127 §6.23).
CONFIG_CHANGED_MASK = 0x40


@dataclass
class DeviceVariable:
    units: U8 = U8()
    alternate_units: U8 = U8()
    value: F32 = F32()
    max_seen: F32 = F32(sys.float_info.min)
    min_seen: F32 = F32(sys.float_info.max)
    urv: F32 = F32()
    lrv: F32 = F32()
    classification: U8 = U8()
    status: U8 = U8()


@dataclass
class HartDevice:
    device_variables: dict[int, DeviceVariable]
    dynamic_variables: dict[int, int]
    # HART identification
    polling_address: U8 = U8(0)
    long_address: int = 0x2606123456
    is_burst_mode: bool = False
    expanded_device_type: U16 = U16(0x2606)
    device_id: U24 = U24(0x123456)
    hart_tag: PackedAscii = PackedAscii(8, "????????")
    hart_descriptor: PackedAscii = PackedAscii(16, "????????????????")
    hart_date: U24 = U24(0x010100)
    hart_message: PackedAscii = PackedAscii(
        32, "????????????????????????????????")
    hart_long_tag: Ascii = Ascii(32, "                                ")
    universal_revision: U8 = U8(7)
    # HART status
    device_status: U8 = U8()
    extended_device_status: U8 = U8()
    # HART parameters
    config_change_counter: U16 = U16(0)
    # Analog output
    loop_current_mode: U8 = U8(1)
    loop_current: F32 = F32(4.321)
    percent_of_range: F32 = F32(0.0200625)
    device_specific_status_0: U8 = U8(0x02)
    alternate_device_specific_status_0: U8 = U8()
    display_parameters: U16 = U16(0xAAAA)
    alarm_saturation_setting: U8 = U8(1)
    high_alarm_level: F32 = F32(23.0)
    low_alarm_level: F32 = F32(3.4)
    high_saturation_level: F32 = F32(22.8)
    low_saturation_level: F32 = F32(3.9)
    pv_selection: U8 = U8(0)
    sv_selection: U8 = U8(0)
    tv_selection: U8 = U8(0)
    qv_selection: U8 = U8(0)
    volumeSetupNumStrapWritePoints: U8 = U8(4)
    volumeSetupTankWriteType: U8 = U8(5)
    volumeSetupTankWriteLength: F32 = F32(100)
    volumeSetupTankWriteRadius: F32 = F32(20)
    strappingTableLevel: array = field(default_factory=lambda: array('f', [i * 10 for i in range(1, 54)]))
    strappingTableVolume: array = field(default_factory=lambda: array('f', [i * 15 for i in range(1, 54)]))
    simulated_variables: dict[int, float] = field(default_factory=dict[int, float])
    pv_damping: F32 = F32(1.23)
    simulate_invalid_selection: bool = False
    # Идентификация (для динамического Cmd0)
    manufacturer_code: U16 = U16(0x0099)
    device_revision: U8 = U8(7)
    private_label_distributor: U16 = U16(0x0099)
    # Waveform-данные для WaveformEditing
    waveform_lin_x: list = field(default_factory=list)
    waveform_lin_y: list = field(default_factory=list)
    waveform_kp_x: list = field(default_factory=list)
    waveform_kp_y: list = field(default_factory=list)
    waveform_sen_x: list = field(default_factory=list)
    waveform_sen_y: list = field(default_factory=list)
    waveform_yt: list = field(default_factory=list)
    waveform_ro_yt: list = field(default_factory=list)
    waveform_hi_alarm: float = 90.0
    waveform_lo_alarm: float = 10.0
    waveform_marker_1: float = 8.0
    waveform_marker_2: float = 16.0
    waveform_initialized: float = 1.0
    # Configuration Changed: one flag per master (TS20127 §6.23); any
    # configuration change sets both, command 38 resets the sender's one.
    # Bit 6 of the Device Status byte in a reply is taken from these flags.
    config_changed_primary: bool = False
    config_changed_secondary: bool = False
    supports_cmd38: bool = True
    # Faults switched on the fly by the control input (hartsim.control):
    # a silent device does not answer at all; reply_lengths cuts the reply
    # to a command down to the given byte count (response code and device
    # status included), the frame stays valid.
    is_silent: bool = False
    reply_lengths: dict[int, int] = field(default_factory=dict)
    # Device Variables
    # pressure: DeviceVariable = DeviceVariable(12, 1.2345, 65, 192)
    # temperature: DeviceVariable = DeviceVariable(32, 23.456, 0, 192)
    # flow: DeviceVariable = DeviceVariable(241, 345.67, 0, 192)
    # totalizer: DeviceVariable = DeviceVariable(241, 4567.8, 0, 192)
    # level: DeviceVariable = DeviceVariable(45, 5.6789, 0, 192)
    # volume: DeviceVariable = DeviceVariable(41, 67.890, 0, 192)
    # dict[int, DeviceVariable]
    # {
    #     0: pressure,
    #     1: temperature,
    #     2: flow,
    #     3: totalizer,
    #     4: level,
    #     5: volume,
    # }
    # Dynamic variables
    # dict[int, int]
    # {
    #     0: 0,
    #     1: 1,
    #     2: 2,
    #     3: 3,
    # }

    def __post_init__(self):
        # A payload default (U8(0), U16(0), ...) is one object shared by every
        # device that does not pass its own: give each device its own copy, so
        # writing one device's counter or PV assignment does not change others.
        for f in fields(self):
            value = getattr(self, f.name)
            if isinstance(value, Payload) and value is f.default:
                setattr(self, f.name, copy.deepcopy(value))

    def mark_config_changed(self):
        """A configuration item changed: both flags set, counter moved."""
        self.config_changed_primary = True
        self.config_changed_secondary = True
        self.config_change_counter.set_value(
            (self.config_change_counter.get_value() + 1) & 0xFFFF)

    def is_config_changed(self, is_primary_master: bool) -> bool:
        if is_primary_master:
            return self.config_changed_primary
        return self.config_changed_secondary

    def reset_config_changed(self, is_primary_master: bool):
        if is_primary_master:
            self.config_changed_primary = False
        else:
            self.config_changed_secondary = False

    def update_variables(self):
        self.loop_current.set_value(3.5 + (1 + math.sin(time.time() / 36)) / 2 * 17)
        min_value = -5.
        max_value = 255.
        values_range = max_value - min_value
        index = 0
        for variableCode in self.device_variables.keys():
            phase = 2 * math.pi * index / len(self.device_variables)
            new_value = min_value + (1 + math.sin(time.time() / 32 - phase)) / 2 * values_range
            variable = self.device_variables[variableCode]

            if variableCode in self.simulated_variables.keys():
                self.simulated_variables[variableCode] = new_value
            else:
                variable.value.set_value(new_value)

            if variable.min_seen.get_value() > new_value:
                variable.min_seen.set_value(new_value)
            if variable.max_seen.get_value() < new_value:
                variable.max_seen.set_value(new_value)

            index = index + 1
