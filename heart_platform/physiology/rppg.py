"""Experimental POS-style color projection, with explicit signal quality gating.

This code is not a clinically validated medical measurement algorithm.
"""
import numpy as np
from scipy.signal import butter, detrend, sosfiltfilt, welch


def estimate_hr(timestamps, rgb_values, *, target_fs=30.0, min_seconds=20.0) -> dict:
    times = np.asarray(timestamps, dtype=float)
    rgb = np.asarray(rgb_values, dtype=float)
    if len(times) < 100 or rgb.shape != (len(times), 3):
        return {"status": "insufficient_samples"}
    if not np.all(np.isfinite(times)) or not np.all(np.isfinite(rgb)):
        return {"status": "invalid_signal"}
    if np.any(np.diff(times) <= 0) or times[-1] - times[0] < min_seconds:
        return {"status": "insufficient_duration_or_bad_timestamps"}
    # Uniform resampling is necessary: webcam frames are not collected at exact FPS.
    uniform_t = np.arange(times[0], times[-1], 1.0 / target_fs)
    if len(uniform_t) < int(target_fs * min_seconds):
        return {"status": "insufficient_resampled_samples"}
    channels = np.column_stack([np.interp(uniform_t, times, rgb[:, k]) for k in range(3)])
    mean = channels.mean(axis=0)
    if np.any(mean < 1e-6):
        return {"status": "invalid_color"}
    normalized = channels / mean - 1.0
    # POS chrominance projection; simplified window-level variant of published POS.
    s1 = normalized[:, 1] - normalized[:, 2]
    s2 = -2 * normalized[:, 0] + normalized[:, 1] + normalized[:, 2]
    scale = np.std(s2)
    if scale < 1e-9:
        return {"status": "flat_signal"}
    raw = detrend(s1 + (np.std(s1) / scale) * s2)
    sos = butter(3, [0.7, 3.0], btype="bandpass", fs=target_fs, output="sos")
    filtered = sosfiltfilt(sos, raw)
    freqs, psd = welch(filtered, fs=target_fs, nperseg=min(len(filtered), 1024))
    band = (freqs >= 0.7) & (freqs <= 3.0)
    if not band.any():
        return {"status": "invalid_spectrum"}
    candidate_freqs, candidate_psd = freqs[band], psd[band]
    peak_index = int(np.argmax(candidate_psd))
    peak_hz = float(candidate_freqs[peak_index])
    near_peak = abs(candidate_freqs - peak_hz) <= 0.12
    quality = float(candidate_psd[near_peak].sum() / max(candidate_psd.sum(), 1e-12))
    if quality < 0.50:
        return {"status": "low_signal_quality", "quality": round(quality, 3)}
    return {
        "status": "experimental_estimate", "hr_bpm": round(peak_hz * 60, 1),
        "quality": round(quality, 3), "duration_seconds": round(float(times[-1] - times[0]), 1),
        "disclaimer": "Research rPPG estimate only; verify with reference measurement",
    }
