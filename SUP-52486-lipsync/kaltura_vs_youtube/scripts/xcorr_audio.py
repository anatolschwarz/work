#!/usr/bin/env python3
"""Sub-sample audio cross-correlation between two media files.

Measures how far file B's audio is shifted relative to file A's audio, using
the decoded waveform (mono, common sample rate). Parabolic interpolation of the
correlation peak gives sub-sample resolution; reported in ms.

Positive result = B's audio is LATER than A's (B lags A).

Usage: xcorr_audio.py A B [--sr 16000] [--win 20] [--starts 60,180,300,...]
"""
import argparse
import subprocess
import sys

import numpy as np


def decode(path, sr, start, dur):
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-ss", str(start), "-t", str(dur), "-i", path,
        "-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


def xcorr_offset(a, b, sr, max_shift_s):
    """Return (offset_ms, peak_corr). Positive = b later than a."""
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    a = a - a.mean()
    b = b - b.mean()
    if a.std() == 0 or b.std() == 0:
        return None, 0.0
    nfft = 1 << (2 * n - 1).bit_length()
    fa = np.fft.rfft(a, nfft)
    fb = np.fft.rfft(b, nfft)
    cc = np.fft.irfft(fb * np.conj(fa), nfft)
    cc = np.concatenate((cc[-(n - 1):], cc[:n]))  # lags -(n-1) .. (n-1)
    lags = np.arange(-(n - 1), n)
    m = int(max_shift_s * sr)
    keep = np.abs(lags) <= m
    cc_k, lags_k = cc[keep], lags[keep]
    i = int(np.argmax(cc_k))
    # parabolic interpolation for sub-sample peak
    frac = 0.0
    if 0 < i < len(cc_k) - 1:
        y0, y1, y2 = cc_k[i - 1], cc_k[i], cc_k[i + 1]
        den = y0 - 2 * y1 + y2
        if den != 0:
            frac = 0.5 * (y0 - y2) / den
    lag = lags_k[i] + frac
    norm = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return lag / sr * 1000.0, float(cc_k[i] / norm) if norm else 0.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--sr", type=int, default=16000)
    p.add_argument("--win", type=float, default=20.0, help="window length s")
    p.add_argument("--max-shift", type=float, default=2.0, help="max |shift| s")
    p.add_argument("--starts", default="60,180,300,420,540,660,780,900")
    args = p.parse_args()

    starts = [float(x) for x in args.starts.split(",")]
    print(f"# A = {args.a}")
    print(f"# B = {args.b}")
    print(f"# sr={args.sr} win={args.win}s  positive = B audio later than A")
    print(f"{'start_s':>8} {'offset_ms':>10} {'peak_corr':>10}")
    vals = []
    for s in starts:
        try:
            a = decode(args.a, args.sr, s, args.win)
            b = decode(args.b, args.sr, s, args.win)
        except subprocess.CalledProcessError as e:
            print(f"{s:>8.0f} {'DECODE_ERR':>10}", file=sys.stderr)
            continue
        if len(a) < args.sr or len(b) < args.sr:
            print(f"{s:>8.0f} {'SHORT':>10}")
            continue
        off, pk = xcorr_offset(a, b, args.sr, args.max_shift)
        if off is None:
            print(f"{s:>8.0f} {'SILENT':>10}")
            continue
        print(f"{s:>8.0f} {off:>10.2f} {pk:>10.3f}")
        vals.append(off)
    if vals:
        v = np.array(vals)
        print(f"\n# n={len(v)} mean={v.mean():.2f} ms  median={np.median(v):.2f} ms  "
              f"sd={v.std(ddof=1) if len(v) > 1 else 0:.2f} ms  "
              f"min={v.min():.2f} max={v.max():.2f}")
        print(f"# sample-grid resolution = {1000.0/args.sr:.4f} ms")


if __name__ == "__main__":
    main()
