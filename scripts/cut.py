"""Plan or render a Barrage Cut timeline."""
import argparse
import csv
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

EXAMPLE = Path(__file__).resolve().parents[1] / "assets" / "example.json"
CUTS = {"hard", "dissolve", "flare", "tiles", "spokes", "portal", "column", "rise", "square", "iris"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, key, bottom=0, top=math.inf):
    check(type(value) in (int, float) and math.isfinite(value) and bottom <= value <= top,
          f"Invalid {key}: {value!r}")
    return float(value)


def point(value, key):
    check(isinstance(value, list) and len(value) == 2, f"{key} needs [x, y]")
    return tuple(number(x, key, 0, 1) for x in value)


def load(path, duration=None, fps=None, size=None):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    check(isinstance(data, dict), "Expected a JSON object")
    length = number(data.get("duration"), "duration", .01)
    target = length if duration is None else number(duration, "duration", .01)
    rate = Fraction(str(fps if fps is not None else data.get("fps", "60000/1001")))
    check(1 <= rate <= 120, "FPS must be between 1 and 120")
    dims = size or data.get("size", "1080x1080")
    check(isinstance(dims, str) and re.fullmatch(r"\d+x\d+", dims), "Use WIDTHxHEIGHT")
    w, h = map(int, dims.split("x"))
    check(all(64 <= n <= 8192 and n % 2 == 0 for n in (w, h)), "Use even dimensions from 64 to 8192")
    shots = data.get("shots")
    inputs = data.get("media", {})
    check(isinstance(shots, list) and shots and all(isinstance(s, dict) for s in shots), "Need a list of shots")
    check(isinstance(inputs, dict), "media must be an object keyed by shot id")
    seen = set()
    for i, shot in enumerate(shots):
        name = shot.get("id")
        check(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_-]*", name) and name not in seen,
              f"Missing, invalid or duplicate shot id at row {i+1}")
        seen.add(name)
        cut = shot.get("cut", "hard")
        check(isinstance(cut, str) and cut in CUTS and (i or cut == "hard"), f"Invalid cut for {name}")
        shot["cut"] = cut
        start = number(shot.get("start"), f"{name} start", 0, length)
        check(i or start == 0, "First shot must start at zero")
        shot["first"] = round(start * target / length * rate)
        span = number(shot.get("span", 0 if cut == "hard" else .35), f"{name} span")
        check(cut == "hard" or span > 0, f"{name} needs a positive span")
        shot["frames"] = 0 if cut == "hard" else max(2, round(span * target / length * rate))
        shot["center"] = point(shot.get("center", [.5, .5]), f"{name} center")
        spec = inputs.get(name)
        shot["asset"] = None
        if spec is not None:
            check(isinstance(spec, dict) and isinstance(spec.get("file"), str) and spec["file"].strip(),
                  f"{name} needs a media file")
            check(not (set(spec) - {"file", "in", "focus", "zoom"}), f"Unknown media option in {name}")
            src = (path.parent / spec["file"]).resolve()
            check(src.is_file(), f"Missing file for {name}: {src}")
            shot["asset"] = (src, number(spec.get("in", 0), f"{name} in"),
                             point(spec.get("focus", [.5, .5]), f"{name} focus"),
                             number(spec.get("zoom", 1), f"{name} zoom", 1, 3))
    check(not (set(inputs) - seen), f"Unknown media ids: {sorted(set(inputs) - seen)}")
    for i, shot in enumerate(shots):
        shot["end"] = shots[i+1]["first"] if i+1 < len(shots) else round(target * rate)
        count = shot["end"] - shot["first"]
        check(count > 0, f"Shot {shot['id']} is out of order or too short. Increase duration or FPS.")
        shot["frames"] = min(count, shot["frames"])
    return shots, rate, (w, h)


def plan(shots, rate, file, demo=False, soft=False):
    writer = csv.writer(file)
    writer.writerow(["shot", "first_frame", "end_exclusive", "start_s", "end_s", "cut", "effect_frames",
                     "source", "in_s", "action", "sound"])
    for s in shots:
        asset = s["asset"]
        source = "charcoal" if s["id"] == "out" else ("demo" if demo else "unassigned")
        cut = "dissolve" if soft and s["cut"] == "flare" else s["cut"]
        writer.writerow([s["id"], s["first"], s["end"], f'{float(s["first"]/rate):.6f}',
                         f'{float(s["end"]/rate):.6f}', cut, s["frames"],
                         asset[0].name if asset else source,
                         asset[1] if asset else "", s.get("action", ""), s.get("sound", "")])


def media_frames(shot, rate, size):
    from PIL import Image
    src, offset, (fx, fy), zoom = shot["asset"]
    w, h = size
    count = shot["end"] - shot["first"]
    scale = (f"fps={rate}:round=up,scale={w}:{h}:force_original_aspect_ratio=increase,"
             f"crop={w}:{h}:(iw-ow)*{fx}:(ih-oh)*{fy},setsar=1")
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "2", "-ss", str(offset), "-i", str(src),
           "-an", "-vf", scale, "-frames:v", str(count), "-threads", "2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        last = None
        frozen = False
        for n in range(count):
            buf = b"" if frozen else proc.stdout.read(w*h*3)
            if buf:
                check(len(buf) == w*h*3, f"Incomplete frame in {src.name}")
                last = Image.frombytes("RGB", size, buf)
            elif not frozen:
                check(last is not None and proc.wait() == 0,
                      f"Could not decode {shot['id']} from {src.name} at {offset}s")
                if n > 1:
                    print(f"{shot['id']}: holding final source frame after {n} frames", file=sys.stderr)
                frozen = True
            if zoom == 1:
                yield last
            else:
                z = 1 + (zoom-1)*n/max(count-1, 1)
                dx, dy = w*(1-1/z), h*(1-1/z)
                yield last.resize(size, Image.Resampling.BICUBIC, box=(fx*dx, fy*dy, w/z+fx*dx, h/z+fy*dy))
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
        proc.wait()


def render(shots, rate, size, output, audio, demo, soft):
    check(shutil.which("ffmpeg"), "Install FFmpeg and add it to PATH")
    missing = [s["id"] for s in shots if not s["asset"] and s["id"] != "out"]
    check(demo or not missing, "Assign media or use --demo for: " + ", ".join(missing))
    from PIL import Image
    from motion import transition, finish
    from observatory import draw_demo
    w, h = size
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        video = Path(folder) / "picture.mp4"
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{w}x{h}", "-r", str(rate), "-i", "-", "-an", "-c:v", "libx264", "-threads", "4",
               "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            prior = None
            for s in shots:
                total = s["end"] - s["first"]
                if s["asset"]:
                    seq = media_frames(s, rate, size)
                elif s["id"] == "out":
                    seq = iter([Image.new("RGB", size, "#13141b")] * total)
                else:
                    seq = (draw_demo(size, s["id"], i / total) for i in range(total))
                for n, frame in enumerate(seq):
                    if n < s["frames"]:
                        u = (n+1)/s["frames"]
                        frame = transition(prior, frame, s["cut"], u, s["center"], soft)
                    final = finish(frame, s["first"]+n, float(rate), soft)
                    proc.stdin.write(final.tobytes())
                prior = frame
        finally:
            try:
                proc.stdin.close()
            finally:
                proc.wait()
        check(proc.returncode == 0, "FFmpeg failed encoding the video")
        if audio:
            muxed = Path(folder) / "mix.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(video), "-i", str(audio),
                            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", "apad", "-t",
                            str(float(shots[-1]["end"]/rate)), "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(muxed)], check=True)
            video = muxed
        os.replace(video, output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=EXAMPLE, help="JSON project, paths relative to this file")
    p.add_argument("--duration", type=float, help="Scale the edit to this many seconds")
    p.add_argument("--fps", help="Integer, decimal or fraction")
    p.add_argument("--size", help="Even WIDTHxHEIGHT")
    p.add_argument("--plan", type=Path, help="Write a shot list CSV")
    p.add_argument("--out", type=Path, help="Render H.264 MP4")
    p.add_argument("--audio", type=Path, help="Finished mix, from time zero")
    p.add_argument("--soft", action="store_true", help="Replace bright flashes with dissolves and skip tears")
    p.add_argument("--demo", action="store_true", help="Fill empty media slots with original motion graphics")
    args = p.parse_args()
    try:
        check(args.out or args.plan, "Specify --plan, --out or both")
        if args.audio:
            check(args.out and args.audio.is_file(), "Use --audio with --out and an existing mix")
        for path, ext in [(args.out, ".mp4"), (args.plan, ".csv")]:
            if path:
                check(path.suffix.lower() == ext, f"Expected {ext} for {path}")
                check(not path.exists(), f"Choose a new output path. {path} already exists.")
                path.parent.mkdir(parents=True, exist_ok=True)
        shots, rate, size = load(args.config, args.duration, args.fps, args.size)
        if args.plan:
            with args.plan.open("x", newline="", encoding="utf-8") as f:
                plan(shots, rate, f, args.demo, args.soft)
        if args.out:
            render(shots, rate, size, args.out.resolve(), args.audio.resolve() if args.audio else None,
                   args.demo, args.soft)
        print(f'{len(shots)} shots, {shots[-1]["end"]} frames at {rate} fps, {size[0]}x{size[1]}')
    except (ImportError, ValueError, OSError, ZeroDivisionError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
