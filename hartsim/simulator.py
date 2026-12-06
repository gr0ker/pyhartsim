"""Routes a request frame to a simulated device and builds its reply frame."""
from typing import Iterable

from .commands import handle_request
from .devices import HartDevice
from .framingutils import FrameType, HartFrame


class Simulator:
    def __init__(self, devices: Iterable[HartDevice]):
        self.devices = list(devices)

    def by_polling_address(self, polling_address: int) -> HartDevice | None:
        return next((d for d in self.devices
                     if d.polling_address.get_value() == polling_address), None)

    def find(self, request: HartFrame) -> tuple[HartDevice | None, str]:
        """The addressed device, or None and why nobody answers."""
        if request.is_long_address:
            device = next((d for d in self.devices
                           if d.long_address == request.long_address), None)
            if device is None:
                return None, f'Long address 0x{request.long_address:010X} does not match'
        else:
            device = self.by_polling_address(request.short_address)
            if device is None:
                return None, f'Polling address {request.short_address} does not match'
        return device, ''

    def reply(self, request: HartFrame) -> tuple[HartFrame | None, str]:
        """The reply frame, or None and why the line stays silent. A silent
        device does not even see the request; a cut reply keeps the first
        bytes of the data (response code and device status first), the byte
        count and the checksum are computed for the shortened data."""
        device, status = self.find(request)
        if device is None:
            return None, status
        if device.is_silent:
            return None, f'#{device.polling_address.get_value()} is silent'
        data = handle_request(device,
                              request.command_number,
                              request.data,
                              request.is_primary_master)
        note = ''
        length = device.reply_lengths.get(request.command_number)
        if length is not None and length < len(data):
            note = f'cut from {len(data)} to {length} bytes'
            data = data[:length]
        reply = HartFrame(FrameType.ACK,
                          request.command_number,
                          request.is_long_address,
                          device.polling_address.get_value(),
                          device.long_address,
                          request.is_primary_master,
                          device.is_burst_mode,
                          bytearray(data))
        return reply, note
