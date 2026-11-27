#!/usr/bin/env python3
"""Default TVP bed: light news-broadcast underscoring + CTA chime.

Soft piano on a regular 80 BPM grid (C–Am–F–G–C) plus a restrained
string pad. Pads stay below ~520 Hz. Do not add a 659.255 Hz (E5)
airy sheen or other continuous high-mid drones. Do not use pulsed
metallic beds or irregular warm-pluck beds as the default.
"""
from __future__ import annotations

import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000  # news bed
CHIME_SR = 44100


def midi(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def cta_chime(length: float = 0.45, sr: int = CHIME_SR) -> np.ndarray:
    """Short glassy ding for the independent end follow card. Not a whoosh."""
    n = int(length * sr)
    t = np.arange(n) / sr
    tone = (
        np.sin(2 * np.pi * 1318.51 * t)
        + 0.65 * np.sin(2 * np.pi * 1975.53 * t)
        + 0.22 * np.sin(2 * np.pi * 2637.02 * t)
    )
    env = np.exp(-t * 8.5)
    attack = max(int(0.008 * sr), 1)
    env[:attack] *= np.linspace(0.0, 1.0, attack)
    return tone * env * 0.24


def write_cta_chime(path: str | Path, length: float = 0.45) -> Path:
    """Write a stereo 44.1 kHz 16-bit reminder ding for #cta-sfx."""
    mono = cta_chime(length)
    stereo = np.stack((mono, mono * 0.96), axis=1)
    peak = np.max(np.abs(stereo))
    stereo = stereo / max(peak, 1e-9) * 0.72
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(str(out), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(CHIME_SR)
        wav.writeframes(pcm.tobytes())
    return out


def _piano_note(freq: float, length: float = 2.6, vel: float = 0.45, sr: int = SR) -> np.ndarray:
    n = int(round(length * sr))
    u = np.arange(n) / sr
    # Only three dark partials — no lingering energy in 600-800 Hz.
    partials = (
        (1.000, 1.00, 1.25),
        (2.002, 0.22, 0.42),
        (3.004, 0.07, 0.18),
    )
    sig = np.zeros(n)
    for k, amp, decay in partials:
        sig += amp * vel * np.sin(2 * np.pi * freq * k * u) * np.exp(-u / decay)
    att = np.minimum(u / 0.008, 1.0)
    env = att * np.exp(-u / (0.95 + 0.35 * vel))
    rel = max(int(0.08 * sr), 1)
    if rel < n:
        env[-rel:] *= np.linspace(1.0, 0.0, rel)
    return sig * env


def _string_pad(freqs: list[float], length: float, sr: int = SR) -> np.ndarray:
    n = int(round(length * sr))
    u = np.arange(n) / sr
    sig = np.zeros(n)
    for i, f in enumerate(freqs):
        if f >= 520:
            continue
        slow = 0.92 + 0.08 * np.sin(2 * np.pi * (0.04 + 0.007 * i) * u + i)
        tone = 0.90 * np.sin(2 * np.pi * f * u) + 0.08 * np.sin(np.pi * f * u)
        if 2 * f < 500:
            tone += 0.04 * np.sin(4 * np.pi * f * u) * np.exp(-u * 0.25)
        sig += tone * slow * (0.85 if i == 0 else 0.55)
    att = np.minimum(u / 2.2, 1.0)
    rel = np.minimum((length - u) / 2.4, 1.0)
    return sig * np.clip(att * rel, 0.0, 1.0)


def write_news_bed(
    path: str | Path,
    duration: float,
    voice_starts: list[float] | None = None,
    voice_durs: list[float] | None = None,
    sr: int = SR,
) -> Path:
    """Write the default light news-broadcast bed (stereo 48 kHz 16-bit)."""
    try:
        from scipy.signal import butter, sosfilt
        from scipy.io.wavfile import write as scipy_write
    except ImportError as exc:
        raise SystemExit("scipy is required to generate the news-broadcast bed") from exc

    T = float(duration)
    N = max(int(round(T * sr)), 1)
    t = np.arange(N) / sr
    out = np.zeros((N, 2))
    BPM = 80.0
    BEAT = 60.0 / BPM
    BAR = 4.0 * BEAT

    def add(sig: np.ndarray, start: float, left_gain: float, right_gain: float) -> None:
        lo = int(round(start * sr))
        if lo >= N or lo < 0:
            return
        hi = min(N, lo + len(sig))
        n = hi - lo
        if n <= 0:
            return
        out[lo:hi, 0] += left_gain * sig[:n]
        out[lo:hi, 1] += right_gain * sig[:n]

    phrases = [
        (0.0, 12.0, 36, [48, 52, 55]),
        (12.0, 24.0, 33, [45, 48, 52]),
        (24.0, 36.0, 29, [41, 45, 48]),
        (36.0, 48.0, 31, [43, 47, 50]),
        (48.0, T + 2.0, 36, [48, 52, 55]),
    ]
    PAD_OVERLAP = 1.6
    for start, end, root, triad in phrases:
        end_pad = min(float(end) + PAD_OVERLAP, T)
        start_pad = max(0.0, float(start) - 0.15)
        if start_pad >= T:
            continue
        freqs = [midi(m) for m in [root] + triad]
        add(_string_pad(freqs, end_pad - start_pad, sr=sr), start_pad, 0.013, 0.012)

    bar = 0
    while True:
        t0 = bar * BAR
        if t0 >= T - 0.25:
            break
        triad = [48, 52, 55]
        root = 36
        for start, end, r, tri in phrases:
            if start - 1e-6 <= t0 < end:
                triad = tri
                root = r
                break
        lh = root + 12
        vel_lh = 0.38 if bar % 4 != 0 else 0.44
        add(_piano_note(midi(lh), length=2.8, vel=vel_lh, sr=sr), t0, 0.034, 0.030)
        if bar % 2 == 1:
            fifth = triad[-1]
            add(_piano_note(midi(fifth), length=2.2, vel=0.22, sr=sr), t0 + 0.03, 0.016, 0.020)
        rh = triad[1] if (bar % 2 == 0) else triad[-1]
        if rh > 64:
            raise SystemExit(f"piano RH MIDI {rh} too high")
        add(_piano_note(midi(rh), length=2.0, vel=0.30, sr=sr), t0 + 2 * BEAT, 0.020, 0.024)
        bar += 1

    out = sosfilt(butter(2, 60, btype="high", fs=sr, output="sos"), out, axis=0)
    out = sosfilt(butter(2, 2400, btype="low", fs=sr, output="sos"), out, axis=0)
    rms = float(np.sqrt(np.mean(out * out)))
    out *= 0.090 / (rms + 1e-9)

    if voice_starts and voice_durs:
        duck = np.ones(N)
        for st, dur in zip(voice_starts, voice_durs):
            mask = (t > st - 0.08) & (t < st + dur + 0.15)
            duck[mask] = 0.82
        win = np.ones(4801) / 4801
        duck = np.convolve(np.pad(duck, (2400, 2400), mode="edge"), win, mode="valid")
        out *= duck[:, None]

    fade = np.minimum(t / 0.50, 1.0) * np.minimum(np.maximum(T - t, 0.0) / 0.90, 1.0)
    out *= fade[:, None]
    out = np.clip(out, -0.85, 0.85)
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    scipy_write(str(dest), sr, (out * 32767).astype(np.int16))
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="Write TVP news-broadcast BGM and/or CTA chime")
    parser.add_argument("--duration", type=float, default=56.0, help="bed length in seconds")
    parser.add_argument("--output", default="assets/music.wav")
    parser.add_argument("--timings", default="", help="optional timings.json with total/starts/voice_durs")
    parser.add_argument("--chime", default="", help="if set, also write cta_chime.wav to this path")
    args = parser.parse_args()

    duration = args.duration
    starts = durs = None
    if args.timings:
        data = json.loads(Path(args.timings).read_text())
        duration = float(data.get("total", duration))
        starts = list(data.get("starts") or [])
        durs = list(data.get("voice_durs") or [])
    path = write_news_bed(args.output, duration, starts, durs)
    print("News-light bed:", path)
    if args.chime:
        print("CTA chime:", write_cta_chime(args.chime))


if __name__ == "__main__":
    main()
