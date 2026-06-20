"""Emit an xLights ``.xsq`` sequence from a rendered frame matrix.

This lets you open the generated show in xLights (against the official Tesla
show folder) to preview and fine-tune it, then re-export the ``.fseq``.

Effects are placed on per-channel model elements whose names match the node
names of the ``Tesla Model S`` model (e.g. ``Left Outer Main Beam``) -- these
exist as models in the show folder's ``xlights_rgbeffects.xml``.  Each run of a
constant command value on a channel becomes one "On" effect whose brightness
percent encodes the command (100% instant, 90/80/70 = on-ramp, 30/20/10 =
off-ramp), mirroring how xLights itself stores Tesla shows.
"""

from __future__ import annotations

from xml.sax.saxutils import escape

from .channels import CHANNEL_COUNT, CHANNELS

# command byte -> xLights "On" brightness percent
_VALUE_TO_PCT = {255: 100, 230: 90, 204: 80, 178: 70, 76: 30, 51: 20, 26: 10}


def _pct(value: int) -> int:
    return _VALUE_TO_PCT.get(value, round(value / 255 * 100))


def _runs(matrix: bytearray, channel: int, frame_count: int):
    """Yield (start_frame, end_frame, value) for constant nonzero runs."""
    f = 0
    while f < frame_count:
        v = matrix[f * CHANNEL_COUNT + channel]
        if v == 0:
            f += 1
            continue
        start = f
        while f < frame_count and matrix[f * CHANNEL_COUNT + channel] == v:
            f += 1
        yield start, f, v


def write_xsq(path: str, matrix: bytearray, frame_count: int, step_ms: int,
              duration_s: float, media_file: str = "lightshow.mp3") -> None:
    # Build the EffectDB: index 0 is the empty (100%) "On" effect; others are
    # one per distinct brightness percent we actually use.
    effectdb = ["<Effect></Effect>"]  # ref 0 == 100%
    pct_to_ref = {100: 0}

    # Build per-element effect XML.
    next_id = 0
    elements_xml: list[str] = []
    display_xml: list[str] = []

    for channel, name in enumerate(CHANNELS):
        runs = list(_runs(matrix, channel, frame_count))
        display_xml.append(
            f'    <Element collapsed="0" type="model" name="{escape(name)}" visible="1"/>'
        )
        if not runs:
            elements_xml.append(
                f'    <Element type="model" name="{escape(name)}">\n'
                f'      <EffectLayer/>\n'
                f'    </Element>'
            )
            continue
        effects = []
        for start, end, value in runs:
            pct = _pct(value)
            if pct not in pct_to_ref:
                pct_to_ref[pct] = len(effectdb)
                effectdb.append(
                    f"<Effect>E_TEXTCTRL_Eff_On_End={pct},"
                    f"E_TEXTCTRL_Eff_On_Start={pct}</Effect>"
                )
            ref = pct_to_ref[pct]
            effects.append(
                f'        <Effect ref="{ref}" name="On" id="{next_id}" '
                f'startTime="{start * step_ms}" endTime="{end * step_ms}" palette="0"/>'
            )
            next_id += 1
        layer = "\n".join(effects)
        elements_xml.append(
            f'    <Element type="model" name="{escape(name)}">\n'
            f'      <EffectLayer>\n{layer}\n      </EffectLayer>\n'
            f'    </Element>'
        )

    effectdb_xml = "\n    ".join(effectdb)
    display_block = "\n".join(display_xml)
    elements_block = "\n".join(elements_xml)
    timing_tags = "\n".join(
        f'    <Tag number="{n}" position="-1"/>' for n in range(10)
    )

    doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<xsequence BaseChannel="0" ChanCtrlBasic="0" ChanCtrlColor="0" FixedPointTiming="1" ModelBlending="true">
  <head>
    <version>2023.20</version>
    <author></author>
    <author-email></author-email>
    <author-website></author-website>
    <song>Jump</song>
    <artist>Van Halen</artist>
    <album></album>
    <MusicURL></MusicURL>
    <comment></comment>
    <sequenceTiming>{step_ms} ms</sequenceTiming>
    <sequenceType>Media</sequenceType>
    <mediaFile>{escape(media_file)}</mediaFile>
    <sequenceDuration>{duration_s:.3f}</sequenceDuration>
    <imageDir/>
  </head>
  <nextid>{next_id}</nextid>
  <Jukebox/>
  <ColorPalettes>
    <ColorPalette>C_BUTTON_Palette1=#FFFFFF,C_CHECKBOX_Palette1=1</ColorPalette>
  </ColorPalettes>
  <EffectDB>
    {effectdb_xml}
  </EffectDB>
  <DisplayElements>
{display_block}
  </DisplayElements>
  <ElementEffects>
{elements_block}
  </ElementEffects>
  <lastView>0</lastView>
  <TimingTags>
{timing_tags}
  </TimingTags>
</xsequence>
"""
    with open(path, "w", encoding="UTF-8") as f:
        f.write(doc)
