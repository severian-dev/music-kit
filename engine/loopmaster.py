"""The plain loop master play_theme3 and play_theme4 use: a gain to -14 LUFS and ffmpeg's limiter. (render_song.py masters with mix5.)"""
SR = 48000


def master(st, out, gain=None):
    """to -14 LUFS, or by the gain given; fades the last 2 s; writes 24-bit. Returns (seconds, LUFS, the gain used)"""
    import os, subprocess, tempfile
    import numpy as np, pyloudnorm as pyln, soundfile as sf
    m = pyln.Meter(SR); gain = 10 ** ((-14 - m.integrated_loudness(st)) / 20) if gain is None else gain; st = st * gain
    if float(np.abs(st).max()) > 0.89:
        L = len(st)
        with tempfile.TemporaryDirectory() as dd:
            a, b = f"{dd}/in.wav", f"{dd}/out.wav"
            sf.write(a, np.concatenate([np.zeros((SR, 2)), st, np.zeros((SR, 2))]), SR, subtype="FLOAT")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a, "-af", "alimiter=limit=0.8913:attack=5:release=80:level=false", "-c:a", "pcm_f32le", b], check=True)
            z = sf.read(b, always_2d=True)[0]
        n = min(96000, L)
        dly = max(range(0, 1201), key=lambda k: float(np.dot(z[SR + k:SR + k + n, 0], st[:n, 0]))); st = z[SR + dly:SR + dly + L]
    st[-2 * SR:] *= np.linspace(1, 0, 2 * SR)[:, None]; sf.write(out, st, SR, subtype="PCM_24")
    return round(len(st) / SR, 1), round(m.integrated_loudness(st), 1), gain
