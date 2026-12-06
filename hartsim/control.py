"""Control input of the running simulator: a second master and faults
switched on the fly.

The simulator watches a directory (one per serial port); the client drops a
request file there, the simulator runs its lines between two frames, writes
the answers next to it and deletes the request.

    python -m hartsim.control [--port COM2] COMMAND [ARGS...]

ADDR is the polling address of a simulated device.

    status                    every device: PV..QV, counter, flags, faults
    assign ADDR PV SV TV QV   command 51 from the secondary master
    send ADDR CMD [BYTE ...]  any command from the secondary master
    silent ADDR               the device stops answering
    answer ADDR               the device answers again
    cut ADDR CMD BYTES        replies to CMD keep only their first BYTES data
                              bytes (response code and device status included)
    cut ADDR CMD off          full replies to CMD again
"""
import argparse
import os
import sys
import time
from pathlib import Path

from .commands import handle_request
from .config import Configuration
from .devices import HartDevice
from .simulator import Simulator

REQUEST_SUFFIX = '.cmd'
ANSWER_SUFFIX = '.out'
ERROR_PREFIX = 'error: '


class ControlError(Exception):
    pass


class ControlInput:
    """The simulator's side: picks up request files and answers them."""

    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        # Requests left from a previous run must not fault a fresh device set.
        for stale in self.directory.iterdir():
            if stale.suffix in (REQUEST_SUFFIX, ANSWER_SUFFIX, '.tmp'):
                stale.unlink(missing_ok=True)

    def process(self, simulator: Simulator) -> list[tuple[str, str]]:
        """Runs every pending request; returns (line, answer) pairs."""
        done = []
        for request in sorted(self.directory.glob('*' + REQUEST_SUFFIX)):
            try:
                text = request.read_text(encoding='utf-8')
            except OSError:
                continue  # the client is still renaming it; next pass
            answers = []
            for line in text.splitlines():
                if line.strip():
                    answer = execute(simulator, line)
                    answers.append(answer)
                    done.append((line.strip(), answer))
            _write_atomically(request.with_suffix(ANSWER_SUFFIX),
                              '\n'.join(answers) + '\n')
            request.unlink(missing_ok=True)
        return done


def execute(simulator: Simulator, line: str) -> str:
    """Runs one control command; an error comes back as 'error: ...'."""
    try:
        return _execute(simulator, line.split())
    except ControlError as e:
        return ERROR_PREFIX + str(e)
    except Exception as e:  # noqa: BLE001 — a bad line must not stop the shared simulator
        return f'{ERROR_PREFIX}{line.strip()!r} failed: {type(e).__name__}: {e}'


def _execute(simulator: Simulator, words: list[str]) -> str:
    if not words:
        raise ControlError('empty command')
    name, args = words[0].lower(), words[1:]
    if name == 'status':
        _expect(args, 0, 'status')
        return '\n'.join(describe(d) for d in simulator.devices)
    if name == 'assign':
        _expect(args, 5, 'assign ADDR PV SV TV QV')
        device = _device(simulator, args[0])
        return _send(device, 51, [_byte(a) for a in args[1:]])
    if name == 'send':
        if len(args) < 2:
            raise ControlError('usage: send ADDR CMD [BYTE ...]')
        device = _device(simulator, args[0])
        return _send(device, _byte(args[1]), [_byte(a) for a in args[2:]])
    if name in ('silent', 'answer'):
        _expect(args, 1, f'{name} ADDR')
        device = _device(simulator, args[0])
        device.is_silent = name == 'silent'
        return describe(device)
    if name == 'cut':
        _expect(args, 3, 'cut ADDR CMD BYTES|off')
        device = _device(simulator, args[0])
        command = _byte(args[1])
        if args[2].lower() == 'off':
            device.reply_lengths.pop(command, None)
        else:
            device.reply_lengths[command] = _byte(args[2])
        return describe(device)
    raise ControlError(f'unknown command {name!r}')


def _send(device: HartDevice, command: int, data: list[int]) -> str:
    """A request from the secondary master, as if it came over the line."""
    reply = handle_request(device, command, bytearray(data), is_primary_master=False)
    data_hex = ' '.join(f'{b:02X}' for b in reply)
    result = f'#{device.polling_address.get_value()} cmd {command} from the secondary master: {data_hex}'
    if reply and reply[0] != 0:
        raise ControlError(f'{result} (response code {reply[0]})')
    return f'{result}\n{describe(device)}'


def describe(device: HartDevice) -> str:
    def yes(flag: bool) -> str:
        return 'yes' if flag else 'no'

    assignment = ' '.join(str(s.get_value()) for s in (
        device.pv_selection, device.sv_selection,
        device.tv_selection, device.qv_selection))
    cuts = ', '.join(f'cmd {c} to {n} bytes'
                     for c, n in sorted(device.reply_lengths.items())) or 'none'
    return (f'#{device.polling_address.get_value()} '
            f'0x{device.expanded_device_type.get_value():04X} '
            f'HART {device.universal_revision.get_value()} '
            f'rev {device.device_revision.get_value()} '
            f'{device.hart_tag.get_value().strip()!r}: '
            f'PV..QV {assignment}, '
            f'counter {device.config_change_counter.get_value()}, '
            f'config changed PRI {yes(device.config_changed_primary)} '
            f'SEC {yes(device.config_changed_secondary)}, '
            f'{"silent" if device.is_silent else "answers"}, '
            f'cut {cuts}')


def _expect(args: list[str], count: int, usage: str):
    if len(args) != count:
        raise ControlError(f'usage: {usage}')


def _byte(text: str) -> int:
    try:
        value = int(text, 0)
    except ValueError:
        raise ControlError(f'not a number: {text!r}') from None
    if not 0 <= value <= 0xFF:
        raise ControlError(f'out of 0..255: {text!r}')
    return value


def _device(simulator: Simulator, address: str) -> HartDevice:
    device = simulator.by_polling_address(_byte(address))
    if device is None:
        raise ControlError(f'no device at polling address {address}')
    return device


def _write_atomically(path: Path, text: str):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(text, encoding='utf-8')
    os.replace(temporary, path)


def send_request(directory: Path, line: str, timeout: float) -> str:
    """The client's side: drops the request, waits for the answer."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = f'{time.time_ns()}-{os.getpid()}'
    request = directory / (stem + REQUEST_SUFFIX)
    answer = directory / (stem + ANSWER_SUFFIX)
    _write_atomically(request, line + '\n')
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if answer.exists():
            text = answer.read_text(encoding='utf-8')
            answer.unlink(missing_ok=True)
            return text.rstrip('\n')
        time.sleep(0.05)
    request.unlink(missing_ok=True)
    raise TimeoutError(f'no answer in {timeout:g} s from a simulator '
                       f'watching {directory} — is python -m hartsim.hartsim running on this port?')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='python -m hartsim.control',
        description='Control a running python -m hartsim.hartsim.',
        epilog=__doc__.split('\n\n', 2)[2],
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', default=None,
                        help='serial port of the simulator (default: HARTSIM_PORT env var or COM2)')
    parser.add_argument('--timeout', type=float, default=5.0,
                        help='seconds to wait for the answer (default 5)')
    parser.add_argument('command', nargs=argparse.REMAINDER,
                        help='control command and its arguments')
    args = parser.parse_args(argv)
    if not args.command:
        parser.error('a command is required')
    config = Configuration() if args.port is None else Configuration(port=args.port)
    try:
        answer = send_request(config.control_dir, ' '.join(args.command), args.timeout)
    except TimeoutError as e:
        print(e, file=sys.stderr)
        return 2
    print(answer)
    return 1 if answer.startswith(ERROR_PREFIX) else 0


if __name__ == '__main__':
    sys.exit(main())
