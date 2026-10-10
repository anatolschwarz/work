#!/usr/bin/env python3
"""Align two files on hard scene cuts — an unambiguous video timing marker.

A cut is a single-frame event, so matching cuts between two files gives a video
offset that does not depend on a correlation peak that can straddle frames
(which motion-activity cross-correlation does when motion is smooth).

Method: ffmpeg scene-score per frame (select filter, metadata print) on a
downscaled grayscale copy; keep frames above --thresh; pair each A-cut with the
nearest B-cut within --tol; report the per-pair delta.

Positive delta = B's cut is LATER than A's (B video lags A).

Usage: cut_align.py A B [--thresh 0.4] [--tol 1.0]
"""
import argparse
import re
import subprocess

import numpy as np

PTS_RE = re.compile(r"pts_time:([0-9.]+)")
SCORE_RE = re.compile(r"scene_score=([0-9.eE+-]+)")


def cuts(path, thresh, size):
    """Return array of pts_time (s) for frames whose scene score exceeds thresh."""
    w, h = size
    # -copyts is REQUIRED: without it ffmpeg may normalise away the container
    # origin inconsistently (verified: an -itsoffset'd file reported a cut 280 ms
    # early without it), which silently corrupts cross-file deltas.
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats", "-copyts", "-i", path,
        "-map", "0:v:0", "-an",
        "-vf", (f"scale={w}:{h},format=gray,"
                f"select='gt(scene,{thresh})',metadata=print:file=-"),
        "-f", "null", "-",
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    times, pending = [], None
    for line in out.splitlines():
        m = PTS_RE.search(line)
        if m:
            pending = float(m.group(1))
        elif pending is not None and SCORE_RE.search(line):
            times.append(pending)
            pending = None
    return np.array(times)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--thresh", type=float, default=0.4)
    p.add_argument("--tol", type=float, default=1.0, help="max |delta| to pair, s")
    p.add_argument("--size", default="160x90")
    args = p.parse_args()

    size = tuple(int(x) for x in args.size.split("x"))
    ca = cuts(args.a, args.thresh, size)
    cb = cuts(args.b, args.thresh, size)
    print(f"# A = {args.a}  cuts={len(ca)}")
    print(f"# B = {args.b}  cuts={len(cb)}")
    print(f"# thresh={args.thresh} tol={args.tol}s  positive = B cut later than A")
    if len(ca) == 0 or len(cb) == 0:
        print("# no cuts detected at this threshold — lower --thresh")
        return

    print(f"{'A_pts_s':>10} {'B_pts_s':>10} {'delta_ms':>10}")
    deltas = []
    for t in ca:
        j = int(np.argmin(np.abs(cb - t)))
        d = cb[j] - t
        if abs(d) <= args.tol:
            print(f"{t:>10.3f} {cb[j]:>10.3f} {d*1000:>10.1f}")
            deltas.append(d * 1000)
    if deltas:
        v = np.array(deltas)
        sd = v.std(ddof=1) if len(v) > 1 else 0.0
        print(f"\n# paired={len(v)} mean={v.mean():+.1f} median={np.median(v):+.1f} "
              f"sd={sd:.1f} min={v.min():+.1f} max={v.max():+.1f} ms")
    else:
        print("\n# no cuts paired within tolerance")


if __name__ == "__main__":
    main()
