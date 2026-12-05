"""Tiny audio effects (numpy only): dark EQ, voice doubling, reverb, and a chain."""
import json
from pathlib import Path

import numpy as np

DEFAULT = {"dark": 0.3, "double": 0.0, "wet": 0.2, "rt60": 0.7, "breath": 0.0, "shift": 0.0}


def dark(a: np.ndarray, sr: int, amount: float) -> np.ndarray:
    """Warmer/darker: +low shelf below 300 Hz, soft cut above 5 kHz (amount 0..1)."""
    if amount <= 0:
        return a
    spec = np.fft.rfft(a)
    f = np.fft.rfftfreq(len(a), 1 / sr)
    gain = 1 + 0.9 * amount / (1 + (f / 300) ** 2)          # up to ~ +5.6 dB lows
    gain *= 1 / (1 + (f / (9000 - 5500 * amount)) ** 2)     # high cut 9 kHz -> 3.5 kHz
    return np.fft.irfft(spec * gain, len(a)).astype("float32")


def _shift(a: np.ndarray, cents: float, delay_s: float, sr: int) -> np.ndarray:
    """Delayed copy with small pitch detune (resampling by 2**(cents/1200))."""
    ratio = 2 ** (cents / 1200)
    idx = np.arange(0, len(a) - 1, ratio)
    y = np.interp(idx, np.arange(len(a)), a)
    d = int(delay_s * sr)
    out = np.zeros(d + len(y))
    out[d:] = y
    return out


def double(a: np.ndarray, sr: int, amount: float) -> np.ndarray:
    """Doubled voice: two detuned, delayed copies (-9 and +9 cents, 18/30 ms) under the original."""
    if amount <= 0:
        return a
    l = _shift(a, -9, 0.018, sr)
    r = _shift(a, +9, 0.030, sr)
    n = max(len(a), len(l), len(r))
    out = np.zeros(n)
    out[: len(a)] += a
    out[: len(l)] += 0.55 * amount * l
    out[: len(r)] += 0.55 * amount * r
    return (out / max(np.abs(out).max(), 1e-9) * np.abs(a).max()).astype("float32")


def reverb(a: np.ndarray, sr: int, wet: float = 0.15, rt60: float = 0.45) -> np.ndarray:
    """Room reverb: convolve with a decaying-noise impulse response, mix `wet` (0..1)."""
    if wet <= 0:
        return a
    rng = np.random.default_rng(0)
    n = int(sr * rt60)
    t = np.arange(n) / sr
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)  # -60 dB at rt60
    ir[: int(0.012 * sr)] *= np.linspace(0, 1, int(0.012 * sr))  # soft attack
    ir /= np.abs(ir).sum()
    size = len(a) + n
    nfft = 1 << (size - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(a, nfft) * np.fft.rfft(ir, nfft), nfft)[:size]
    y *= np.abs(a).max() / max(np.abs(y).max(), 1e-9) * 1.6   # reverb tail audibly present
    out = np.zeros(size)
    out[: len(a)] += (1 - wet) * a
    out += wet * y
    return (out / max(np.abs(out).max(), 1e-9) * np.abs(a).max()).astype("float32")


def pitch_shift(a: np.ndarray, st: float) -> np.ndarray:
    """Lower/raise pitch by `st` semitones via resampling (also changes length: compensate in speed)."""
    if st == 0:
        return a
    r = 2 ** (st / 12)
    return np.interp(np.arange(0, len(a) - 1, r), np.arange(len(a)), a).astype("float32")


def breath(a: np.ndarray, sr: int, amount: float) -> np.ndarray:
    """Airy, intimate touch: high-passed noise that follows the voice loudness."""
    if amount <= 0:
        return a
    rng = np.random.default_rng(1)
    n = rng.standard_normal(len(a))
    spec = np.fft.rfft(n)
    f = np.fft.rfftfreq(len(a), 1 / sr)
    n = np.fft.irfft(spec * (f > 2500) / (1 + (f / 9000) ** 2), len(a))
    env = np.abs(a)
    k = int(sr * 0.03)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    n *= env / max(env.max(), 1e-9) / max(np.abs(n).max(), 1e-9) * np.abs(a).max()
    return (a + amount * 0.6 * n).astype("float32")


def chain(a: np.ndarray, sr: int, p: dict | None = None) -> np.ndarray:
    p = {**DEFAULT, **(p or {})}
    a = pitch_shift(a, p["shift"])
    a = breath(double(dark(a, sr, p["dark"]), sr, p["double"]), sr, p["breath"])
    return reverb(a, sr, p["wet"], p["rt60"])


def load_params(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else dict(DEFAULT)
