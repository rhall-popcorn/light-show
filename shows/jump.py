"""Choreography for Van Halen - "Jump" (single-vehicle Tesla light show).

Hybrid design: a steady on-beat pulse layered with hand-authored accents that
follow the song's structure (iconic synth intro, verses, the "might as well
JUMP!" chorus hits, the keyboard and guitar solos, and the outro).

Most patterns are driven by a beat grid, so the show self-adjusts whether the
grid comes from real beat detection (``beats.json``) or the fixed-tempo
fallback.  Section boundaries below are in SECONDS and are easy to nudge to
match your exact copy of the track.

Album single is ~4:04 at ~129.7 BPM.  All timings are approximate starting
points -- tweak SECTIONS to taste, then re-run build_jump.py.
"""

from __future__ import annotations

from tesla_lightshow.channels import (
    ALL_FLASH, AUX_PARK, BRAKE, Cmd, FRONT_FOG, FRONT_TURN, HEADLIGHTS,
    INNER_MAIN_BEAM, OUTER_MAIN_BEAM, REAR_TURN, SIDE_MARKER, SIDE_REPEATER,
    SIGNATURE, TAILS, pair,
)
from tesla_lightshow.effects import Timeline

DEFAULT_BPM = 129.7
DEFAULT_DURATION = 244.0  # ~4:04

# Section boundaries in seconds (start of each section).
SECTIONS = {
    "intro":         0.0,    # the famous synth riff, building
    "verse1":       24.0,    # "I get up, and nothing gets me down"
    "prechorus1":   49.0,    # "Ah, can't you see me standing here"
    "chorus1":      56.0,    # "Might as well jump!"
    "verse2":       72.0,
    "chorus2":      96.0,
    "keyboard_solo":112.0,   # synth solo
    "guitar_solo":  150.0,   # Eddie's solo
    "chorus_out":   175.0,   # repeated "might as well jump"
    "outro":        230.0,
}


def fixed_grid(bpm: float, duration: float) -> tuple[list[float], list[float]]:
    """Return (beats, downbeats) for a constant-tempo 4/4 grid."""
    beat = 60.0 / bpm
    n = int(duration / beat) + 1
    beats = [round(i * beat, 4) for i in range(n)]
    downbeats = beats[::4]
    return beats, downbeats


def _within(times: list[float], t0: float, t1: float) -> list[float]:
    return [t for t in times if t0 <= t < t1]


def build_show(beats: list[float], downbeats: list[float],
               duration: float, bpm: float = DEFAULT_BPM,
               step_ms: int = 20) -> Timeline:
    """Build the full Jump timeline and return it ready to render."""
    tl = Timeline(duration, step_ms=step_ms)
    s = SECTIONS
    beat = 60.0 / bpm

    L_outer, R_outer = OUTER_MAIN_BEAM
    L_inner, R_inner = INNER_MAIN_BEAM
    L_turn_f, R_turn_f = FRONT_TURN
    L_rep, R_rep = SIDE_REPEATER
    L_mark, R_mark = SIDE_MARKER
    left_all = [L_outer, L_inner, L_turn_f, FRONT_FOG[0], L_mark, L_rep, AUX_PARK[0]]
    right_all = [R_outer, R_inner, R_turn_f, FRONT_FOG[1], R_mark, R_rep, AUX_PARK[1]]

    # --- INTRO: the iconic synth riff ------------------------------------
    # Long graceful ramps on the main beams that swell with the chords, with
    # a left/right bounce on the turn signals to mark the riff.
    intro_db = _within(downbeats, s["intro"], s["verse1"])
    for i, t in enumerate(intro_db):
        target = HEADLIGHTS if i % 2 == 0 else INNER_MAIN_BEAM
        tl.ramp(target, t, beat * 2, Cmd.ON_1000)
    # Turn-signal bounce on the off-beats to give the riff some motion.
    tl.alternate([L_turn_f], [R_turn_f],
                 _within(beats, s["intro"] + 8, s["verse1"]), width=0.18)

    # --- VERSE 1: restrained, keep the groove ----------------------------
    _verse(tl, beats, s["verse1"], s["prechorus1"], left_all, right_all)

    # --- PRE-CHORUS 1: build tension -------------------------------------
    _build(tl, beats, s["prechorus1"], s["chorus1"], beat)

    # --- CHORUS 1: full-car hits on "JUMP!" ------------------------------
    _chorus(tl, beats, downbeats, s["chorus1"], s["verse2"])

    # --- VERSE 2 ----------------------------------------------------------
    _verse(tl, beats, s["verse2"], s["chorus2"], left_all, right_all)

    # --- CHORUS 2 ---------------------------------------------------------
    _chorus(tl, beats, downbeats, s["chorus2"], s["keyboard_solo"])

    # --- KEYBOARD SOLO: shimmering side-to-side chase ---------------------
    ks = _within(beats, s["keyboard_solo"], s["guitar_solo"])
    tl.chase([[L_outer], [L_inner], [R_inner], [R_outer]], ks, width=0.14)
    # Sparkle the side repeaters on the half-beat.
    tl.flashes(SIDE_REPEATER, _eighths(ks, beat), width=0.07)

    # --- GUITAR SOLO: Eddie shredding -> fast, energetic -----------------
    gs = _within(beats, s["guitar_solo"], s["chorus_out"])
    tl.flashes(ALL_FLASH, _eighths(gs, beat), width=0.06)
    # Strobe the headlights a touch harder on the downbeats.
    tl.flashes(HEADLIGHTS, _within(downbeats, s["guitar_solo"], s["chorus_out"]),
               width=0.10)

    # --- OUTRO CHORUSES: biggest hits ------------------------------------
    _chorus(tl, beats, downbeats, s["chorus_out"], s["outro"], big=True)

    # --- OUTRO: long fade-out --------------------------------------------
    tl.ramp(HEADLIGHTS, s["outro"], duration - s["outro"], Cmd.ON_2000)
    tl.flashes(ALL_FLASH, _within(downbeats, s["outro"], duration), width=0.20)

    return tl


# --- section helpers --------------------------------------------------------

def _eighths(beats_in: list[float], beat: float) -> list[float]:
    """Insert an off-beat between each pair of beats (eighth-note grid)."""
    out: list[float] = []
    for t in beats_in:
        out.append(t)
        out.append(round(t + beat / 2, 4))
    return out


def _verse(tl: Timeline, beats: list[float], t0: float, t1: float,
           left_all, right_all) -> None:
    """Verses: gentle left/right alternation on the downbeat feel."""
    bts = _within(beats, t0, t1)
    tl.alternate(left_all, right_all, bts, width=0.14)
    # Heartbeat on the tails to keep the rear alive.
    tl.flashes(TAILS, bts[::2], width=0.12)


def _build(tl: Timeline, beats: list[float], t0: float, t1: float, beat: float) -> None:
    """Pre-chorus build: accelerating full-front flashes into the chorus."""
    bts = _within(beats, t0, t1)
    front = HEADLIGHTS + FRONT_TURN + SIGNATURE
    tl.flashes(front, _eighths(bts, beat), width=0.07)


def _chorus(tl: Timeline, beats: list[float], downbeats: list[float],
            t0: float, t1: float, big: bool = False) -> None:
    """Chorus: punchy full-car hits on the downbeats ("JUMP!")."""
    width = 0.22 if big else 0.16
    tl.flashes(ALL_FLASH, _within(downbeats, t0, t1), width=width)
    # Backbeat: turn signals + tails on beats 2 and 4.
    bts = _within(beats, t0, t1)
    backbeat = [t for i, t in enumerate(bts) if i % 2 == 1]
    tl.flashes(FRONT_TURN + REAR_TURN + TAILS + BRAKE, backbeat, width=0.12)
