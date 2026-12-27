# Build a cut

Use Python 3.10+ for the CSV planner. To render, install Pillow 10+ with `python -m pip install "Pillow>=10"` and put FFmpeg with libx264 and AAC, plus ffprobe, on PATH. On systems that use `python3` or `py`, substitute that command. Run examples from the skill folder, choosing a writable project directory for outputs. Existing outputs are rejected.

## Try it

```sh
python scripts/cut.py --plan ../beats.csv
python scripts/cut.py --demo --duration 12 --fps 30 --size 360x640 --soft --out ../study.mp4
```

The first command needs only the Python standard library. The second generates a silent study with a swarming sky, an eclipse and a mechanical eye. No downloads or external media are needed after setup.

## Replace the study with footage

Copy `assets/example.json` to a new folder as `edit.json`. Edit its empty `media` object. This partial example assigns a moving wide shot and a still reaction.

```json
{
  "arena": {"file": "shots/wide.mp4", "in": 1.25, "focus": [0.42, 0.5]},
  "witness": {"file": "shots/reaction.png", "zoom": 1.08}
}
```

- Use the exact shot IDs in the JSON. Paths are relative to the JSON file. Forward slashes work on Windows. Use trusted local clips and stills.
- `in` is a trim point in source seconds. Source clips play at natural speed and their audio is discarded. Short sources hold their last frame. Inspect these holds. Give the renderer enough action to cover the full interval.
- `focus` sets the horizontal and vertical bias for cropping excess width or height. Use values from 0 to 1, with 0 at left or top. The default is centered. Files fill the frame. Precompose any UI that must remain uncropped.
- `zoom` is a linear push from 1× to the requested magnification, up to 3×, anchored at the crop bias.
- Reuse the same clip across contiguous shots by assigning it to each ID with advancing source in-points. For instance at the default speed, use 0, 1.55, 2.22 and 4.44 seconds for the opening four cuts. For other runtimes take the new in-points from the plan.
- The `out` shot defaults to charcoal. All other unassigned shots require `--demo` to fill gaps. Check the CSV source column before exporting. It marks gaps as `unassigned` in a plan or `demo` when using the study. For a completely custom timeline, keep a unique lowercase ID per shot and start with a hard cut at zero.
- Use `--audio` for one finished bed with dialogue, effects and any permitted music already mixed. Audio starts at zero and is trimmed or padded with silence. Without it the output has no audio stream. Sound notes in the CSV are directions.

```sh
python scripts/cut.py --config ../edit.json --demo --fps 24 --size 480x480 --out ../rough.mp4
python scripts/cut.py --config ../edit.json --audio ../mix.wav --out ../master.mp4 --plan ../master.csv
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of json ../master.mp4
```

## Adjust timing and effects

The root `duration` is in seconds. Increasing only this field lengthens the final shot. The CLI `--duration` scales all starts and spans proportionally, leaving media speed and audio unchanged. Use `--fps 30000/1001` for fractional rates and even `--size 1080x1920` for vertical output. Boundaries round once to absolute frame numbers. The CSV end frame is exclusive. If an interval rounds to zero frames, merge it with the previous shot or increase duration or frame rate.

Each shot's `start` is the first frame of its effect. The previous image holds under the incoming motion. `span` is the effect length in seconds, clamped to that shot. Allow at least a few frames for each transition. `center` uses normalized canvas coordinates. For a portal, match the outgoing detail with the incoming subject.

| Cut | Behavior |
| --- | --- |
| hard | Direct edit |
| dissolve | Smooth blend from the outgoing image |
| flare | Pale exposure peak fading into the shot |
| tiles | Offset previews, then an exposure peak |
| spokes | Eight rotating wedges |
| portal | Circular window magnifying the outgoing frame around the opening |
| column | Narrow panel widening across the image |
| rise | Inset entering from below, then a flare |
| square | Central tile growing to fill the frame |
| iris | Outgoing circle shrinking onto the final color or image |

The renderer adds a subtle vignette and occasional thin horizontal displacements. `--soft` disables the displacements and the generated exposure peaks. The CSV records softened flares as dissolves. Soft mode leaves incoming footage and rapid cuts intact. For low-motion work, replace busy effects with hard cuts and lengthen holds.

If a file cannot decode, check its path and trim with ffprobe. If a crop loses an important feature, adjust focus or prepare a separate shot at the target aspect ratio. For a complete delivery, check the rendered file itself alongside its plan.
