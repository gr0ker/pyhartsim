from dataclasses import dataclass
from .payloads import F32, F32Array, U16, U24, U32, U8, Ascii, GreedyU8Array, PackedAscii
from .payloads import PayloadSequence
from .devices import CONFIG_CHANGED_MASK, HartDevice

# Response code byte: bit 7 set = communication error, the second byte is then
# not the Device Status.
COMMUNICATION_ERROR_MASK = 0x80


def handle_request(device: HartDevice, command_number: int, data: bytearray,
                   is_primary_master: bool = True) -> list[int]:
    """Builds the reply data (response code, device status, data) to a
    request from the primary or the secondary master."""
    is_extended_command = command_number == 31
    if is_extended_command:
        request = Cmd31Request()
        request.deserialize(iter(data))
        command_number = request.extended_command_number
        data = request.request_data

    try:
        payload = _dispatch_command(
            device, command_number, data, is_primary_master)
    except StopIteration:
        payload = ErrorReply.create(device, U8(5))

    if is_extended_command:
        payload = Cmd31Reply.create(
            device,
            payload.response_code,
            command_number,
            # skip Response Code and Device Status
            GreedyU8Array(bytearray(payload)[2:]))
        command_number = 31

    reply = list(payload)
    if len(reply) >= 2 and not reply[0] & COMMUNICATION_ERROR_MASK:
        # Bit 6 is the requesting master's Configuration Changed flag.
        reply[1] &= ~CONFIG_CHANGED_MASK & 0xFF
        if device.is_config_changed(is_primary_master):
            reply[1] |= CONFIG_CHANGED_MASK
    return reply


def _dispatch_command(device: HartDevice, command_number: int, data: bytearray,
                      is_primary_master: bool = True):
    if command_number == 0:
        # TODO move logic to HartDevice class
        if device.universal_revision.get_value() == 5:
            payload = Cmd0Hart5Reply.create(device)
        else:
            payload = Cmd0Hart7Reply.create(device)
    elif command_number == 1:
        payload = Cmd1Reply.create(device)
    elif command_number == 2:
        payload = Cmd2Reply.create(device)
    elif command_number == 3:
        payload = Cmd3Reply.create(device)
    elif command_number == 7 and device.universal_revision.get_value() >= 6:
        payload = Cmd7Reply.create(device)
    elif command_number == 8 and device.universal_revision.get_value() >= 6:
        payload = Cmd8Reply.create(device)
    elif command_number == 9 and device.universal_revision.get_value() >= 6:
        request = Cmd9Request()
        request.deserialize(iter(data))
        payload = Cmd9Reply.create(device, request)
    elif command_number == 12:
        payload = Cmd12Reply.create(device)
    elif command_number == 13:
        payload = Cmd13Reply.create(device)
    elif command_number == 15:
        payload = Cmd15Reply.create(device)
    elif command_number == 20 and device.universal_revision.get_value() >= 6:
        payload = Cmd20Reply.create(device)
    elif command_number == 33:
        request = Cmd33Request()
        request.deserialize(iter(data))
        payload = Cmd33Reply.create(device, request)
    elif command_number == 34:
        request = Cmd34Request()
        request.deserialize(iter(data))
        if device.simulate_invalid_selection:
            payload = Cmd34InvalidSelectionReply.create(device, request)
        else:
            payload = Cmd34Reply.create(device, request)
        device.simulate_invalid_selection = not device.simulate_invalid_selection
    elif command_number == 36:
        payload = Cmd36Reply.create(device)
    elif command_number == 37:
        payload = Cmd37Reply.create(device)
    elif command_number == 38 and device.supports_cmd38:
        payload = Cmd38Reply.create(device, data, is_primary_master)
    elif command_number == 40:
        request = Cmd40Request()
        request.deserialize(iter(data))
        payload = Cmd40Reply.create(device, request)
    elif command_number == 45:
        request = Cmd45Request()
        request.deserialize(iter(data))
        payload = Cmd45Reply.create(device, request)
    elif command_number == 46:
        request = Cmd46Request()
        request.deserialize(iter(data))
        payload = Cmd46Reply.create(device, request)
    elif command_number == 48:
        payload = Cmd48Reply.create(device)
    elif command_number == 50:
        payload = Cmd50Reply.create(device)
    elif command_number == 51:
        request = Cmd51Request()
        request.deserialize(iter(data))
        payload = Cmd51Reply.create(device, request)
    elif command_number == 53:
        request = Cmd53Request()
        request.deserialize(iter(data))
        payload = Cmd53Reply.create(device, request)
    elif command_number == 54:
        request = Cmd54Request()
        request.deserialize(iter(data))
        payload = Cmd54Reply.create(device, request)
    elif command_number == 72:
        payload = Cmd72Reply.create(device)
    elif command_number == 76:
        payload = Cmd76Reply.create(device)
    elif command_number == 79:
        request = Cmd79Request()
        request.deserialize(iter(data))
        payload = Cmd79Reply.create(device, request)
    elif command_number == 90:
        payload = Cmd90Reply.create(device)
    elif command_number == 105:
        payload = Cmd105Reply.create(device)
    elif command_number == 128:
        payload = Cmd128Reply.create(device)
    elif command_number == 133:
        payload = Cmd133Reply.create(device)
    elif command_number == 136:
        request = Cmd136Request()
        request.deserialize(iter(data))
        payload = Cmd136Reply.create(device, request)
    elif command_number == 137:
        payload = Cmd137Reply.create(device)
    elif command_number == 142:
        payload = Cmd142Reply.create(device)
    elif command_number == 140:
        request = Cmd140Request()
        request.deserialize(iter(data))
        payload = Cmd140Reply.create(device, request)
    elif command_number == 148:
        payload = Cmd148Reply.create(device)
    elif command_number == 157:
        payload = Cmd157Reply.create(device)
    elif command_number == 158:
        request = Cmd158Request()
        request.deserialize(iter(data))
        payload = Cmd158Reply.create(device, request)
    elif command_number == 159:
        request = Cmd159Request()
        request.deserialize(iter(data))
        payload = Cmd159Reply.create(device, request)
    elif command_number == 160:
        payload = Cmd160Reply.create(device)
    elif command_number == 161:
        payload = Cmd161Reply.create(device)
    elif command_number == 162:
        request = Cmd162Request()
        request.deserialize(iter(data))
        payload = Cmd162Reply.create(device, request)
    elif command_number == 177:
        payload = Cmd177Reply.create(device)
    elif command_number == 196:
        payload = Cmd196Reply.create(device)
    elif command_number == 200:
        payload = Cmd200Reply.create(device)
    elif command_number == 202:
        request = Cmd202Request()
        request.deserialize(iter(data))
        payload = Cmd202Reply.create(device, request)
    elif command_number == 203:
        request = Cmd203Request()
        request.deserialize(iter(data))
        payload = Cmd203Reply.create(device, request)
    elif command_number == 216:
        payload = Cmd216Reply.create(device)
    elif command_number == 217:
        payload = Cmd217Reply.create(device)
    elif command_number == 218:
        payload = Cmd218Reply.create(device)
    elif command_number == 220:
        payload = Cmd220Reply.create(device)
    elif command_number == 222:
        payload = Cmd222Reply.create(device)
    elif command_number == 230:
        payload = Cmd230Reply.create(device)
    elif command_number == 231:
        request = Cmd231Request()
        request.deserialize(iter(data))
        payload = Cmd231Reply.create(device, request)
    elif command_number == 232:
        payload = Cmd232Reply.create(device)
    elif command_number == 233:
        payload = Cmd233Reply.create(device)
    elif command_number == 234:
        request = Cmd234Request()
        request.deserialize(iter(data))
        payload = Cmd234Reply.create(device, request)
    elif command_number == 235:
        payload = Cmd235Reply.create(device)
    elif command_number == 236:
        request = Cmd236Request()
        request.deserialize(iter(data))
        payload = Cmd236Reply.create(device, request)
    else:
        payload = ErrorReply.create(device, U8(64))

    return payload


@dataclass
class Cmd0Hart5Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    expansion_code: U8 = U8(254)
    expanded_device_type: U16 = U16()
    request_preambles: U8 = U8(5)
    universal_revision: U8 = U8(5)
    device_revision: U8 = U8(9)
    software_revision: U8 = U8(3)
    hardware_revision_signaling_code: U8 = U8(0x64)
    flags: U8 = U8()
    device_id: U24 = U24()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            expanded_device_type=device.expanded_device_type,
            device_id=device.device_id,
            device_revision=device.device_revision)


@dataclass
class Cmd0Hart7Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    expansion_code: U8 = U8(254)
    expanded_device_type: U16 = U16()
    request_preambles: U8 = U8(5)
    universal_revision: U8 = U8(7)
    device_revision: U8 = U8(7)
    software_revision: U8 = U8(3)
    hardware_revision_signaling_code: U8 = U8(0x64)
    flags: U8 = U8()
    device_id: U24 = U24()
    response_preambles: U8 = U8(5)
    max_device_variables: U8 = U8(1)
    config_change_counter: U16 = U16()
    extended_device_status: U8 = U8()
    manufacturer_code: U16 = U16(0x0099)
    private_label_distributor: U16 = U16(0x0099)
    device_profile: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            expanded_device_type=device.expanded_device_type,
            device_id=device.device_id,
            config_change_counter=device.config_change_counter,
            extended_device_status=device.extended_device_status,
            manufacturer_code=device.manufacturer_code,
            device_revision=device.device_revision,
            private_label_distributor=device.private_label_distributor)


@dataclass
class Cmd1Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    pv_units: U8 = U8()
    pv_value: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice):
        device.update_variables()
        return cls(
            device_status=device.device_status,
            pv_units=device.device_variables[device.dynamic_variables[device.pv_selection.get_value()]].units,
            pv_value=device.device_variables[device.dynamic_variables[device.pv_selection.get_value()]].value,)


@dataclass
class Cmd2Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    loop_current: F32 = F32()
    percent_of_range: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice):
        device.update_variables()
        return cls(
            device_status=device.device_status,
            loop_current=device.loop_current,
            percent_of_range=device.percent_of_range)


@dataclass
class Cmd3Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    loop_current: F32 = F32()
    pv_units: U8 = U8()
    pv_value: F32 = F32()
    sv_units: U8 = U8()
    sv_value: F32 = F32()
    tv_units: U8 = U8()
    tv_value: F32 = F32()
    qv_units: U8 = U8()
    qv_value: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice):
        device.update_variables()
        return cls(
            device_status=device.device_status,
            loop_current=device.loop_current,
            pv_units=device.device_variables[device.dynamic_variables[device.pv_selection.get_value()]].units,
            pv_value=device.device_variables[device.dynamic_variables[device.pv_selection.get_value()]].value,
            sv_units=device.device_variables[device.dynamic_variables[device.sv_selection.get_value()]].units,
            sv_value=device.device_variables[device.dynamic_variables[device.sv_selection.get_value()]].value,
            tv_units=device.device_variables[device.dynamic_variables[device.tv_selection.get_value()]].units,
            tv_value=device.device_variables[device.dynamic_variables[device.tv_selection.get_value()]].value,
            qv_units=device.device_variables[device.dynamic_variables[device.qv_selection.get_value()]].units,
            qv_value=device.device_variables[device.dynamic_variables[device.qv_selection.get_value()]].value)


@dataclass
class Cmd7Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    polling_address: U8 = U8()
    loop_current_mode: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            polling_address=device.polling_address,
            loop_current_mode=device.loop_current_mode)


@dataclass
class Cmd8Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    pv_classification: U8 = U8()
    sv_classification: U8 = U8()
    tv_classification: U8 = U8()
    qv_classification: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            pv_classification=device.device_variables[device.dynamic_variables[device.pv_selection.get_value()]].classification,
            sv_classification=device.device_variables[device.dynamic_variables[device.sv_selection.get_value()]].classification,
            tv_classification=device.device_variables[device.dynamic_variables[device.tv_selection.get_value()]].classification,
            qv_classification=device.device_variables[device.dynamic_variables[device.qv_selection.get_value()]].classification)


@dataclass
class Cmd9Request (PayloadSequence):
    device_variable_code_1: U8 = U8()
    device_variable_code_2: U8 = U8(is_optional=True)
    device_variable_code_3: U8 = U8(is_optional=True)
    device_variable_code_4: U8 = U8(is_optional=True)
    device_variable_code_5: U8 = U8(is_optional=True)
    device_variable_code_6: U8 = U8(is_optional=True)
    device_variable_code_7: U8 = U8(is_optional=True)
    device_variable_code_8: U8 = U8(is_optional=True)


@dataclass
class Cmd9Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    extended_device_status: U8 = U8()
    device_variable_code_1: U8 = U8()
    device_variable_classification_1: U8 = U8()
    device_variable_units_1: U8 = U8()
    device_variable_value_1: F32 = F32()
    device_variable_status_1: U8 = U8()
    device_variable_code_2: U8 = U8(is_optional=True)
    device_variable_classification_2: U8 = U8(is_optional=True)
    device_variable_units_2: U8 = U8(is_optional=True)
    device_variable_value_2: F32 = F32(is_optional=True)
    device_variable_status_2: U8 = U8(is_optional=True)
    device_variable_code_3: U8 = U8(is_optional=True)
    device_variable_classification_3: U8 = U8(is_optional=True)
    device_variable_units_3: U8 = U8(is_optional=True)
    device_variable_value_3: F32 = F32(is_optional=True)
    device_variable_status_3: U8 = U8(is_optional=True)
    device_variable_code_4: U8 = U8(is_optional=True)
    device_variable_classification_4: U8 = U8(is_optional=True)
    device_variable_units_4: U8 = U8(is_optional=True)
    device_variable_value_4: F32 = F32(is_optional=True)
    device_variable_status_4: U8 = U8(is_optional=True)
    device_variable_code_5: U8 = U8(is_optional=True)
    device_variable_classification_5: U8 = U8(is_optional=True)
    device_variable_units_5: U8 = U8(is_optional=True)
    device_variable_value_5: F32 = F32(is_optional=True)
    device_variable_status_5: U8 = U8(is_optional=True)
    device_variable_code_6: U8 = U8(is_optional=True)
    device_variable_classification_6: U8 = U8(is_optional=True)
    device_variable_units_6: U8 = U8(is_optional=True)
    device_variable_value_6: F32 = F32(is_optional=True)
    device_variable_status_6: U8 = U8(is_optional=True)
    device_variable_code_7: U8 = U8(is_optional=True)
    device_variable_classification_7: U8 = U8(is_optional=True)
    device_variable_units_7: U8 = U8(is_optional=True)
    device_variable_value_7: F32 = F32(is_optional=True)
    device_variable_status_7: U8 = U8(is_optional=True)
    device_variable_code_8: U8 = U8(is_optional=True)
    device_variable_classification_8: U8 = U8(is_optional=True)
    device_variable_units_8: U8 = U8(is_optional=True)
    device_variable_value_8: F32 = F32(is_optional=True)
    device_variable_status_8: U8 = U8(is_optional=True)
    timestamp: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd9Request):
        device.update_variables()

        payload = cls(
            device_status=device.device_status,
            extended_device_status=device.extended_device_status)

        payload.device_variable_code_1.set_value(
            request.device_variable_code_1.get_value())

        payload.device_variable_classification_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].classification.get_value())
        payload.device_variable_units_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].units.get_value())
        payload.device_variable_value_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].value.get_value())
        payload.device_variable_status_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].status.get_value())

        new_units = device.device_variables[request.device_variable_code_1.get_value(
        )].alternate_units.get_value()
        device.device_variables[request.device_variable_code_1.get_value()].alternate_units.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].units.get_value())
        device.device_variables[request.device_variable_code_1.get_value(
        )].units.set_value(new_units)

        if request.device_variable_code_2.is_skipped():
            payload.device_variable_code_2.skip()
            payload.device_variable_classification_2.skip()
            payload.device_variable_units_2.skip()
            payload.device_variable_value_2.skip()
            payload.device_variable_status_2.skip()
        else:
            payload.device_variable_code_2.set_value(
                request.device_variable_code_2.get_value())
            payload.device_variable_code_2.include()
            payload.device_variable_classification_2.include()
            payload.device_variable_classification_2.set_value(
                device.device_variables[request.device_variable_code_2.get_value()].classification.get_value())
            payload.device_variable_units_2.include()
            payload.device_variable_units_2.set_value(
                device.device_variables[request.device_variable_code_2.get_value()].units.get_value())
            payload.device_variable_value_2.include()
            payload.device_variable_value_2.set_value(
                device.device_variables[request.device_variable_code_2.get_value()].value.get_value())
            payload.device_variable_status_2.include()
            payload.device_variable_status_2.set_value(
                device.device_variables[request.device_variable_code_2.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_2.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_2.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_2.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_2.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_3.is_skipped():
            payload.device_variable_code_3.skip()
            payload.device_variable_classification_3.skip()
            payload.device_variable_units_3.skip()
            payload.device_variable_value_3.skip()
            payload.device_variable_status_3.skip()
        else:
            payload.device_variable_code_3.set_value(
                request.device_variable_code_3.get_value())
            payload.device_variable_code_3.include()
            payload.device_variable_classification_3.include()
            payload.device_variable_classification_3.set_value(
                device.device_variables[request.device_variable_code_3.get_value()].classification.get_value())
            payload.device_variable_units_3.include()
            payload.device_variable_units_3.set_value(
                device.device_variables[request.device_variable_code_3.get_value()].units.get_value())
            payload.device_variable_value_3.include()
            payload.device_variable_value_3.set_value(
                device.device_variables[request.device_variable_code_3.get_value()].value.get_value())
            payload.device_variable_status_3.include()
            payload.device_variable_status_3.set_value(
                device.device_variables[request.device_variable_code_3.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_3.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_3.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_3.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_3.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_4.is_skipped():
            payload.device_variable_code_4.skip()
            payload.device_variable_classification_4.skip()
            payload.device_variable_units_4.skip()
            payload.device_variable_value_4.skip()
            payload.device_variable_status_4.skip()
        else:
            payload.device_variable_code_4.set_value(
                request.device_variable_code_4.get_value())
            payload.device_variable_code_4.include()
            payload.device_variable_classification_4.include()
            payload.device_variable_classification_4.set_value(
                device.device_variables[request.device_variable_code_4.get_value()].classification.get_value())
            payload.device_variable_units_4.include()
            payload.device_variable_units_4.set_value(
                device.device_variables[request.device_variable_code_4.get_value()].units.get_value())
            payload.device_variable_value_4.include()
            payload.device_variable_value_4.set_value(
                device.device_variables[request.device_variable_code_4.get_value()].value.get_value())
            payload.device_variable_status_4.include()
            payload.device_variable_status_4.set_value(
                device.device_variables[request.device_variable_code_4.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_4.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_4.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_4.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_4.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_5.is_skipped():
            payload.device_variable_code_5.skip()
            payload.device_variable_classification_5.skip()
            payload.device_variable_units_5.skip()
            payload.device_variable_value_5.skip()
            payload.device_variable_status_5.skip()
        else:
            payload.device_variable_code_5.set_value(
                request.device_variable_code_5.get_value())
            payload.device_variable_code_5.include()
            payload.device_variable_classification_5.include()
            payload.device_variable_classification_5.set_value(
                device.device_variables[request.device_variable_code_5.get_value()].classification.get_value())
            payload.device_variable_units_5.include()
            payload.device_variable_units_5.set_value(
                device.device_variables[request.device_variable_code_5.get_value()].units.get_value())
            payload.device_variable_value_5.include()
            payload.device_variable_value_5.set_value(
                device.device_variables[request.device_variable_code_5.get_value()].value.get_value())
            payload.device_variable_status_5.include()
            payload.device_variable_status_5.set_value(
                device.device_variables[request.device_variable_code_5.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_5.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_5.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_5.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_5.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_6.is_skipped():
            payload.device_variable_code_6.skip()
            payload.device_variable_classification_6.skip()
            payload.device_variable_units_6.skip()
            payload.device_variable_value_6.skip()
            payload.device_variable_status_6.skip()
        else:
            payload.device_variable_code_6.set_value(
                request.device_variable_code_6.get_value())
            payload.device_variable_code_6.include()
            payload.device_variable_classification_6.include()
            payload.device_variable_classification_6.set_value(
                device.device_variables[request.device_variable_code_6.get_value()].classification.get_value())
            payload.device_variable_units_6.include()
            payload.device_variable_units_6.set_value(
                device.device_variables[request.device_variable_code_6.get_value()].units.get_value())
            payload.device_variable_value_6.include()
            payload.device_variable_value_6.set_value(
                device.device_variables[request.device_variable_code_6.get_value()].value.get_value())
            payload.device_variable_status_6.include()
            payload.device_variable_status_6.set_value(
                device.device_variables[request.device_variable_code_6.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_6.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_6.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_6.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_6.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_7.is_skipped():
            payload.device_variable_code_7.skip()
            payload.device_variable_classification_7.skip()
            payload.device_variable_units_7.skip()
            payload.device_variable_value_7.skip()
            payload.device_variable_status_7.skip()
        else:
            payload.device_variable_code_7.set_value(
                request.device_variable_code_7.get_value())
            payload.device_variable_code_7.include()
            payload.device_variable_classification_7.include()
            payload.device_variable_classification_7.set_value(
                device.device_variables[request.device_variable_code_7.get_value()].classification.get_value())
            payload.device_variable_units_7.include()
            payload.device_variable_units_7.set_value(
                device.device_variables[request.device_variable_code_7.get_value()].units.get_value())
            payload.device_variable_value_7.include()
            payload.device_variable_value_7.set_value(
                device.device_variables[request.device_variable_code_7.get_value()].value.get_value())
            payload.device_variable_status_7.include()
            payload.device_variable_status_7.set_value(
                device.device_variables[request.device_variable_code_7.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_7.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_7.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_7.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_7.get_value(
            )].units.set_value(new_units)
        if request.device_variable_code_8.is_skipped():
            payload.device_variable_code_8.skip()
            payload.device_variable_classification_8.skip()
            payload.device_variable_units_8.skip()
            payload.device_variable_value_8.skip()
            payload.device_variable_status_8.skip()
        else:
            payload.device_variable_code_8.set_value(
                request.device_variable_code_8.get_value())
            payload.device_variable_code_8.include()
            payload.device_variable_classification_8.include()
            payload.device_variable_classification_8.set_value(
                device.device_variables[request.device_variable_code_8.get_value()].classification.get_value())
            payload.device_variable_units_8.include()
            payload.device_variable_units_8.set_value(
                device.device_variables[request.device_variable_code_8.get_value()].units.get_value())
            payload.device_variable_value_8.include()
            payload.device_variable_value_8.set_value(
                device.device_variables[request.device_variable_code_8.get_value()].value.get_value())
            payload.device_variable_status_8.include()
            payload.device_variable_status_8.set_value(
                device.device_variables[request.device_variable_code_8.get_value()].status.get_value())

            new_units = device.device_variables\
                [request.device_variable_code_8.get_value()].alternate_units.get_value()
            device.device_variables[request.device_variable_code_8.get_value()].alternate_units.set_value(
                device.device_variables[request.device_variable_code_8.get_value()].units.get_value())
            device.device_variables[request.device_variable_code_8.get_value(
            )].units.set_value(new_units)

        return payload


@dataclass
class Cmd12Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    hart_message: PackedAscii = PackedAscii(32)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            hart_message=device.hart_message)


@dataclass
class Cmd13Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    hart_tag: PackedAscii = PackedAscii(8)
    hart_descriptor: PackedAscii = PackedAscii(16)
    hart_date: U24 = U24()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            hart_tag=device.hart_tag,
            hart_descriptor=device.hart_descriptor,
            hart_date=device.hart_date)


@dataclass
class Cmd15Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U8 = U8()
    reserved_1: U8 = U8()
    units: U8 = U8(12)
    urv: F32 = F32(250)
    lrv: F32 = F32(0)
    pv_damping: F32 = F32()
    reserved_3: U32 = U32()
    reserved_4: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            units=device.device_variables[device.pv_selection.get_value()].units,
            lrv=device.device_variables[device.pv_selection.get_value()].lrv,
            urv=device.device_variables[device.pv_selection.get_value()].urv,
            pv_damping=device.pv_damping)


@dataclass
class Cmd20Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    long_tag: Ascii = Ascii(32)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            long_tag=device.hart_long_tag)

@dataclass
class Cmd33Request (PayloadSequence):
    device_variable_code_1: U8 = U8()
    device_variable_code_2: U8 = U8()
    device_variable_code_3: U8 = U8()
    device_variable_code_4: U8 = U8()


@dataclass
class Cmd33Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    device_variable_code_1: U8 = U8()
    device_variable_units_1: U8 = U8()
    device_variable_value_1: F32 = F32()
    device_variable_code_2: U8 = U8()
    device_variable_units_2: U8 = U8()
    device_variable_value_2: F32 = F32()
    device_variable_code_3: U8 = U8()
    device_variable_units_3: U8 = U8()
    device_variable_value_3: F32 = F32()
    device_variable_code_4: U8 = U8()
    device_variable_units_4: U8 = U8()
    device_variable_value_4: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd33Request):
        device.update_variables()

        payload = cls(device_status=device.device_status)

        payload.device_variable_code_1.set_value(
            request.device_variable_code_1.get_value())

        payload.device_variable_units_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].units.get_value())
        payload.device_variable_value_1.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].value.get_value())

        new_units = device.device_variables[request.device_variable_code_1.get_value(
        )].alternate_units.get_value()
        device.device_variables[request.device_variable_code_1.get_value()].alternate_units.set_value(
            device.device_variables[request.device_variable_code_1.get_value()].units.get_value())
        device.device_variables[request.device_variable_code_1.get_value(
        )].units.set_value(new_units)

        payload.device_variable_code_2.set_value(
            request.device_variable_code_2.get_value())

        payload.device_variable_units_2.set_value(
            device.device_variables[request.device_variable_code_2.get_value()].units.get_value())
        payload.device_variable_value_2.set_value(
            device.device_variables[request.device_variable_code_2.get_value()].value.get_value())

        new_units = device.device_variables[request.device_variable_code_2.get_value(
        )].alternate_units.get_value()
        device.device_variables[request.device_variable_code_2.get_value()].alternate_units.set_value(
            device.device_variables[request.device_variable_code_2.get_value()].units.get_value())
        device.device_variables[request.device_variable_code_2.get_value(
        )].units.set_value(new_units)

        payload.device_variable_code_3.set_value(
            request.device_variable_code_3.get_value())

        payload.device_variable_units_3.set_value(
            device.device_variables[request.device_variable_code_3.get_value()].units.get_value())
        payload.device_variable_value_3.set_value(
            device.device_variables[request.device_variable_code_3.get_value()].value.get_value())

        new_units = device.device_variables[request.device_variable_code_3.get_value(
        )].alternate_units.get_value()
        device.device_variables[request.device_variable_code_3.get_value()].alternate_units.set_value(
            device.device_variables[request.device_variable_code_3.get_value()].units.get_value())
        device.device_variables[request.device_variable_code_3.get_value(
        )].units.set_value(new_units)

        payload.device_variable_code_4.set_value(
            request.device_variable_code_4.get_value())

        payload.device_variable_units_4.set_value(
            device.device_variables[request.device_variable_code_4.get_value()].units.get_value())
        payload.device_variable_value_4.set_value(
            device.device_variables[request.device_variable_code_4.get_value()].value.get_value())

        new_units = device.device_variables[request.device_variable_code_4.get_value(
        )].alternate_units.get_value()
        device.device_variables[request.device_variable_code_4.get_value()].alternate_units.set_value(
            device.device_variables[request.device_variable_code_4.get_value()].units.get_value())
        device.device_variables[request.device_variable_code_4.get_value(
        )].units.set_value(new_units)

        return payload

@dataclass
class Cmd34Request (PayloadSequence):
    pv_damping: F32 = F32()

@dataclass
class Cmd34InvalidSelectionReply(PayloadSequence):
    response_code: U8 = U8(3)
    device_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd34Request):
        return cls(
            device_status=device.device_status,
        )
    
@dataclass
class Cmd34Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    pv_damping: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd34Request):
        device.pv_damping.set_value(request.pv_damping.get_value())
        return cls(
            device_status=device.device_status,
        pv_damping=request.pv_damping)

@dataclass
class Cmd36Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd37Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd38Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    config_change_counter: U16 = U16(is_optional=True)

    @classmethod
    def create(cls, device: HartDevice, data: bytearray, is_primary_master: bool):
        """Resets the Configuration Changed flag of the requesting master
        (TS20127 §6.23). A HART 7 master sends the counter it saw: on a
        mismatch the flag stays set (response code 9). No request data = a
        HART 6 or older master: the flag is reset. HART 5 devices have no
        counter and return no data."""
        request = list(data)
        has_counter = device.universal_revision.get_value() >= 6
        if has_counter and len(request) == 1:
            return ErrorReply.create(device, U8(5))
        if has_counter and len(request) >= 2:
            counter = (request[0] << 8) | request[1]
            if counter != device.config_change_counter.get_value():
                return ErrorReply.create(device, U8(9))
        device.reset_config_changed(is_primary_master)
        payload = cls(
            device_status=device.device_status,
            config_change_counter=U16(
                device.config_change_counter.get_value(), is_optional=True))
        if not has_counter:
            payload.config_change_counter.skip()
        return payload


@dataclass
class Cmd40Request (PayloadSequence):
    loop_current: F32 = F32()


@dataclass
class Cmd40Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    loop_current: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd40Request):
        return cls(
            device_status=device.device_status,
            loop_current=F32(request.loop_current.get_value()))

@dataclass
class Cmd45Request(PayloadSequence):
    loop_current: F32 = F32()

@dataclass
class Cmd45Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    loop_current: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd45Request):
        return cls(
            device_status=device.device_status,
            loop_current=F32(request.loop_current.get_value()))

@dataclass
class Cmd46Request(PayloadSequence):
    loop_current: F32 = F32()

@dataclass
class Cmd46Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    loop_current: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd46Request):
        return cls(
            device_status=device.device_status,
            loop_current=F32(request.loop_current.get_value()))

@dataclass
class Cmd48Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    device_specific_status_0: U8 = U8()
    device_specific_status_1: U8 = U8()
    device_specific_status_2: U8 = U8()
    device_specific_status_3: U8 = U8(0x10)
    device_specific_status_4: U8 = U8(0x40)
    device_specific_status_5: U8 = U8()
    extended_fld_device_status: U8 = U8()
    reserved_0: U8 = U8()
    reserved_1: U8 = U8()
    reserved_2: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status)

        payload.device_specific_status_0.set_value(
            device.device_specific_status_0.get_value())

        new_device_specific_status_0 = device.alternate_device_specific_status_0\
            .get_value()
        device.alternate_device_specific_status_0.set_value(
            device.device_specific_status_0.get_value())
        device.device_specific_status_0.set_value(new_device_specific_status_0)

        return payload

@dataclass
class Cmd50Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    pv_selection: U8 = U8()
    sv_selection: U8 = U8()
    tv_selection: U8 = U8()
    qv_selection: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status,
            pv_selection=device.pv_selection,
            sv_selection=device.sv_selection,
            tv_selection=device.tv_selection,
            qv_selection=device.qv_selection)
        return payload

@dataclass
class Cmd51Request (PayloadSequence):
    pv_selection: U8 = U8()
    sv_selection: U8 = U8()
    tv_selection: U8 = U8()
    qv_selection: U8 = U8()


@dataclass
class Cmd51Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    pv_selection: U8 = U8()
    sv_selection: U8 = U8()
    tv_selection: U8 = U8()
    qv_selection: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd51Request):
        selections = (request.pv_selection, request.sv_selection,
                      request.tv_selection, request.qv_selection)
        if any(s.get_value() not in device.dynamic_variables for s in selections):
            # Commands 1 and 3 could not read such an assignment.
            return ErrorReply.create(device, U8(2))  # Invalid Selection
        device.pv_selection.set_value(request.pv_selection.get_value())
        device.sv_selection.set_value(request.sv_selection.get_value())
        device.tv_selection.set_value(request.tv_selection.get_value())
        device.qv_selection.set_value(request.qv_selection.get_value())
        device.mark_config_changed()
        payload = cls(
            device_status=device.device_status,
            pv_selection=device.pv_selection,
            sv_selection=device.sv_selection,
            tv_selection=device.tv_selection,
            qv_selection=device.qv_selection)
        return payload

@dataclass
class Cmd53Request (PayloadSequence):
    device_variable_code: U8 = U8()
    device_variable_units: U8 = U8()

@dataclass
class Cmd53Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    device_variable_code: U8 = U8()
    device_variable_units: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd53Request):
        device.device_variables[request.device_variable_code.get_value()].units.set_value(
            request.device_variable_units.get_value())
        device.device_variables[request.device_variable_code.get_value()].alternate_units.set_value(
            request.device_variable_units.get_value())
        return cls(
            device_status=device.device_status,
            device_variable_code=request.device_variable_code,
            device_variable_units=request.device_variable_units)

@dataclass
class Cmd54Request (PayloadSequence):
    device_variable_code: U8 = U8()


@dataclass
class Cmd54Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    device_variable_code: U8 = U8()
    device_variable_sensor_serial_number: U24 = U24()
    device_variable_units: U8 = U8()
    device_variable_usl: F32 = F32(250)
    device_variable_lsl: F32 = F32(0)
    device_variable_damping: F32 = F32()
    device_variable_min_span: F32 = F32(10)
    device_variable_classification: U8 = U8()
    device_variable_family: U8 = U8()
    device_variable_update_period: U32 = U32()
    device_variable_properties: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd54Request):
        payload = cls(device_status=device.device_status)

        payload.device_variable_code.set_value(
            request.device_variable_code.get_value())

        payload.device_variable_units.set_value(
            device.device_variables[request.device_variable_code.get_value()].units.get_value())

        payload.device_variable_classification.set_value(
            device.device_variables[request.device_variable_code.get_value()].classification.get_value())

        payload.device_variable_damping.set_value(
            device.pv_damping.get_value())

        return payload

@dataclass
class Cmd72Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    control_code: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd76Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    lock_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd79Request (PayloadSequence):
    device_variable_code: U8 = U8()
    simulated: U8 = U8()
    digital_units: U8 = U8()
    digital_value: F32 = F32()
    digital_status: U8 = U8()


@dataclass
class Cmd79Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    device_variable_code: U8 = U8()
    simulated: U8 = U8()
    digital_units: U8 = U8()
    digital_value: F32 = F32()
    digital_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd79Request):
        payload = cls(device_status=device.device_status)

        variableCode = request.device_variable_code.get_value()

        if request.simulated.get_value() != 0:
            if variableCode not in device.simulated_variables.keys():
                device.simulated_variables[variableCode] = device.device_variables[variableCode].value.get_value()
            device.device_variables[variableCode].value.set_value(request.digital_value.get_value())
        elif variableCode in device.simulated_variables.keys():
            device.device_variables[variableCode].value.set_value(device.simulated_variables[variableCode])
            device.simulated_variables.pop(variableCode)

        payload.device_variable_code.set_value(
            request.device_variable_code.get_value())

        payload.simulated.set_value(
            request.simulated.get_value())

        payload.digital_units.set_value(
            request.digital_units.get_value())

        payload.digital_value.set_value(
            request.digital_value.get_value())

        payload.digital_status.set_value(
            request.digital_status.get_value())

        return payload


@dataclass
class Cmd90Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    year: U8 = U8()
    current_time: U32 = U32()
    day_clock_last_set: U8 = U8()
    month_clock_last_set: U8 = U8()
    year_clock_last_set: U8 = U8()
    time_clock_last_set: U32 = U32()
    rtc_flags: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd105Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    burst_mode_control_code: U8 = U8()
    burst_command_number_expansion_flag: U8 = U8()
    device_variable_code_slot_0: U8 = U8()
    device_variable_code_slot_1: U8 = U8()
    device_variable_code_slot_2: U8 = U8()
    device_variable_code_slot_3: U8 = U8()
    device_variable_code_slot_4: U8 = U8()
    device_variable_code_slot_5: U8 = U8()
    device_variable_code_slot_6: U8 = U8()
    device_variable_code_slot_7: U8 = U8()
    burst_message: U8 = U8()
    number_of_burst_messages: U8 = U8()
    extended_command_number: U16 = U16()
    update_period: U32 = U32()
    maximum_update_period: U32 = U32()
    burst_trigger_mode: U8 = U8()
    classification: U8 = U8()
    units_code: U8 = U8()
    trigger_level: F32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd128Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: Ascii = Ascii(31)

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status)
        payload.reserved_0.set_value('\0' * 31)
        return payload


@dataclass
class Cmd133Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U24 = U24()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd136Request (PayloadSequence):
    display_parameters: U16 = U16()


@dataclass
class Cmd136Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    display_parameters: U16 = U16()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd136Request):
        device.display_parameters.set_value(request.display_parameters.get_value())
        payload = cls(device_status=device.device_status,display_parameters=device.display_parameters)
        return payload

@dataclass
class Cmd137Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    glcd_adjustment: U8 = U8(0x12)
    segment_display_language: U8 = U8(0x34)
    display_parameters: U16 = U16()

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(device_status=device.device_status,display_parameters=device.display_parameters)
        return payload

@dataclass
class Cmd140Request (PayloadSequence):
    alarm_saturation_setting: U8 = U8()
    high_alarm_level: F32 = F32()
    low_alarm_level: F32 = F32()
    high_saturation_level: F32 = F32()
    low_saturation_level: F32 = F32()

@dataclass
class Cmd140Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    alarm_saturation_setting: U8 = U8()
    high_alarm_level: F32 = F32()
    low_alarm_level: F32 = F32()
    high_saturation_level: F32 = F32()
    low_saturation_level: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd140Request):
        device.alarm_saturation_setting.set_value(request.alarm_saturation_setting.get_value())
        device.high_alarm_level.set_value(request.high_alarm_level.get_value())
        device.low_alarm_level.set_value(request.low_alarm_level.get_value())
        device.high_saturation_level.set_value(request.high_saturation_level.get_value())
        device.low_saturation_level.set_value(request.low_saturation_level.get_value())
        return cls(
            device_status=device.device_status,
            alarm_saturation_setting=device.alarm_saturation_setting,
            high_alarm_level=device.high_alarm_level,
            low_alarm_level=device.low_alarm_level,
            high_saturation_level=device.high_saturation_level,
            low_saturation_level=device.low_saturation_level)

@dataclass
class Cmd142Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    alarm_saturation_setting: U8 = U8()
    high_alarm_level: F32 = F32()
    low_alarm_level: F32 = F32()
    high_saturation_level: F32 = F32()
    low_saturation_level: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            alarm_saturation_setting=device.alarm_saturation_setting,
            high_alarm_level=device.high_alarm_level,
            low_alarm_level=device.low_alarm_level,
            high_saturation_level=device.high_saturation_level,
            low_saturation_level=device.low_saturation_level)

@dataclass
class Cmd148Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: PackedAscii = PackedAscii(32)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd157Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    levelUnits: U8 = U8()
    pressureUnits: U8 = U8()
    levelSetupMaxLevel: F32 = F32(-100)
    levelSetupPressureAtMaxLevel: F32 = F32(-100)
    levelSetupMinLevel: F32 = F32(500)
    levelSetupPressureAtMinLevel: F32 = F32(500)
    levelUsl: F32 = F32(500)
    levelLsl: F32 = F32(-100)
    levelAdjustment: F32 = F32(0)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            levelUnits=device.device_variables[4].units,
            pressureUnits=device.device_variables[0].units)

@dataclass
class Cmd158Request (PayloadSequence):
    volumeSetupNumStrapWritePoints: U8 = U8()
    volumeSetupTankWriteType: U8 = U8()
    volumeSetupTankWriteLength: F32 = F32()
    volumeSetupTankWriteRadius: F32 = F32()

@dataclass
class Cmd158Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    volumeSetupNumStrapWritePoints: U8 = U8()
    volumeSetupTankWriteType: U8 = U8()
    volumeSetupTankWriteLength: F32 = F32()
    volumeSetupTankWriteRadius: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd158Request):
        device.volumeSetupNumStrapWritePoints.set_value(request.volumeSetupNumStrapWritePoints.get_value())
        device.volumeSetupTankWriteType.set_value(request.volumeSetupTankWriteType.get_value())
        device.volumeSetupTankWriteLength.set_value(request.volumeSetupTankWriteLength.get_value())
        device.volumeSetupTankWriteRadius.set_value(request.volumeSetupTankWriteRadius.get_value())
        return cls(
            device_status=device.device_status,
            volumeSetupNumStrapWritePoints=device.volumeSetupNumStrapWritePoints,
            volumeSetupTankWriteType=device.volumeSetupTankWriteType,
            volumeSetupTankWriteLength=device.volumeSetupTankWriteLength,
            volumeSetupTankWriteRadius=device.volumeSetupTankWriteRadius)

@dataclass
class Cmd159Request (PayloadSequence):
    writeStrappingPointSet: U8 = U8()
    levelConfigUnits: U8 = U8()
    volumeConfigUnits: U8 = U8()
    levelA: F32 = F32()
    levelB: F32 = F32()
    levelC: F32 = F32()
    levelD: F32 = F32()
    volumeA: F32 = F32()
    volumeB: F32 = F32()
    volumeC: F32 = F32()
    volumeD: F32 = F32()

@dataclass
class Cmd159Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    writeStrappingPointSet: U8 = U8()
    levelConfigUnits: U8 = U8()
    volumeConfigUnits: U8 = U8()
    levelA: F32 = F32()
    levelB: F32 = F32()
    levelC: F32 = F32()
    levelD: F32 = F32()
    volumeA: F32 = F32()
    volumeB: F32 = F32()
    volumeC: F32 = F32()
    volumeD: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd159Request):
        device.strappingTableLevel[request.writeStrappingPointSet.get_value() * 4 + 0] = request.levelA.get_value()
        device.strappingTableLevel[request.writeStrappingPointSet.get_value() * 4 + 1] = request.levelB.get_value()
        device.strappingTableLevel[request.writeStrappingPointSet.get_value() * 4 + 2] = request.levelC.get_value()
        device.strappingTableLevel[request.writeStrappingPointSet.get_value() * 4 + 3] = request.levelD.get_value()
        device.strappingTableVolume[request.writeStrappingPointSet.get_value() * 4 + 0] = request.volumeA.get_value()
        device.strappingTableVolume[request.writeStrappingPointSet.get_value() * 4 + 1] = request.volumeB.get_value()
        device.strappingTableVolume[request.writeStrappingPointSet.get_value() * 4 + 2] = request.volumeC.get_value()
        device.strappingTableVolume[request.writeStrappingPointSet.get_value() * 4 + 3] = request.volumeD.get_value()
        return cls(
            device_status=device.device_status,
            writeStrappingPointSet=request.writeStrappingPointSet,
            levelConfigUnits=request.levelConfigUnits,
            volumeConfigUnits=request.volumeConfigUnits,
            levelA=request.levelA,
            levelB=request.levelB,
            levelC=request.levelC,
            levelD=request.levelD,
            volumeA=request.volumeA,
            volumeB=request.volumeB,
            volumeC=request.volumeC,
            volumeD=request.volumeD)

@dataclass
class Cmd160Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd161Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    levelUnits: U8 = U8()
    volumeUnits: U8 = U8()
    volumeSetupNumStrapReadPoints: U8 = U8()
    volumeSetupTankReadType: U8 = U8()
    volumeSetupTankReadLength: F32 = F32()
    volumeSetupTankReadRadius: F32 = F32()
    volumeUsl: F32 = F32(500)

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status,
            levelUnits=device.device_variables[4].units,
            volumeUnits=device.device_variables[5].units,
            volumeSetupNumStrapReadPoints=device.volumeSetupNumStrapWritePoints,
            volumeSetupTankReadType=device.volumeSetupTankWriteType,
            volumeSetupTankReadLength=device.volumeSetupTankWriteLength,
            volumeSetupTankReadRadius=device.volumeSetupTankWriteRadius)
        return payload


@dataclass
class Cmd162Request (PayloadSequence):
    readStrappingPointSet: U8 = U8()

@dataclass
class Cmd162Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    readStrappingPointSet: U8 = U8()
    levelUnits: U8 = U8()
    volumeUnits: U8 = U8()
    level_a: F32 = F32(10)
    level_b: F32 = F32(20)
    level_c: F32 = F32(30)
    level_d: F32 = F32(40)
    level_e: F32 = F32(50)
    level_f: F32 = F32(60)
    level_g: F32 = F32(70)
    level_h: F32 = F32(80)
    level_i: F32 = F32(90)
    level_j: F32 = F32(100)
    volume_a: F32 = F32(0.1)
    volume_b: F32 = F32(0.2)
    volume_c: F32 = F32(0.3)
    volume_d: F32 = F32(0.4)
    volume_e: F32 = F32(0.5)
    volume_f: F32 = F32(0.6)
    volume_g: F32 = F32(0.7)
    volume_h: F32 = F32(0.8)
    volume_i: F32 = F32(0.9)
    volume_j: F32 = F32(1.0)

    @classmethod
    def create(cls, device: HartDevice, request: Cmd162Request):
        return cls(
            device_status=device.device_status,
            readStrappingPointSet=request.readStrappingPointSet,
            levelUnits=device.device_variables[4].units,
            volumeUnits=device.device_variables[5].units,
            level_a=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 0]),
            level_b=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 1]),
            level_c=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 2]),
            level_d=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 3]),
            level_e=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 4]),
            level_f=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 5]),
            level_g=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 6]),
            level_h=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 7]),
            level_i=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 8]),
            level_j=F32(device.strappingTableLevel[request.readStrappingPointSet.get_value() * 10 + 9]),
            volume_a=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 0]),
            volume_b=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 1]),
            volume_c=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 2]),
            volume_d=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 3]),
            volume_e=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 4]),
            volume_f=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 5]),
            volume_g=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 6]),
            volume_h=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 7]),
            volume_i=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 8]),
            volume_j=F32(device.strappingTableVolume[request.readStrappingPointSet.get_value() * 10 + 9]))

@dataclass
class Cmd177Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: Ascii = Ascii(86)

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status)
        payload.reserved_0.set_value('\0' * 86)
        return payload

@dataclass
class Cmd196Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()
    reserved_1: U32 = U32()
    reserved_2: U32 = U32()
    reserved_3: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)

@dataclass
class Cmd200Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: Ascii = Ascii(50)

    @classmethod
    def create(cls, device: HartDevice):
        payload = cls(
            device_status=device.device_status)
        payload.reserved_0.set_value('\0' * 50)
        return payload

@dataclass
class Cmd202Request (PayloadSequence):
    index: U8 = U8()

@dataclass
class Cmd202Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    index: U8 = U8()
    name: Ascii = Ascii(14)
    units: U8 = U8()
    mode: U8 = U8(1)
    variable: U8 = U8()
    trigger: U8 = U8(0)
    high: F32 = F32(100)
    low: F32 = F32(50)
    suppression: U8 = U8(0)
    delay: F32 = F32(0)
    dead_band: F32 = F32(0)
    high_with_dead_band: F32 = F32(100)
    low_with_dead_band: F32 = F32(50)

    @classmethod
    def create(cls, device: HartDevice, request: Cmd202Request):
        payload = cls(
            device_status=device.device_status)

        if request.index.get_value() == 0:
            variable = 0
        else:
            variable = 1

        payload.index.set_value(request.index.get_value())
        payload.variable.set_value(variable)
        payload.units.set_value(device.device_variables[variable].units.get_value())

        payload.name.set_value(f'My process alert {request.index.get_value()}')
        return payload

@dataclass
class Cmd203Request (PayloadSequence):
    index: U8 = U8()

@dataclass
class Cmd203Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    index: U8 = U8()
    units: U8 = U8()
    value: F32 = F32()
    status: U8 = U8()
    max: F32 = F32()
    min: F32 = F32()
    time: Ascii = Ascii(23)

    @classmethod
    def create(cls, device: HartDevice, request: Cmd203Request):
        payload = cls(
            device_status=device.device_status)

        device.update_variables()

        if request.index.get_value() == 0:
            variable = 0
        else:
            variable = 1

        payload.index.set_value(request.index.get_value())
        payload.units.set_value(device.device_variables[variable].units.get_value())
        payload.value.set_value(device.device_variables[variable].value.get_value())
        payload.status.set_value(device.device_variables[variable].status.get_value())
        payload.max.set_value(device.device_variables[variable].max_seen.get_value())
        payload.min.set_value(device.device_variables[variable].min_seen.get_value())

        payload.time.set_value('\0' * 50)
        return payload

@dataclass
class Cmd216Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()
    reserved_1: U32 = U32()
    reserved_2: U32 = U32()
    reserved_3: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd217Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd218Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd220Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()
    reserved_1: U32 = U32()
    reserved_2: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd222Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    reserved_0: U32 = U32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status)


@dataclass
class Cmd230Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    lin_x: F32Array = F32Array(10)
    lin_y: F32Array = F32Array(10)
    kp_x: F32Array = F32Array(5)
    kp_y: F32Array = F32Array(5)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            lin_x=F32Array(10, device.waveform_lin_x),
            lin_y=F32Array(10, device.waveform_lin_y),
            kp_x=F32Array(5, device.waveform_kp_x),
            kp_y=F32Array(5, device.waveform_kp_y))


@dataclass
class Cmd231Request(PayloadSequence):
    lin_x: F32Array = F32Array(10)
    lin_y: F32Array = F32Array(10)
    kp_x: F32Array = F32Array(5)
    kp_y: F32Array = F32Array(5)


@dataclass
class Cmd231Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    lin_x: F32Array = F32Array(10)
    lin_y: F32Array = F32Array(10)
    kp_x: F32Array = F32Array(5)
    kp_y: F32Array = F32Array(5)

    @classmethod
    def create(cls, device: HartDevice, request: Cmd231Request):
        device.waveform_lin_x = request.lin_x.get_value()
        device.waveform_lin_y = request.lin_y.get_value()
        device.waveform_kp_x = request.kp_x.get_value()
        device.waveform_kp_y = request.kp_y.get_value()
        return cls(
            device_status=device.device_status,
            lin_x=F32Array(10, device.waveform_lin_x),
            lin_y=F32Array(10, device.waveform_lin_y),
            kp_x=F32Array(5, device.waveform_kp_x),
            kp_y=F32Array(5, device.waveform_kp_y))


@dataclass
class Cmd232Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    sen_x: F32Array = F32Array(10)
    sen_y: F32Array = F32Array(10)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            sen_x=F32Array(10, device.waveform_sen_x),
            sen_y=F32Array(10, device.waveform_sen_y))


@dataclass
class Cmd233Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    yt: F32Array = F32Array(20)
    ro_yt: F32Array = F32Array(20)

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            yt=F32Array(20, device.waveform_yt),
            ro_yt=F32Array(20, device.waveform_ro_yt))


@dataclass
class Cmd234Request(PayloadSequence):
    yt: F32Array = F32Array(20)


@dataclass
class Cmd234Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    yt: F32Array = F32Array(20)

    @classmethod
    def create(cls, device: HartDevice, request: Cmd234Request):
        device.waveform_yt = request.yt.get_value()
        return cls(
            device_status=device.device_status,
            yt=F32Array(20, device.waveform_yt))


@dataclass
class Cmd235Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    hi_alarm: F32 = F32()
    lo_alarm: F32 = F32()
    marker_1: F32 = F32()
    marker_2: F32 = F32()
    initialized: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice):
        return cls(
            device_status=device.device_status,
            hi_alarm=F32(device.waveform_hi_alarm),
            lo_alarm=F32(device.waveform_lo_alarm),
            marker_1=F32(device.waveform_marker_1),
            marker_2=F32(device.waveform_marker_2),
            initialized=F32(device.waveform_initialized))


@dataclass
class Cmd236Request(PayloadSequence):
    hi_alarm: F32 = F32()
    lo_alarm: F32 = F32()
    marker_1: F32 = F32()
    marker_2: F32 = F32()
    initialized: F32 = F32()


@dataclass
class Cmd236Reply(PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    hi_alarm: F32 = F32()
    lo_alarm: F32 = F32()
    marker_1: F32 = F32()
    marker_2: F32 = F32()
    initialized: F32 = F32()

    @classmethod
    def create(cls, device: HartDevice, request: Cmd236Request):
        device.waveform_hi_alarm = request.hi_alarm.get_value()
        device.waveform_lo_alarm = request.lo_alarm.get_value()
        device.waveform_marker_1 = request.marker_1.get_value()
        device.waveform_marker_2 = request.marker_2.get_value()
        device.waveform_initialized = request.initialized.get_value()
        return cls(
            device_status=device.device_status,
            hi_alarm=F32(device.waveform_hi_alarm),
            lo_alarm=F32(device.waveform_lo_alarm),
            marker_1=F32(device.waveform_marker_1),
            marker_2=F32(device.waveform_marker_2),
            initialized=F32(device.waveform_initialized))


@dataclass
class ErrorReply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()

    @classmethod
    def create(cls, device: HartDevice, response_code: U8):
        return cls(
            device_status=device.device_status,
            response_code=response_code)


@dataclass
class Cmd31Request (PayloadSequence):
    extended_command_number: U16 = U16()
    request_data: GreedyU8Array = GreedyU8Array()


@dataclass
class Cmd31Reply (PayloadSequence):
    response_code: U8 = U8()
    device_status: U8 = U8()
    extended_command_number: U16 = U16()
    response_data: GreedyU8Array = GreedyU8Array()

    @classmethod
    def create(cls,
               device: HartDevice,
               response_code: U8,
               extended_command_number: U16,
               response_data: GreedyU8Array):
        return cls(
            device_status=device.device_status,
            response_code=response_code,
            extended_command_number=extended_command_number,
            response_data=response_data)
