# "Jump" (Van Halen) — Tesla Light Show Generator

This generates a single-vehicle Tesla light show choreographed to Van Halen's
**"Jump"**, entirely in Python — no xLights GUI required to produce a runnable
show. You can still open the result in xLights to fine-tune it.

The output is the standard Tesla pair:
`LightShow/lightshow.fseq` + `LightShow/lightshow.mp3`.

## Quick start

```bash
# 1. Generate the show (no audio needed — uses a fixed 129.7 BPM grid)
python build_jump.py

# 2. Validate (also run automatically by build_jump.py)
python validator.py LightShow/lightshow.fseq
```

That writes `LightShow/lightshow.fseq` (~244 s, 20 ms frames, 48 channels).

### Sync to your own audio (recommended)

"Jump" is copyrighted, so you must supply your own legally-obtained file. Drop it
in as `LightShow/lightshow.mp3` (44.1 kHz), then let beat detection align the
choreography to the actual recording:

```bash
pip install -r requirements.txt          # installs librosa (for this step only)
python beats/detect_beats.py LightShow/lightshow.mp3   # writes beats.json
python build_jump.py --beats beats.json --xsq
```

Without `--beats`, the show uses a constant-tempo grid; with `--beats` it locks
onto the detected beats/downbeats of your file.

## Run it on the car

1. Format a USB drive as exFAT or FAT32 (not NTFS).
2. Create a folder named `LightShow` at the root of the drive.
3. Copy `lightshow.fseq` **and** `lightshow.mp3` into it (names must match).
4. Insert the USB, then in the car: **Toybox → Light Show → Schedule Show**.

See the main `README.md` for full vehicle/firmware requirements.

## Refining in xLights (the "both" workflow)

`build_jump.py --xsq` also writes `LightShow/lightshow.xsq`. To tweak visually:

1. Install xLights and unzip `xlights/tesla_xlights_show_folder.zip`.
2. In xLights: **File → Preferences → Sequences → FSEQ Version = "V2 Uncompressed"**.
3. **File → Select Show Folder** → the unzipped Tesla folder.
4. Open `lightshow.xsq`, set its media to your `lightshow.mp3`, preview/edit, then
   **export to FSEQ** and re-validate.

Effects are placed on per-light model elements (e.g. `Left Outer Main Beam`),
which exist in the Tesla show folder, so the sequence opens cleanly.

## How it's built

| File | Role |
| --- | --- |
| `tesla_lightshow/channels.py` | Authoritative 48-channel order (from `Tesla Model S.xmodel`) + command-byte codes |
| `tesla_lightshow/fseq.py` | FSEQ v2 (uncompressed) writer |
| `tesla_lightshow/effects.py` | Timeline engine (flash / chase / alternate / ramp) |
| `tesla_lightshow/xsq.py` | xLights `.xsq` emitter for refinement |
| `shows/jump.py` | The Jump choreography + `SECTIONS` timing map |
| `beats/detect_beats.py` | Optional librosa beat/onset detection |
| `build_jump.py` | CLI that assembles, writes, and validates the show |

### Tuning the choreography

Section boundaries (intro, verses, choruses, keyboard/guitar solos, outro) live
in `SECTIONS` at the top of `shows/jump.py`, in **seconds**. If your copy of the
track starts or runs slightly differently, nudge those numbers and rebuild.

**Command codes** (each FSEQ byte): boolean lights use `0`/`255`; the main-beam
headlights also use ramp codes (`70/80/90%` on-ramps, `10/20/30%` off-ramps) for
graceful swells. On vehicles without ramping, anything above ~50% reads as ON, so
the show stays broadly compatible across Model S/3/X/Y (and Cybertruck).

> Scope: v1 drives **lights only**. Closures (liftgate/mirror/window/charge-port
> "dance") are intentionally left out until their command codes are confirmed, and
> because they have actuation/thermal limits — see the plan's "Future work".
