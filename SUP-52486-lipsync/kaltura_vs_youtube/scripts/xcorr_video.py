#!/usr/bin/env python3
"""Video temporal-activity cross-correlation between two media files.

Builds a per-frame "motion activity" signal (mean absolute difference between
consecutive downscaled grayscale frames), which is robust to resolution and
codec differences, then cross-correlates A vs B on the presentation timeline.

Positive result = B's video is LATER than A's (B lags A).

Paired with xcorr_audio.py, the difference (video_offset - audio_offset) is the
RELATIVE A/V timing difference between the two files.

Usage: xcorr_video.py A B [--fps 25] [--win 20] [--starts 60,180,...]
"""
import argparse
import subprocess
import sys

import numpy as np


def activity(path, start, dur, fps, w, h):
    """Per-frame mean-abs-diff signal, sampled on the file's own PTS timeline."""
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-ss", str(start), "-t", str(dur), "-i", path,
        "-map", "0:v:0", "-an",
        "-vf", f"fps={fps},scale={w}:{h},format=gray",
        "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    if n < 2:
        return np.array([])
    fr = np.frombuffer(raw[: n * w * h], dtype=np.uint8).reshape(n, h * w).astype(np.float64)
    return np.abs(np.diff(fr, axis=0)).mean(axis=1)


def xcorr_offset(a, b, fps, max_shift_s):
    n = min(len(a), len(b))
    a, b = a[:n].copy(), b[:n].copy()
    a -= a.mean()
    b -= b.mean()
    if a.std() == 0 or b.std() == 0:
        return None, 0.0
    nfft = 1 << (2 * n - 1).bit_length()
    cc = np.fft.irfft(np.fft.rfft(b, nfft) * np.conj(np.fft.rfft(a, nfft)), nfft)
    cc = np.concatenate((cc[-(n - 1):], cc[:n]))
    lags = np.arange(-(n - 1), n)
    m = int(max_shift_s * fps)
    keep = np.abs(lags) <= m
    cc_k, lags_k = cc[keep], lags[keep]
    i = int(np.argmax(cc_k))
    frac = 0.0
    if 0 < i < len(cc_k) - 1:
        y0, y1, y2 = cc_k[i - 1], cc_k[i], cc_k[i + 1]
        den = y0 - 2 * y1 + y2
        if den != 0:
            frac = 0.5 * (y0 - y2) / den
    lag = lags_k[i] + frac
    norm = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return lag / fps * 1000.0, float(cc_k[i] / norm) if norm else 0.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--fps", type=float, default=25.0)
    p.add_argument("--win", type=float, default=20.0)
    p.add_argument("--max-shift", type=float, default=2.0)
    p.add_argument("--size", default="96x54")
    p.add_argument("--starts", default="60,180,300,420,540,660,780,900")
    args = p.parse_args()

    w, h = (int(x) for x in args.size.split("x"))
    starts = [float(x) for x in args.starts.split(",")]
    print(f"# A = {args.a}")
    print(f"# B = {args.b}")
    print(f"# fps={args.fps} win={args.win}s size={args.size}  positive = B video later than A")
    print(f"{'start_s':>8} {'offset_ms':>10} {'peak_corr':>10}")
    vals = []
    for s in starts:
        try:
            a = activity(args.a, s, args.win, args.fps, w, h)
            b = activity(args.b, s, args.win, args.fps, w, h)
        except subprocess.CalledProcessError:
            print(f"{s:>8.0f} {'DECODE_ERR':>10}", file=sys.stderr)
            continue
        if len(a) < 10 or len(b) < 10:
            print(f"{s:>8.0f} {'SHORT':>10}")
            continue
        off, pk = xcorr_offset(a, b, args.fps, args.max_shift)
        if off is None:
            print(f"{s:>8.0f} {'STATIC':>10}")
            continue
        print(f"{s:>8.0f} {off:>10.2f} {pk:>10.3f}")
        vals.append(off)
    if vals:
        v = np.array(vals)
        print(f"\n# n={len(v)} mean={v.mean():.2f} ms  median={np.median(v):.2f} ms  "
              f"sd={v.std(ddof=1) if len(v) > 1 else 0:.2f} ms  "
              f"min={v.min():.2f} max={v.max():.2f}")
        print(f"# frame-grid = {1000.0/args.fps:.2f} ms (sub-frame via parabolic interp)")


if __name__ == "__main__":
    main()
