"""Read the final MP4, checking technical properties rather than editorial acceptance."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory


COLOR = {"color_range": "tv", "color_space": "bt709",
         "color_primaries": "bt709", "color_transfer": "bt709"}


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def faststart(path):
    """Read top-level atoms without loading media data into memory."""
    limit = path.stat().st_size
    first = {}
    with path.open("rb") as stream:
        while stream.tell() + 8 <= limit:
            start = stream.tell()
            size, kind = struct.unpack(">I4s", stream.read(8))
            header = 8
            if size == 1:
                raw_size = stream.read(8)
                if len(raw_size) != 8:
                    return False
                size, = struct.unpack(">Q", raw_size)
                header = 16
            elif size == 0:
                size = limit - start
            if size < header or start + size > limit:
                return False
            first.setdefault(kind, start)
            stream.seek(start + size)
        return (stream.tell() == limit and b"moov" in first and b"mdat" in first
                and first[b"moov"] < first[b"mdat"])


def has_icc(item):
    return any("icc" in entry.get("side_data_type", "").lower()
               for entry in item.get("side_data_list", []))


def inspect(video, fps=24, allow_silent=False, target_lufs=-20, width=1920, height=1080):
    if not math.isfinite(target_lufs) or not -70 <= target_lufs <= -5:
        raise ValueError("target LUFS must be finite and within -70..-5")
    probe = json.loads(run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)
    ]).stdout)
    video_streams = [s for s in probe["streams"] if s["codec_type"] == "video"]
    audio_streams = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    if not video_streams:
        raise ValueError("file has no video stream")
    image = video_streams[0]
    actual = float(Fraction(image["avg_frame_rate"]))
    issues = []
    if len(video_streams) != 1 or len(audio_streams) > 1:
        issues.append("expected one picture stream and at most one stereo mix")
    if (image["width"], image["height"]) != (width, height):
        issues.append(f"expected {width}x{height}")
    if image["codec_name"] != "h264" or image.get("pix_fmt") != "yuv420p":
        issues.append("expected H264/yuv420p")
    if abs(actual - fps) > .001:
        issues.append("unexpected fps")
    if not audio_streams and not allow_silent:
        issues.append("missing production audio")
    if audio_streams and (audio_streams[0]["codec_name"] != "aac" or audio_streams[0].get("channels") != 2):
        issues.append("expected stereo AAC delivery audio")

    try:
        run(["ffmpeg", "-v", "error", "-xerror", "-i", str(video), "-f", "null", "-"])
        decode = "PASS"
    except subprocess.CalledProcessError:
        decode = "FAIL"
        issues.append("full decode failed")

    frames = []
    if decode == "PASS":
        fields = "frame=" + ",".join(COLOR) + ":frame_side_data=side_data_type"
        frames = json.loads(run([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
            "-show_entries", fields, "-of", "json", str(video)
        ]).stdout).get("frames", [])
    bad_color = sum(any(frame.get(key) != value for key, value in COLOR.items())
                    for frame in frames)
    icc_frames = sum(has_icc(frame) for frame in frames)
    if not frames or bad_color:
        issues.append("frames do not all declare limited BT.709")
    if has_icc(image) or icc_frames:
        issues.append("unexpected ICC profile side data")
    fast = faststart(video)
    if not fast:
        issues.append("MP4 does not place moov before mdat")

    loud = None
    if audio_streams and decode == "PASS":
        measurement = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af",
                           f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json",
                           "-f", "null", "-"])
        loud = json.loads(re.findall(r"\{[^{}]+\}", measurement.stderr, re.S)[-1])
        integrated, peak = float(loud["input_i"]), float(loud["input_tp"])
        if not math.isfinite(integrated) or abs(integrated - target_lufs) > 1:
            issues.append(f"loudness outside {target_lufs:g} +/-1 LUFS")
        if not math.isfinite(peak) or peak > -1:
            issues.append("true peak exceeds -1 dBTP or invalid")

    digest = hashlib.sha256()
    with video.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {
        "file": str(video.resolve()), "sha256": digest.hexdigest(), "bytes": video.stat().st_size,
        "width": image["width"], "height": image["height"], "fps": actual,
        "video_duration": float(image["duration"]), "container_duration": float(probe["format"]["duration"]),
        "frames": len(frames), "allow_silent": allow_silent,
        "technical": {"status": "FAIL" if issues else "PASS", "issues": issues,
                      "full_decode": decode, "faststart": fast, "bad_color_frames": bad_color,
                      "icc_frames": icc_frames, "target_lufs": target_lufs, "loudness": loud},
        "content": {"status": "NOT_CHECKED"}, "visual": {"status": "NOT_CHECKED"},
        "sound": {"status": "NOT_CHECKED"},
    }


def sample_frames(video, directory, report, timeline):
    directory.mkdir(parents=True, exist_ok=True)
    fps = report["fps"]
    last = (report["frames"] - 1) / fps
    times = [0, last, *range(math.ceil(last))]
    for scene in timeline.get("secs", []):
        times.extend((scene["t0"] - .1, scene["t0"] + .1))
    times.extend(timeline.get("hits", {}).values())
    for event in timeline.get("host_appearances", []):
        times.extend(event["t0"] + (event["t1"] - event["t0"]) * i / 12 for i in range(13))

    frame_ids = sorted({math.floor(max(0, min(last, t)) * fps + 1e-7) for t in times})
    if not frame_ids:
        return []
    samples = []
    # Validate fresh samples before publishing them to the review directory.
    with TemporaryDirectory(dir=directory) as scratch:
        staging = Path(scratch)
        batch_size = 32
        for offset in range(0, len(frame_ids), batch_size):
            batch = frame_ids[offset:offset + batch_size]
            expression = "+".join(f"eq(n,{index})" for index in batch)
            run(["ffmpeg", "-v", "error", "-xerror", "-i", str(video),
                 "-vf", f"select='{expression}'", "-fps_mode", "passthrough", "-threads:v", "1",
                 "-start_number", str(offset + 1), "-frames:v", str(len(batch)),
                 str(staging / "%05d.png")])
        pending = [staging / f"{i:05d}.png" for i in range(1, len(frame_ids) + 1)]
        for image in pending:
            if not image.is_file() or image.stat().st_size == 0:
                raise RuntimeError(f"missing review sample {image.name}")
        for frame, image in zip(frame_ids, pending):
            file = image.replace(directory / image.name)
            samples.append({"time": frame / fps, "file": str(file.resolve())})
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeline", type=Path)
    parser.add_argument("--frames", type=Path)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=float, default=24)
    parser.add_argument("--target-lufs", type=float, default=-20)
    parser.add_argument("--allow-silent", action="store_true", help="technical fixtures only")
    args = parser.parse_args()
    if args.out.resolve() in {path.resolve() for path in (args.video, args.timeline) if path}:
        parser.error("report output must not overwrite either input")
    r = inspect(args.video, args.fps, args.allow_silent, args.target_lufs, args.width, args.height)
    timeline = json.loads(args.timeline.read_text(encoding="utf-8")) if args.timeline else {}
    if timeline and abs(timeline["dur"] - r["video_duration"]) > .05:
        r["technical"]["status"] = "FAIL"
        r["technical"]["issues"].append("timeline and actual video duration differ")
    if args.frames and r["frames"]:
        r["frame_samples"] = sample_frames(args.video, args.frames, r, timeline)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: r[k] for k in ("sha256", "video_duration", "technical")}, ensure_ascii=False))
    return 0 if r["technical"]["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
