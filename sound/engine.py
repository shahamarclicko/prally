"""Turns a recording of a car being revved into loops of one steady pitch, by following the pitch and undoing it."""
import numpy as np
from kit import *


def follow(x, lo, hi, hop=320, win=3200):
    """The pitch every 10 ms, chosen so that it never jumps."""
    y = band(x, 45, 1000); n = (len(x) - win) // hop; grid = np.exp(np.linspace(np.log(lo), np.log(hi), 160)); R = np.zeros((n, len(grid)))
    for k in range(n):
        w = y[k * hop:k * hop + win] * np.hanning(win); a = signal.correlate(w, w, 'full', method='fft')[win - 1:]; a /= a[0] + 1e-9; R[k] = np.interp(SR / grid, np.arange(len(a)), a)
    cost = -R; best = cost[0].copy(); back = np.zeros((n, len(grid)), int); d = np.abs(np.arange(len(grid))[:, None] - np.arange(len(grid))[None]) * .035
    for k in range(1, n): t = best[:, None] + d; back[k] = t.argmin(0); best = t.min(0) + cost[k]
    path = [int(best.argmin())]
    for k in range(n - 1, 0, -1): path.append(back[k][path[-1]])
    path = np.array(path[::-1]); f = np.convolve(np.pad(grid[path], 4, mode='edge'), np.ones(9) / 9, 'valid'); return (np.arange(n) * hop + win / 2) / SR, f, R[np.arange(n), path]


def steady(x, t, f, a, b, to):
    """The stretch from a to b seconds, bent so that its pitch is `to` all the way."""
    i = np.arange(secs(a), secs(b)); fi = np.interp(i / SR, t, f); ph = np.cumsum(fi) / SR; ph -= ph[0]; n = int(ph[-1] / to * SR); at = np.interp(np.arange(n) / SR * to, ph, i); k = at.astype(int); u = at - k; return x[k] * (1 - u) + x[np.minimum(k + 1, len(x) - 1)] * u


def round_and_round(x, pitch, over_=.35):
    """A loop: a whole number of beats long, with its end folded over its beginning where they match best."""
    per = SR / pitch; k = int(round(over_ * SR / per) * per); n = len(x) - k; n = int(round(int(n / per) * per)); best = max(range(-int(per / 2), int(per / 2)), key=lambda s: float(np.dot(x[200:200 + k], x[n + s + 200 - 0:n + s + 200 + k][:k])) if n + s + 200 + k <= len(x) else -1e9); n += best
    w = np.linspace(0, 1, k); y = x[:n].copy(); tail = x[n:n + k]; tail = np.pad(tail, (0, k - len(tail))); y[:k] = y[:k] * w + tail * (1 - w); return y


def even(x, t=.06):
    """Takes out slow changes of loudness."""
    k = secs(t); e = np.sqrt(np.convolve(np.pad(x, k, mode='wrap') ** 2, np.hanning(2 * k + 1) / k, 'valid')); return x / (e + e.mean() * .15)


def chain(parts, to, seam=.05):
    """Several pulls of the engine, all bent to one pitch and joined beat to beat."""
    per = SR / to; k = secs(seam); out = None
    for name, lo, hi, a, b in parts:
        x = rec(name); t, f, _ = follow(x, lo, hi); y = even(steady(x, t, f, a, b, to))
        if out is None: out = y; continue
        s = max(range(int(per) + 1), key=lambda s: float(np.dot(out[-k:], y[s:s + k]))); y = y[s:]; w = np.linspace(0, 1, k); out = np.concatenate([out[:-k], out[-k:] * (1 - w) + y[:k] * w, y[k:]])
    return round_and_round(out, to)


def calm(x):
    """Evens out each part of the tone by itself, or the loop would be heard going round."""
    edges = (0, 200, 480, 1100, 2600, SR / 2); f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x); out = np.zeros(len(x))
    for a, b in zip(edges, edges[1:]): y = np.fft.irfft(np.where((f >= a) & (f < b), X, 0), len(x)); g = np.sqrt((y ** 2).mean()); z = even(y, .09); out += z * g / (np.sqrt((z ** 2).mean()) + 1e-9)
    return out


def bangs(per, cycles, seed):
    """The clean part of a four-cylinder engine: uneven firing through an exhaust pipe. A cycle is four bangs."""
    n = int(round(per * 4 * cycles)); r = dice(seed); x = np.zeros(n)
    for c in range(cycles):
        for off, amp in ((0, 1), (.268, .80), (.5, .95), (.741, .74)):
            at = (c + off + r.normal(0, .0022)) * per * 4; m = secs(.012); t = time(m) + (np.ceil(at) - at) / SR; np.add.at(x, (int(np.ceil(at)) + np.arange(m)) % n, amp * r.uniform(.9, 1.08) * (1 - np.exp(-t / .00035)) * np.exp(-t / .0024))
    return x - x.mean()


# The pitch each loop has when it is played at its own speed, in bangs a second. The game knows these numbers too.
LOW, HIGH = 88.0, 128.0


def loops():
    """An engine turning slowly and one turning fast: real recordings with a clean layer underneath."""
    out = []
    for to, parts, dark, drive, clean in ((LOW, [('car-1', 62, 170, .56, 1.22), ('car-2', 62, 170, .80, 1.30), ('car-1', 62, 170, 2.74, 3.06)], 1000, 1.8, .55), (HIGH, [('car-1', 62, 170, 1.15, 1.62), ('car-1', 62, 170, 2.98, 3.56), ('car-2', 62, 170, 1.28, 1.62)], 2400, 2.4, .50)):
        x = calm(chain(parts, to)); cycles = int(round(len(x) * to / SR / 4)); n = int(round(cycles * 4 * SR / to)); x = np.interp(np.arange(n) * len(x) / n, np.arange(len(x) + 1), np.append(x, x[0]))
        x = level(around(x, lambda f: over(f, 60) * (1 + 1.2 * peak(f, 170, 1.2) + .5 * peak(f, 1100, .8)) * under(f, 7000, 1))); y = bangs(SR / to, cycles, 91); y = np.resize(y, n)
        y = level(around(y, lambda f: over(f, 48) * (1.5 * peak(f, to / 2, 1.2) + 1.6 * peak(f, 190, 1.6) + 1.1 * peak(f, 430, 2.2) + .75 * peak(f, 940, 2.4) + .5 * peak(f, 2100, 2)) * under(f, dark, 1))); out.append(level(grit(level(x + clean * y), drive), .8))
    return out
