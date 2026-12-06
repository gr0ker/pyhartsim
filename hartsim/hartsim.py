import time

import serial

from .config import Configuration
from .control import ControlInput
from .framingutils import HartFrameBuilder
from .simulator import Simulator
from .stand import create_devices

# How often the control input is looked at while the line is quiet.
CONTROL_PERIOD_S = 0.2


def main():
    config = Configuration()

    port = serial.Serial(config.port,
                         baudrate=1200,
                         parity=serial.PARITY_ODD,
                         bytesize=8,
                         stopbits=1)

    port.flush()
    port.read_all()
    port.dtr = False

    print(f'Listening {config.port}')

    frame_builder = HartFrameBuilder()
    simulator = Simulator(create_devices())
    control = ControlInput(config.control_dir)

    for device in simulator.devices:
        print(f'  Address #{device.polling_address.get_value()}: '
              f'Type=0x{device.expanded_device_type.get_value():04X}, '
              f'ID=0x{device.device_id.get_value():06X}, '
              f'HART {device.universal_revision.get_value()}')
    print(f'Control input: {control.directory} (python -m hartsim.control --help)')

    port.flush()

    next_control = 0.0
    while True:
        if port.in_waiting:
            data = port.read_all()
            if frame_builder.collect(iter(data)):
                request = frame_builder.dequeue()
                print(f'{config.port}    <= {request}')
                reply, note = simulator.reply(request)
                if reply is not None:
                    reply_data = bytearray([0xFF, 0xFF, 0xFF])
                    reply_data.extend(reply.serialize())
                    port.dtr = True
                    port.write(reply_data)
                    port.flush()
                    port.dtr = False
                    suffix = f' ({note})' if note else ''
                    print(f'{config.port} #{reply.short_address} => {reply}{suffix}')
                else:
                    print(f'{config.port} => None ({note})')
        else:
            now = time.monotonic()
            if now >= next_control:
                next_control = now + CONTROL_PERIOD_S
                for line, answer in control.process(simulator):
                    print(f'control: {line}\n{answer}')
            time.sleep(0.01)


if __name__ == '__main__':
    main()
