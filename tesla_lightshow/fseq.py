"""Minimal writer for Tesla-compatible FSEQ v2 (uncompressed) files.

The format is intentionally tiny: a fixed 32-byte standard header, an 8-byte
unique id, then ``frame_count * channel_count`` bytes of channel data laid out
frame-major (all channels for frame 0, then all channels for frame 1, ...).

Verified against ``examples/.../lightshow.fseq`` and the repo's ``validator.py``:
magic ``PSEQ``, channel-data offset >= 24, channel_count in {48, 200},
compression type 0, step_time >= 15 ms.
"""

from __future__ import annotations

import struct
import time

MAGIC = b"PSEQ"
STANDARD_HEADER_LEN = 32
# 32-byte standard header + 8-byte unique id, rounded already to a multiple of 4.
DATA_OFFSET = 40


class FseqWriter:
    """Accumulates a frame matrix and writes a valid FSEQ v2 uncompressed file."""

    def __init__(self, channel_count: int = 48, step_ms: int = 20, frame_count: int = 0):
        if step_ms < 15:
            raise ValueError("step_ms must be >= 15 ms (car requirement)")
        if channel_count not in (48, 200):
            raise ValueError("channel_count must be 48 (single) or 200 (cross-vehicle)")
        self.channel_count = channel_count
        self.step_ms = step_ms
        self._frames = bytearray()
        if frame_count:
            self.set_frame_count(frame_count)

    @property
    def frame_count(self) -> int:
        return len(self._frames) // self.channel_count

    def set_frame_count(self, n: int) -> None:
        """Resize the matrix to ``n`` frames (new frames are all OFF / 0)."""
        self._frames = bytearray(n * self.channel_count)

    def set(self, frame: int, channel: int, value: int) -> None:
        if not 0 <= value <= 255:
            raise ValueError(f"value {value} out of range 0..255")
        self._frames[frame * self.channel_count + channel] = value

    def load_matrix(self, matrix: bytearray) -> None:
        """Load a pre-built frame-major byte matrix."""
        if len(matrix) % self.channel_count:
            raise ValueError("matrix length is not a multiple of channel_count")
        self._frames = bytearray(matrix)

    def write(self, path: str) -> None:
        frames = self.frame_count
        if frames < 1:
            raise ValueError("need at least one frame")

        header = bytearray(DATA_OFFSET)
        struct.pack_into("<4s", header, 0, MAGIC)
        struct.pack_into("<H", header, 4, DATA_OFFSET)            # channel data offset
        header[6] = 0                                             # minor version
        header[7] = 2                                             # major version
        struct.pack_into("<H", header, 8, STANDARD_HEADER_LEN)   # standard header len
        struct.pack_into("<I", header, 10, self.channel_count)
        struct.pack_into("<I", header, 14, frames)
        header[18] = self.step_ms
        header[19] = 0                                            # flags
        header[20] = 0                                            # compression type (none)
        header[21] = 0                                            # num compression blocks (hi)
        header[22] = 0                                            # num sparse ranges
        header[23] = 0                                            # reserved
        struct.pack_into("<Q", header, 24, int(time.time() * 1000))  # unique id

        with open(path, "wb") as f:
            f.write(header)
            f.write(self._frames)
