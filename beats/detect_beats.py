"""Optional beat/onset detection for syncing a show to a real audio file.

Requires ``librosa`` (see ../requirements.txt).  Produces a ``beats.json`` that
``build_jump.py`` can consume.  If you don't have librosa or an audio file,
the build falls back to a fixed-tempo grid, so this step is optional.

Usage:
    python beats/detect_beats.py LightShow/lightshow.mp3 [-o beats.json]
"""

from __future__ import annotations

import argparse
import json
import sys


def detect(audio_path: str) -> dict:
    import librosa  # imported lazily so the rest of the toolkit needs no deps

    y, sr = librosa.load(audio_path, sr=None, mono=True)
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, units="frames")
    beats = librosa.frames_to_time(beat_frames, sr=sr).tolist()
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr, units="frames")
    onsets = librosa.frames_to_time(onset_frames, sr=sr).tolist()
    # Treat every 4th beat as a downbeat (Jump is in 4/4).
    downbeats = beats[::4]
    return {
        "tempo": float(tempo),
        "duration": duration,
        "beats": [round(b, 4) for b in beats],
        "downbeats": [round(b, 4) for b in downbeats],
        "onsets": [round(o, 4) for o in onsets],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Detect beats for a light show")
    p.add_argument("audio", help="path to .mp3/.wav")
    p.add_argument("-o", "--out", default="beats.json", help="output json path")
    args = p.parse_args(argv)

    try:
        data = detect(args.audio)
    except ImportError:
        print("librosa is not installed. Run: pip install -r requirements.txt", file=sys.stderr)
        return 1

    with open(args.out, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Detected tempo ~{data['tempo']:.1f} BPM, {len(data['beats'])} beats, "
          f"{len(data['onsets'])} onsets over {data['duration']:.1f}s -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
