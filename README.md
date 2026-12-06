# PyHartSim [![HART](https://github.com/gr0ker/pyhartsim/actions/workflows/hartsim.yml/badge.svg)](https://github.com/gr0ker/pyhartsim/actions/workflows/hartsim.yml)

Python [HART](https://en.wikipedia.org/wiki/Highway_Addressable_Remote_Transducer_Protocol) device simulator package.

## Setup

Install all dependencies:

```sh
make init
```

## Configure

The serial port defaults to `COM2`. Override it with the `HARTSIM_PORT`
environment variable (both simulators), or edit the default in `hartsim/config.py`:

```py
@dataclass
class Configuration:
    port: str = field(default_factory=_default_port)  # HARTSIM_PORT or COM2
```

## Run

Run the device simulator:

```sh
python -m hartsim.hartsim
```

### Devices

| Polling address | Device | HART | Purpose |
|---|---|---|---|
| 0 | 0x0099/0x9972 rev 7 | 7 | DD 9972.07.02; PV = totalizer with the manufacturer unit 242 |
| 1 | 0x26/0x06 rev 9 | 5 | DD 0006.09.06 |
| 2 | 0x00F9/0xF9F5 rev 3 | 7 | sample test DD, waveforms |
| 3 | 0x99/0xF0 rev 1 | 5 | no own DD: opened by the common DD 0082 |
| 4 | 0x0099/0x99F7 rev 1 | 7 | no own DD: opened by the common DD F982 |

They are defined in `hartsim/stand.py`.

### Configuration Changed

Every device keeps the Configuration Changed flag (bit 6 of the device status)
separately for the primary and the secondary master. Command 51 sets both flags
and increments the configuration change counter (a selection the device has no
slot for is refused with response code 2); command 38 resets the flag of
the master that sent it (a counter mismatch answers response code 9 and keeps
the flag). A device built with `supports_cmd38=False` answers command 38 with
response code 64.

### Control input: second master and faults

A running simulator watches a control directory (`hartsim-control-<port>` in the
temp directory, or `HARTSIM_CONTROL_DIR`). Send it commands with:

```sh
python -m hartsim.control [--port COM2] COMMAND [ARGS...]
```

| Command | Effect |
|---|---|
| `status` | every device: PV..QV assignment, counter, flags, faults |
| `assign ADDR PV SV TV QV` | command 51 from the secondary master |
| `send ADDR CMD [BYTE ...]` | any command from the secondary master, e.g. `send 0 38 0 1` |
| `silent ADDR` / `answer ADDR` | the device stops / resumes answering |
| `cut ADDR CMD BYTES` | replies to `CMD` keep only their first `BYTES` data bytes |
| `cut ADDR CMD off` | full replies to `CMD` again |

`ADDR` is the polling address. A cut reply is a valid frame: the byte count and
the checksum are computed for the shortened data. `BYTES` counts the response
code and the device status: a command 3 reply is 26 bytes, it ends on an element
boundary at 2, 6, 11, 16 and 21 bytes (a short reply) and inside an element at
any other length (a cut reply). The exit code is 0 on success, 1 when the
simulator refused the command, 2 when no simulator answered.

## Log-Based Simulation

Replay responses from a captured HART communication log file:

```sh
python -m hartsim.logsim path/to/logfile.log [--port COM2]
```

The log simulator parses request/response pairs from log files (raw hex and FDI
structured text formats are auto-detected, including extended commands >255 which
are replayed as command-31 wrapper frames) and matches incoming requests exactly
(after stripping preambles). If multiple responses exist for the same request,
they are returned in round-robin order. Requests not present in the log first fall
back to a match by command number, otherwise get no reply at all.
