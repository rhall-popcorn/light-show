"""Tesla light-show generation toolkit (single-vehicle, 48-channel FSEQ)."""

from .channels import CHANNELS, CHANNEL_COUNT, Cmd, ch, pair, INDEX
from .effects import Timeline
from .fseq import FseqWriter

__all__ = [
    "CHANNELS",
    "CHANNEL_COUNT",
    "Cmd",
    "ch",
    "pair",
    "INDEX",
    "Timeline",
    "FseqWriter",
]
