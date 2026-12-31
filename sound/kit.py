"""Tools for cutting, cleaning and mixing recordings. Everything is mono or (2, n) stereo, 32,000 numbers a second."""
import os, subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 32000
OUT = os.environ.get('PRALLY_SOUND', '/tmp/prally-sound')
os.makedirs(OUT, exist_ok=True)
TAU = 2 * np.pi


def rec(name, start=0.0, end=None, pitch=1.0):
    """A recording from recordings/, or a part of it, optionally played faster (higher) or slower."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recordings', name + '.flac'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float); x = x[secs(start):None if end is None else secs(end)]; return x if pitch == 1.0 else faster(x, pitch)


def faster(x, k):
    """The same sound, k times as fast and as high."""
    if k > 1: x = signal.sosfiltfilt(signal.butter(6, .94 * SR / 2 / k, 'low', fs=SR, output='sos'), x)
    n = int(len(x) / k); return np.interp(np.arange(n) * k, np.arange(len(x)), x)


def lay(*parts):
    """Puts sounds on top of each other: (sound, loudness, start in seconds)."""
    n = max(secs(at) + len(x) for x, _, at in parts); out = np.zeros(n)
    for x, g, at in parts: out[secs(at):secs(at) + len(x)] += x * g
    return out


def secs(t): return int(round(t * SR))
def time(n): return np.arange(n) / SR
def dice(seed): return np.random.default_rng(seed)
def noise(n, seed): return dice(seed).standard_normal(n)
def db(v): return 10 ** (v / 20)


def curve(points, n, smooth=False):
    """A line through (seconds, value) points, n numbers long."""
    t, v = zip(*points); x = np.interp(time(n), t, v)
    if smooth: k = secs(.02); x = np.convolve(np.pad(x, k, mode='edge'), np.hanning(2 * k + 1) / k, 'valid')
    return x


def fall(n, tau, attack=.001):
    t = time(n); return (1 - np.exp(-t / attack)) * np.exp(-t / tau)


def low(x, f, order=2): return signal.sosfilt(signal.butter(order, min(f, SR * .49), 'low', fs=SR, output='sos'), x)
def high(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'high', fs=SR, output='sos'), x)
def band(x, a, b, order=2): return signal.sosfilt(signal.butter(order, [a, min(b, SR * .49)], 'band', fs=SR, output='sos'), x)


def ring(x, f, q):
    """One resonance with a peak of 1."""
    b, a = signal.iirpeak(f, q, fs=SR); return signal.lfilter(b, a, x)


def moving(x, kind, f, q=.8, block=64):
    """A filter whose frequency moves: `f` is as long as `x`. Works in short blocks and keeps its state between them."""
    out = np.empty(len(x)); zi = np.zeros(2)
    for s in range(0, len(x), block):
        w = TAU * min(float(f[s]), SR * .47) / SR; al = np.sin(w) / (2 * q); c = np.cos(w); a = np.array([1 + al, -2 * c, 1 - al])
        b = {'low': np.array([(1 - c) / 2, 1 - c, (1 - c) / 2]), 'high': np.array([(1 + c) / 2, -(1 + c), (1 + c) / 2]), 'band': np.array([al, 0, -al])}[kind]
        out[s:s + block], zi = signal.lfilter(b / a[0], a / a[0], x[s:s + block], zi=zi)
    return out


def sweep(f): return np.cumsum(f) / SR * TAU


def modes(n, parts):
    """Struck metal, wood or glass: a sum of (frequency, loudness, seconds to fade) partials."""
    t = time(n); return sum(a * np.sin(TAU * f * t + k) * np.exp(-t / d) for k, (f, a, d) in enumerate(parts))


def grains(n, rate, make, seed, shape=None):
    """Many tiny sounds at random moments. `make(rng)` returns one. `shape` says how likely each moment is."""
    r = dice(seed); out = np.zeros(n + SR); many = r.poisson(rate * n / SR); p = None if shape is None else shape / shape.sum()
    for at in (r.integers(0, n, many) if p is None else r.choice(n, many, p=p)): g = make(r); out[at:at + len(g)] += g[:len(out) - at]
    return out[:n]


def room(x, length=.5, bright=5000, wet=.25, pre=.012, seed=9, stereo=False):
    """An echoing space, from noise that dies away faster at the top."""
    n = secs(length * 1.4); r = dice(seed); outs = []
    for _ in range(2 if stereo else 1):
        h = r.standard_normal(n) * np.exp(-time(n) * 6.9 / length); h = .55 * low(h, bright * .35) * 1.6 + .45 * low(h, bright) * np.exp(-time(n) * 5 / length); h = high(h, 160); h /= np.sqrt((h ** 2).sum())
        outs.append(np.concatenate([np.zeros(secs(pre)), h]))
    y = x if x.ndim == 2 else np.stack([x] * len(outs)); m = y.shape[1] + len(outs[0]) - 1; w = np.stack([signal.fftconvolve(y[k % len(y)], outs[k])[:m] for k in range(len(outs))]); d = np.zeros_like(w); d[:, :y.shape[1]] = y
    z = d + w * wet; return z if stereo else z[0]


def around(x, response):
    """Filters a loop so that its end still meets its beginning. `response(f)` gives the loudness at each frequency."""
    f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x) * response(np.maximum(f, 1.0)), len(x))


def peak(f, at, q): return 1 / np.sqrt(1 + (q * (f / at - at / f)) ** 2)
def under(f, at, n=2): return 1 / np.sqrt(1 + (f / at) ** (2 * n))
def over(f, at, n=2): return 1 / np.sqrt(1 + (at / f) ** (2 * n))


def grit(x, drive): return np.tanh(x * drive) / np.tanh(drive)
def level(x, top=.9): return x * (top / max(np.abs(x).max(), 1e-9))


def tidy(x, top=.9, fade=.01):
    """Ready to use: no rumble, a clean end, a known peak."""
    x = high(x, 30); k = secs(fade); x = x.copy(); x[-k:] *= np.linspace(1, 0, k) ** 2; x[:16] *= np.linspace(0, 1, 16); return level(x, top)


def loudness(x):
    """Roughly how loud it is to an ear, in dB, over its loudest 0.4 seconds."""
    y = x if x.ndim == 1 else np.sqrt((x ** 2).mean(0)); b = signal.butter(2, 60, 'high', fs=SR, output='sos'); s = signal.butter(1, 1500, 'high', fs=SR, output='sos'); y = signal.sosfilt(b, y) + .6 * signal.sosfilt(s, y)
    k = min(secs(.4), len(y)); e = np.convolve(y ** 2, np.ones(k) / k, 'valid'); return 10 * np.log10(e.max() + 1e-12)


def save(name, x):
    wavfile.write(f'{OUT}/{name}.wav', SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16)); return x
