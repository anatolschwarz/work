#!/usr/bin/env python3
"""Check an MP4 for VFR/irregular cadence and suspicious packet timestamps.

Requires ffprobe from FFmpeg. The input may be a Linux path or a Windows path
such as C:\\Users\\name\\video.mp4 when run under WSL.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


WINDOWS_PATH = re.compile(r"^([A-Za-z]):[\\/](.*)$")


def local_path(value: str) -> Path:
    match = WINDOWS_PATH.match(value)
    if match and sys.platform.startswith("linux"):
        drive, rest = match.groups()
        value = f"/mnt/{drive.lower()}/{rest.replace(chr(92), '/')}"
    return Path(value).expanduser()


def run_json(command: list[str]) -> dict:
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        sys.exit(result.stderr.strip() or f"command failed: {' '.join(command)}")
    return json.loads(result.stdout)


def as_float(value: str | None) -> float | None:
    if not value or value == "N/A":
        return None
    try:
        result = float(value)
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def rate(value: str | None) -> float | None:
    if not value or value == "0/0":
        return None
    try:
        numerator, denominator = value.split("/", 1)
        result = float(numerator) / float(denominator)
    except (ValueError, ZeroDivisionError):
        return None
    return result if result > 0 and math.isfinite(result) else None


def parse_compact(line: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for item in line.rstrip().split("|"):
        if "=" in item:
            key, value = item.split("=", 1)
            fields[key] = value
    return fields


@dataclass
class Packets:
    count: int = 0
    pts: list[float] = field(default_factory=list)
    dts: list[float] = field(default_factory=list)
    durations: list[float] = field(default_factory=list)
    missing_pts: int = 0
    missing_dts: int = 0
    nonpositive_duration: int = 0
    dts_non_increasing: list[tuple[float, float]] = field(default_factory=list)
    end_time: float | None = None

    def add(self, values: dict[str, str], example_limit: int) -> None:
        self.count += 1
        pts = as_float(values.get("pts_time"))
        dts = as_float(values.get("dts_time"))
        duration = as_float(values.get("duration_time"))

        if pts is None:
            self.missing_pts += 1
        else:
            self.pts.append(pts)
            packet_end = pts + max(duration or 0.0, 0.0)
            self.end_time = packet_end if self.end_time is None else max(self.end_time, packet_end)

        if dts is None:
            self.missing_dts += 1
        else:
            if self.dts and dts <= self.dts[-1] and len(self.dts_non_increasing) < example_limit:
                self.dts_non_increasing.append((self.dts[-1], dts))
            self.dts.append(dts)

        if duration is not None:
            self.durations.append(duration)
            if duration <= 0:
                self.nonpositive_duration += 1


def close_to(value: float, target: float) -> bool:
    return abs(value - target) <= max(2e-6, target * 0.002)


def cadence(track: Packets, nominal_fps: float | None, example_limit: int) -> dict:
    ordered = sorted(track.pts)
    deltas = [right - left for left, right in zip(ordered, ordered[1:])]
    positive = [delta for delta in deltas if delta > 0]
    duplicates = len(deltas) - len(positive)

    if not positive:
        return {"deltas": 0, "duplicates": duplicates}

    rounded = collections.Counter(round(delta, 6) for delta in positive)
    mode_delta, mode_count = rounded.most_common(1)[0]
    nominal = 1.0 / nominal_fps if nominal_fps else mode_delta
    normal = [delta for delta in positive if close_to(delta, nominal)]
    irregular = [delta for delta in positive if not close_to(delta, nominal)]
    off_grid = []
    for delta in irregular:
        multiple = max(1, round(delta / nominal))
        if not close_to(delta, multiple * nominal):
            off_grid.append(delta)

    return {
        "deltas": len(deltas),
        "duplicates": duplicates,
        "minimum": min(positive),
        "maximum": max(positive),
        "mode": mode_delta,
        "mode_count": mode_count,
        "nominal": nominal,
        "normal_count": len(normal),
        "irregular_count": len(irregular),
        "off_grid_count": len(off_grid),
        "examples": irregular[:example_limit],
    }


def dts_gaps(track: Packets, example_limit: int) -> tuple[float | None, list[tuple[float, float]]]:
    deltas = [right - left for left, right in zip(track.dts, track.dts[1:]) if right > left]
    if not deltas:
        return None, []
    typical = statistics.median(deltas)
    gaps = []
    for previous, current in zip(track.dts, track.dts[1:]):
        if current - previous > typical * 1.5 + 2e-6:
            gaps.append((previous, current))
            if len(gaps) >= example_limit:
                break
    return typical, gaps


def format_seconds(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.6f} s"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check media packet timestamps and video frame cadence with ffprobe."
    )
    parser.add_argument("input", help="media file (Linux or Windows path under WSL)")
    parser.add_argument("--examples", type=int, default=8, help="maximum examples to print")
    args = parser.parse_args()

    if not shutil.which("ffprobe"):
        sys.exit("ffprobe was not found in PATH")
    path = local_path(args.input)
    if not path.is_file():
        sys.exit(f"file not found: {path}")

    metadata = run_json(
        [
            "ffprobe", "-v", "error", "-show_format", "-show_streams",
            "-of", "json", os.fspath(path),
        ]
    )
    streams = {
        int(stream["index"]): stream
        for stream in metadata.get("streams", [])
        if stream.get("codec_type") in {"video", "audio"}
    }
    if not streams:
        sys.exit("no audio or video streams found")

    packets = {index: Packets() for index in streams}
    command = [
        "ffprobe", "-v", "error", "-show_packets",
        "-show_entries", "packet=stream_index,pts_time,dts_time,duration_time",
        "-of", "compact=p=0:nk=0", os.fspath(path),
    ]
    process = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdout is not None
    for line in process.stdout:
        values = parse_compact(line)
        try:
            index = int(values["stream_index"])
        except (KeyError, ValueError):
            continue
        if index in packets:
            packets[index].add(values, args.examples)
    stderr = process.stderr.read() if process.stderr else ""
    if process.wait():
        sys.exit(stderr.strip() or "ffprobe packet scan failed")

    print(f"file: {path}")
    format_info = metadata.get("format", {})
    print(f"container duration: {format_seconds(as_float(format_info.get('duration')))}")

    malformed = False
    video_results = []
    for index, stream in streams.items():
        track = packets[index]
        kind = stream.get("codec_type", "unknown")
        codec = stream.get("codec_name", "unknown")
        profile = stream.get("profile")
        label = f"stream {index}: {kind} {codec}" + (f" ({profile})" if profile else "")
        print(f"\n{label}")
        print(f"  packets: {track.count:,}")
        print(f"  PTS range: {format_seconds(min(track.pts) if track.pts else None)} .. "
              f"{format_seconds(track.end_time)}")
        print(f"  missing PTS/DTS: {track.missing_pts}/{track.missing_dts}")
        print(f"  non-increasing DTS: {len(track.dts_non_increasing)}"
              + ("+" if len(track.dts_non_increasing) == args.examples else ""))
        print(f"  non-positive packet durations: {track.nonpositive_duration}")

        typical_dts, gaps = dts_gaps(track, args.examples)
        print(f"  typical DTS step: {format_seconds(typical_dts)}")
        print(f"  large DTS gaps: {len(gaps)}" + ("+" if len(gaps) == args.examples else ""))
        for previous, current in gaps:
            print(f"    {previous:.6f} -> {current:.6f} (delta {current - previous:.6f} s)")

        if track.dts_non_increasing:
            for previous, current in track.dts_non_increasing:
                print(f"    DTS regression/duplicate: {previous:.6f} -> {current:.6f}")

        if track.missing_pts or track.missing_dts or track.dts_non_increasing:
            malformed = True

        if kind == "video":
            nominal_fps = rate(stream.get("r_frame_rate"))
            average_fps = rate(stream.get("avg_frame_rate"))
            result = cadence(track, nominal_fps, args.examples)
            video_results.append(result)
            print(f"  declared r/avg frame rate: "
                  f"{nominal_fps if nominal_fps else 'n/a'} / "
                  f"{average_fps if average_fps else 'n/a'} fps")
            if result.get("deltas"):
                total = result["deltas"]
                irregular = result["irregular_count"] + result["duplicates"]
                print(f"  presentation delta min/mode/max: "
                      f"{result['minimum']:.6f}/{result['mode']:.6f}/{result['maximum']:.6f} s")
                print(f"  irregular presentation deltas: {irregular:,}/{total:,}")
                print(f"  off nominal-frame grid: {result['off_grid_count']:,}/{total:,}")
                for delta in result["examples"]:
                    print(f"    irregular delta: {delta:.6f} s")
                if irregular == 0:
                    print("  VFR/irregular cadence: NO")
                elif result["off_grid_count"] == 0 and result["duplicates"] == 0:
                    print("  VFR/irregular cadence: YES -- integer-multiple frame gaps")
                else:
                    print("  VFR/irregular cadence: YES -- non-uniform timestamps")

    av_streams = [
        (index, stream, packets[index])
        for index, stream in streams.items()
        if packets[index].pts
    ]
    if len(av_streams) >= 2:
        print("\ntrack boundary comparison")
        for index, stream, track in av_streams:
            print(f"  stream {index} {stream['codec_type']}: "
                  f"start={min(track.pts):.6f} s end={track.end_time:.6f} s")

    irregular_video = any(
        result.get("irregular_count", 0) or result.get("duplicates", 0)
        for result in video_results
    )
    print("\nsummary")
    print(f"  malformed packet timestamps: {'SUSPICIOUS' if malformed else 'not detected'}")
    print(f"  VFR/irregular video cadence: {'detected' if irregular_video else 'not detected'}")
    return 2 if malformed else (1 if irregular_video else 0)


if __name__ == "__main__":
    raise SystemExit(main())
