"""A tiny timeline-based effect engine.

Author a show in seconds; render it to a frame-major byte matrix that
``FseqWriter`` can write.  Effects are simple time windows that hold a command
code on one or more channels.  Overlapping effects on the same channel use
last-write-wins, so place later accents after base patterns.
"""

from __future__ import annotations

from typing import Iterable

from .channels import CHANNEL_COUNT, Cmd

# Recommended minimum visible on/off time (README: 100 ms looks good; < 15 ms
# is invisible).  Used by helpers that synthesize short blinks.
MIN_VISIBLE_S = 0.08


class Timeline:
    """Collects timed channel commands and renders them to a byte matrix."""

    def __init__(self, duration_s: float, step_ms: int = 20):
        self.duration_s = duration_s
        self.step_ms = step_ms
        self.frame_count = int(round(duration_s * 1000 / step_ms)) + 1
        # list of (start_frame, end_frame, channel, value)
        self._events: list[tuple[int, int, int, int]] = []

    # -- time helpers -------------------------------------------------------
    def _frame(self, t: float) -> int:
        return max(0, min(self.frame_count - 1, int(round(t * 1000 / self.step_ms))))

    # -- core primitive -----------------------------------------------------
    def hold(self, channels: Iterable[int], t: float, dur: float, value: int = Cmd.ON) -> None:
        """Hold ``value`` on ``channels`` from ``t`` for ``dur`` seconds."""
        a = self._frame(t)
        b = self._frame(t + dur)
        if b <= a:
            b = a + 1
        for c in channels:
            self._events.append((a, b, c, int(value)))

    # -- higher-level patterns ---------------------------------------------
    def flash(self, channels: Iterable[int], t: float, width: float = 0.12,
              value: int = Cmd.ON) -> None:
        """A single on/off blink centered on ``t``-ish (starts at ``t``)."""
        self.hold(channels, t, max(width, MIN_VISIBLE_S), value)

    def flashes(self, channels: Iterable[int], times: Iterable[float],
                width: float = 0.12, value: int = Cmd.ON) -> None:
        """Blink ``channels`` at each time in ``times``."""
        for t in times:
            self.flash(channels, t, width, value)

    def chase(self, groups: list[Iterable[int]], times: Iterable[float],
              width: float = 0.12, value: int = Cmd.ON) -> None:
        """Light successive ``groups`` on successive ``times`` (a chase)."""
        groups = list(groups)
        for i, t in enumerate(times):
            self.flash(groups[i % len(groups)], t, width, value)

    def alternate(self, group_a: Iterable[int], group_b: Iterable[int],
                  times: Iterable[float], width: float = 0.12,
                  value: int = Cmd.ON) -> None:
        """Alternate between two groups on each successive time (L/R bounce)."""
        self.chase([group_a, group_b], times, width, value)

    def ramp(self, channels: Iterable[int], t: float, dur: float,
             value: int = Cmd.ON_1000) -> None:
        """Hold a ramp command (e.g. ``Cmd.ON_2000``) across ``dur`` seconds."""
        self.hold(channels, t, dur, value)

    # -- rendering ----------------------------------------------------------
    def render(self) -> bytearray:
        matrix = bytearray(self.frame_count * CHANNEL_COUNT)
        for a, b, c, v in self._events:
            base = c
            for fr in range(a, min(b, self.frame_count)):
                matrix[fr * CHANNEL_COUNT + base] = v
        return matrix
