import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


def _default_port() -> str:
    """Serial port name: HARTSIM_PORT env var overrides the default."""
    return os.environ.get("HARTSIM_PORT", "COM2")


@dataclass
class Configuration:
    port: str = field(default_factory=_default_port)

    @property
    def control_dir(self) -> Path:
        """Directory of the control input (hartsim.control) of the simulator
        on this port: HARTSIM_CONTROL_DIR, else hartsim-control-<port> in the
        temp directory."""
        configured = os.environ.get("HARTSIM_CONTROL_DIR")
        if configured:
            return Path(configured)
        name = re.sub(r'[^A-Za-z0-9]+', '-', self.port).strip('-')
        return Path(tempfile.gettempdir()) / f'hartsim-control-{name}'
