"""
Signal processing utilities for SignalViz.

Supports:
- Audio files: WAV, FLAC, OGG  (via soundfile)
- Raw arrays:  .npy, .csv

The loader intentionally avoids MP3 because native MP3 codec DLLs
are blocked by Device Guard on this machine. Convert MP3 → WAV
before uploading (ffmpeg is blocked too, so use an online converter
or Audacity on another machine).
"""

import os
import numpy as np


# ─────────────────────────────────────────────────────────────────
#  LOADER
# ─────────────────────────────────────────────────────────────────
def load_signal(file_path: str):
    """
    Load a signal file and return (samples: np.ndarray float32, sample_rate: int).

    Supported formats:
      • .npy      → raw NumPy array
      • .csv      → comma-separated numeric values
      • .wav      → via soundfile
      • .flac     → via soundfile
      • .ogg      → via soundfile
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Not a regular file: {file_path}")

    if os.path.getsize(file_path) == 0:
        raise ValueError(f"Empty file: {file_path}")

    lower = file_path.lower()

    # ---- Raw arrays ------------------------------------------------
    if lower.endswith(".npy"):
        data = np.load(file_path)
        return data.flatten().astype(np.float32), 1000

    if lower.endswith(".csv"):
        data = np.loadtxt(file_path, delimiter=",")
        return data.flatten().astype(np.float32), 1000

    # ---- Audio via soundfile ---------------------------------------
    try:
        import soundfile as sf
        samples, sr = sf.read(file_path, dtype="float32", always_2d=False)
        if samples.ndim > 1:
            samples = samples.mean(axis=1)  # mix to mono
        return samples.astype(np.float32), int(sr)
    except ImportError:
        raise RuntimeError(
            "soundfile is not installed. Run:  pip install soundfile"
        )
    except Exception as exc:
        raise RuntimeError(
            f"Could not decode audio file:\n  {file_path}\n"
            f"Size: {os.path.getsize(file_path)} bytes\n"
            f"Error: {type(exc).__name__}: {exc}\n\n"
            f"If this is an MP3, convert it to WAV first — MP3 codecs "
            f"are blocked on this machine."
        )


# ─────────────────────────────────────────────────────────────────
#  WAVEFORM (time domain)
# ─────────────────────────────────────────────────────────────────
def waveform_data(samples: np.ndarray, sr: int, max_points: int = 2000):
    """
    Downsample the waveform to at most `max_points` points for browser
    rendering. For long signals we compute the RMS envelope so the visual
    shape is preserved.
    """
    n = len(samples)
    if n == 0:
        return {"time": [], "amplitude": []}

    if n > max_points:
        chunk = n // max_points
        if chunk < 1:
            chunk = 1
        trimmed = samples[: chunk * max_points].reshape(-1, chunk)
        y = np.sqrt(np.mean(trimmed ** 2, axis=1))
        t = np.linspace(0, n / sr, len(y))
    else:
        y = samples
        t = np.linspace(0, n / sr, n)

    return {"time": t.tolist(), "amplitude": y.tolist()}


# ─────────────────────────────────────────────────────────────────
#  FFT SPECTRUM (frequency domain)
# ─────────────────────────────────────────────────────────────────
def fft_spectrum(samples: np.ndarray, sr: int, max_freq_bins: int = 1024):
    """
    Compute a single-sided amplitude spectrum (in dB) using a Hann window
    to reduce spectral leakage.
    """
    n = len(samples)
    if n == 0:
        return {"frequency": [], "magnitude_db": []}

    window = np.hanning(n)
    windowed = samples * window
    fft_vals = np.fft.rfft(windowed)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)

    magnitude = np.abs(fft_vals)
    magnitude_db = 20 * np.log10(magnitude + 1e-12)

    if len(freqs) > max_freq_bins:
        step = len(freqs) // max_freq_bins
        freqs = freqs[::step]
        magnitude_db = magnitude_db[::step]

    return {
        "frequency": freqs.tolist(),
        "magnitude_db": magnitude_db.tolist(),
    }


# ─────────────────────────────────────────────────────────────────
#  STFT SPECTROGRAM (time-frequency)
# ─────────────────────────────────────────────────────────────────
def spectrogram_data(
    samples: np.ndarray,
    sr: int,
    n_fft: int = 2048,
    hop_length: int = 512,
):
    """
    Compute an STFT spectrogram (in dB) with a Hann window and 75% overlap.
    Returns frequency axis, time axis, and a 2D magnitude matrix Z.
    """
    import librosa

    if len(samples) == 0:
        return {"frequency": [], "time": [], "z": []}

    n_fft = min(n_fft, len(samples))
    hop_length = max(1, min(hop_length, n_fft // 2))

    stft = librosa.stft(samples, n_fft=n_fft, hop_length=hop_length, window="hann")
    magnitude = np.abs(stft)
    magnitude_db = librosa.amplitude_to_db(magnitude, ref=np.max)

    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    times = librosa.frames_to_time(
        np.arange(magnitude.shape[1]), sr=sr, hop_length=hop_length
    )

    # Downsample frequency rows for browser performance
    if magnitude_db.shape[0] > 256:
        step = magnitude_db.shape[0] // 256
        freqs = freqs[::step]
        magnitude_db = magnitude_db[::step, :]

    return {
        "frequency": freqs.tolist(),
        "time": times.tolist(),
        "z": magnitude_db.tolist(),
    }