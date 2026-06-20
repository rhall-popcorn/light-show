#!/usr/bin/env python3
"""Build the Van Halen "Jump" Tesla light show.

Examples:
    # No audio needed -- uses a fixed 129.7 BPM grid:
    python build_jump.py

    # Sync to your own legally-obtained audio (after running beat detection):
    python beats/detect_beats.py LightShow/lightshow.mp3
    python build_jump.py --beats beats.json --xsq

Outputs LightShow/lightshow.fseq (and optionally LightShow/lightshow.xsq),
then validates the result with the repo's validator.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# Make sibling packages importable when run from anywhere.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tesla_lightshow.fseq import FseqWriter
from tesla_lightshow.xsq import write_xsq
from shows import jump

STEP_MS = 20
OUT_DIR = "LightShow"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate the Jump light show")
    p.add_argument("--beats", help="beats.json from beats/detect_beats.py")
    p.add_argument("--bpm", type=float, default=jump.DEFAULT_BPM,
                   help="tempo for the fixed grid fallback")
    p.add_argument("--duration", type=float, default=None,
                   help="show length in seconds (defaults to song/beats length)")
    p.add_argument("--xsq", action="store_true",
                   help="also write an xLights .xsq for refinement")
    p.add_argument("--out", default=OUT_DIR, help="output directory")
    args = p.parse_args(argv)

    if args.beats:
        with open(args.beats) as f:
            data = json.load(f)
        beats = data["beats"]
        downbeats = data.get("downbeats") or beats[::4]
        duration = args.duration or data.get("duration") or (beats[-1] + 2)
        src = f"{args.beats} (~{data.get('tempo', args.bpm):.1f} BPM)"
    else:
        duration = args.duration or jump.DEFAULT_DURATION
        beats, downbeats = jump.fixed_grid(args.bpm, duration)
        src = f"fixed grid @ {args.bpm:.1f} BPM"

    tl = jump.build_show(beats, downbeats, duration, bpm=args.bpm, step_ms=STEP_MS)
    matrix = tl.render()
    frame_count = tl.frame_count

    os.makedirs(args.out, exist_ok=True)
    fseq_path = os.path.join(args.out, "lightshow.fseq")
    writer = FseqWriter(channel_count=48, step_ms=STEP_MS)
    writer.load_matrix(matrix)
    writer.write(fseq_path)

    print(f"Source : {src}")
    print(f"Wrote  : {fseq_path}  ({frame_count} frames, {STEP_MS} ms, "
          f"{frame_count * STEP_MS / 1000:.1f}s)")

    if args.xsq:
        xsq_path = os.path.join(args.out, "lightshow.xsq")
        write_xsq(xsq_path, matrix, frame_count, STEP_MS, duration)
        print(f"Wrote  : {xsq_path}")

    # Validate with the repo's own validator.
    try:
        from validator import validate
        with open(fseq_path, "rb") as f:
            res = validate(f)
        print(f"Valid  : {res.frame_count} frames, step {res.step_time} ms, "
              f"duration {res.duration_s:.1f}s, 48 channels OK")
    except Exception as e:  # pragma: no cover - validator import/runtime issues
        print(f"WARNING: validation step failed: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
