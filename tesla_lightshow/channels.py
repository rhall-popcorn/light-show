"""Tesla single-vehicle light-show channel map and command-byte encoding.

The 48-channel order below is the authoritative ordering taken from the
``NodeNames`` attribute of ``Tesla Model S.xmodel`` in the official xLights
show folder (``xlights/tesla_xlights_show_folder.zip``).  xLights assigns FSEQ
channels in exactly this node order, so a generated ``.fseq`` must follow it.

There are 46 named nodes (indices 0-45).  A single-vehicle FSEQ has 48
channels; indices 46 and 47 are unused padding and are always left at 0.

Command bytes
-------------
Each channel byte in a frame is a *command code*, not a raw brightness, and is
interpreted by the car.  The codes mirror the xLights effect-brightness table
in the project README ("Light Channels with Brightness Control"):

    byte = round(percent / 100 * 255)

* Boolean lights only ever use OFF (0) or ON (255).
* Ramping-capable lights (mainly the main-beam headlights) additionally accept
  the ramp codes below.  On cars that do not support ramping, any value above
  ~50% reads as ON and below reads as OFF, so the codes degrade gracefully and
  the show stays broadly compatible across Model S/3/X/Y and Cybertruck.
"""

from __future__ import annotations

from enum import IntEnum


# --- Command-byte codes -----------------------------------------------------

class Cmd(IntEnum):
    """Channel command codes (see module docstring)."""

    OFF = 0            # turn off, instant            (0%)
    OFF_500 = 26       # turn off, 500 ms ramp        (10%)
    OFF_1000 = 51      # turn off, 1000 ms ramp       (20%)
    OFF_2000 = 76      # turn off, 2000 ms ramp       (30%)
    ON_500 = 178       # turn on, 500 ms ramp         (70%)
    ON_1000 = 204      # turn on, 1000 ms ramp        (80%)
    ON_2000 = 230      # turn on, 2000 ms ramp        (90%)
    ON = 255           # turn on, instant             (100%)


# --- Channel order (index == FSEQ channel) ----------------------------------

CHANNEL_COUNT = 48  # single-vehicle FSEQ width (46 named + 2 padding)

CHANNELS: list[str] = [
    "Left Outer Main Beam",    # 0
    "Right Outer Main Beam",   # 1
    "Left Inner Main Beam",    # 2
    "Right Inner Main Beam",   # 3
    "Left Signature",          # 4
    "Right Signature",         # 5
    "Left Channel 4",          # 6
    "Right Channel 4",         # 7
    "Left Channel 5",          # 8
    "Right Channel 5",         # 9
    "Left Channel 6",          # 10
    "Right Channel 6",         # 11
    "Left Front Turn",         # 12
    "Right Front Turn",        # 13
    "Left Front Fog",          # 14
    "Right Front Fog",         # 15
    "Left Aux Park",           # 16
    "Right Aux Park",          # 17
    "Left Side Marker",        # 18
    "Right Side Marker",       # 19
    "Left Side Repeater",      # 20
    "Right Side Repeater",     # 21
    "Left Rear Turn",          # 22
    "Right Rear Turn",         # 23
    "Brake Lights",            # 24
    "Left Tail",               # 25
    "Right Tail",              # 26
    "Reverse Lights",          # 27
    "Rear Fog Lights",         # 28
    "License Plate",           # 29
    "Left Falcon Door",        # 30
    "Right Falcon Door",       # 31
    "Left Front Door",         # 32
    "Right Front Door",        # 33
    "Left Mirror",             # 34
    "Right Mirror",            # 35
    "Left Front Window",       # 36
    "Left Rear Window",        # 37
    "Right Front Window",      # 38
    "Right Rear Window",       # 39
    "Liftgate",                # 40
    "Left Front Door Handle",  # 41
    "Left Rear Door Handle",   # 42
    "Right Front Door Handle", # 43
    "Rear Rear Door Handle",   # 44
    "Charge Port",             # 45
]

# name -> channel index
INDEX: dict[str, int] = {name: i for i, name in enumerate(CHANNELS)}


def ch(name: str) -> int:
    """Return the channel index for a channel name (raises if unknown)."""
    return INDEX[name]


def pair(base: str) -> list[int]:
    """Return ``[Left X, Right X]`` indices for a symmetric light name.

    Example: ``pair("Outer Main Beam")`` -> indices of Left/Right Outer Main Beam.
    """
    return [INDEX[f"Left {base}"], INDEX[f"Right {base}"]]


# --- Convenient light groups (all present, in spirit, across S/3/X/Y) -------
# These intentionally use lights that exist on essentially every supported
# vehicle so the show looks good no matter the model.

OUTER_MAIN_BEAM = pair("Outer Main Beam")
INNER_MAIN_BEAM = pair("Inner Main Beam")
HEADLIGHTS = OUTER_MAIN_BEAM + INNER_MAIN_BEAM          # ramping-capable
SIGNATURE = pair("Signature")
FRONT_TURN = pair("Front Turn")
FRONT_FOG = pair("Front Fog")
AUX_PARK = pair("Aux Park")
SIDE_MARKER = pair("Side Marker")
SIDE_REPEATER = pair("Side Repeater")
REAR_TURN = pair("Rear Turn")
TURN_SIGNALS = FRONT_TURN + REAR_TURN

TAILS = [INDEX["Left Tail"], INDEX["Right Tail"]]
BRAKE = [INDEX["Brake Lights"]]
REAR = TAILS + BRAKE + REAR_TURN + [INDEX["License Plate"]]

LEFT_SIDE = [INDEX[n] for n in CHANNELS[:46] if n.startswith("Left ")]
RIGHT_SIDE = [INDEX[n] for n in CHANNELS[:46] if n.startswith("Right ")]

# A satisfying "everything on the exterior" flash, biased to lights common to
# all vehicles.  Closures and handles/windows are deliberately excluded.
ALL_FLASH = (
    HEADLIGHTS + SIGNATURE + FRONT_TURN + FRONT_FOG + AUX_PARK
    + SIDE_MARKER + SIDE_REPEATER + REAR_TURN + TAILS + BRAKE
    + [INDEX["License Plate"]]
)

# Channels that meaningfully support ramp codes on most vehicles.
RAMPING = set(HEADLIGHTS)
