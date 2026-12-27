# Barrage Cut

A swarm rushes in. One subject stays standing. Just as the motion clears, the same shape appears in another world.

![Five frames from the original eclipse animation showing the rush, tile reveal, rotating wedges, portal and final pose](preview/sequence.jpg)

[Watch the silent motion study](preview/study.webp) · [Read the skill](SKILL.md) · [Explore the timing](references/direction.md)

Barrage Cut is a reusable video editing skill for AI agents, with a Python renderer for local use. The starting timeline has **23 shots in 26.04 seconds**. The long first half gives the viewer time to see the near miss. The second half uses a held reaction, a circular match cut and increasingly quick changes of scale.

## Use with an agent

Give your agent this repository and ask it to read [SKILL.md](SKILL.md). For a skill loader that accepts folders, install the `barrage-cut` folder with its scripts, assets, references and agent metadata together.

> Use $barrage-cut to turn my product clips into a 15-second vertical launch edit. Send a wave of open tabs past one cursor. Hold on the clean screen, match the circular button to the finished product, then give the invitation two seconds to read. Use my audio mix and keep the flashes soft.

The agent can also create a shot plan before you film. The [direction guide](references/direction.md) includes product, sports and animation examples.

## Run it locally

Install Python 3.10 or later. For video, install FFmpeg with libx264 and AAC and make sure `ffmpeg` and `ffprobe` are on PATH. Substitute `py` on Windows or `python3` on macOS and Linux if needed.

```sh
git clone https://github.com/Okediya/barrage-cut.git
cd barrage-cut
python scripts/cut.py --plan shots.csv
python -m pip install -r requirements.txt
python scripts/cut.py --demo --soft --duration 13 --size 540x540 --fps 30 --out study.mp4
```

The CSV planner works with Python alone. The demo draws an original mechanical eye, landscape and particle volley. The default render uses bright flashes and fast cuts. The example above softens them.

## Cut your own footage

1. Copy [assets/example.json](assets/example.json) to `edit.json` in the repository root.
2. Assign clips or stills in the `media` object. Set in-points and crop positions using the [render guide](references/render.md). Supply the action in the footage. The renderer handles the timing, layers and transitions.
3. Use `--demo` for a rough cut while footage is missing. Omit it for a final export to catch unfilled shots.

```sh
python scripts/cut.py --config edit.json --size 1080x1920 --fps 30 --audio mix.wav --out final.mp4 --plan final.csv
```

The mix starts at zero. Align the cuts to your own beats in the timeline. Leave off `--audio` for a silent edit. The repository contains no source video, dialogue or soundtrack.

## Verify

```sh
python -m unittest discover -s tests -v
```

The tests cover frame timing, retiming, file protection, validation and a render using a clip, still and audio. The render test requires Pillow and both FFmpeg tools.
