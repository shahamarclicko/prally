"""Smoke, fire, glows and tyre marks: a sheet of 16 pictures, 256 pixels each, in the order of CELLS."""
import math, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from kit import OUT, tile_noise

N = 256
CELLS = ['smoke0', 'smoke1', 'smoke2', 'smoke3', 'fire0', 'fire1', 'glow', 'ring', 'track', 'splat', 'star', 'marker', 'shade', 'chevron', 'streak', 'burn']
y, x = (np.mgrid[0:N, 0:N] + .5) / N * 2 - 1
R = np.hypot(x, y); A = np.arctan2(y, x)


def ramp(t, stops):
    t = np.clip(t, 0, 1); p = np.array([s[0] for s in stops]); c = np.array([s[1] for s in stops], float) / 255
    return np.stack([np.interp(t, p, c[:, k]) for k in range(3)], -1)


def billow(seed, n=30):
    """A soft heap of smoke, lit from the upper left."""
    r = np.random.default_rng(seed); h = np.zeros((N, N)); w = np.zeros((N, N))
    for _ in range(n):
        a = r.uniform(0, 6.283); q = .46 * math.sqrt(r.random()); s = r.uniform(.24, .44) * (1 - q * .5); cx, cy = math.cos(a) * q, math.sin(a) * q
        d = np.clip(1 - ((x - cx) ** 2 + (y - cy) ** 2) / (s * s), 0, 1); k = d ** 1.5; h = np.maximum(h * .97, k * s * 1.5 + .10 * (1 - q)); w = 1 - (1 - w) * (1 - .55 * k)
    n1 = tile_noise(N, 2.7, seed + 3, low=2); n2 = tile_noise(N, 2.3, seed + 5, low=5); h = gaussian_filter(h, 7) + (n1 - .5) * .16 + (n2 - .5) * .025
    gy, gx = np.gradient(gaussian_filter(h, 5), 2 / N); nz = 1 / np.sqrt(1 + gx * gx + gy * gy); light = np.clip((-gx * -.50 + -gy * -.55) * nz + nz * .68, 0, 1)
    a = np.clip(gaussian_filter(w, 5) * 1.25 - .10 + (n1 - .5) * .50 + (n2 - .5) * .10, 0, 1) * np.clip((.98 - R) * 2.4, 0, 1)
    return np.repeat(np.clip(.66 + .36 * light, 0, 1)[..., None], 3, -1), a ** 1.1


def flame(seed):
    """Fire: a hot middle that breaks up into tongues."""
    n = tile_noise(N, 2.6, seed, low=2); m = tile_noise(N, 2.2, seed + 1, low=5); t = np.clip(1.10 - R * 1.22 + (n - .5) * 1.25 + (m - .5) * .50, 0, 1); t = gaussian_filter(t, 1.2)
    return ramp(t, [(0, (120, 22, 6)), (.20, (214, 60, 12)), (.45, (255, 132, 28)), (.70, (255, 212, 100)), (1, (255, 251, 226))]), np.clip(t * 2.2 - .06, 0, 1) * np.clip((1 - R) * 5, 0, 1)


def white(a): return np.ones((N, N, 3)), np.clip(a, 0, 1)


def draw(name):
    if name.startswith('smoke'): return billow(200 + 17 * int(name[-1]))
    if name.startswith('fire'): return flame(300 + 23 * int(name[-1]))
    if name == 'glow': return white(np.clip(1 - R, 0, 1) ** 2.2)
    if name == 'ring': return white(np.exp(-((R - .80) / .075) ** 2) + .35 * np.clip(1 - np.abs(R - .62) / .3, 0, 1) ** 2 * (R < .86))
    if name == 'track':
        # Two chevron rows of tread, worn and patchy. It runs along y and repeats.
        n = tile_noise(N, 1.5, 401); v = ((y * 4 + np.abs(x) * 1.1) % 1.0); a = (np.abs(x) < .80) * (.55 + .45 * (v < .58)) * np.clip((.80 - np.abs(x)) * 7, 0, 1); return white(a * (.45 + .75 * n))
    if name == 'splat':
        r = np.random.default_rng(7); a = np.zeros((N, N))
        for _ in range(70): b = r.uniform(0, 6.283); q = r.random() ** .6 * .85; s = r.uniform(.03, .20) * (1.1 - q); a = np.maximum(a, np.clip((s - np.hypot(x - math.cos(b) * q, y - math.sin(b) * q)) * 30, 0, 1))
        return white(a)
    if name == 'star': return white(np.exp(-np.abs(x * y) * 260) * np.clip(1 - R, 0, 1) ** 1.6 + np.exp(-R * R * 60))
    if name == 'marker': return white(np.exp(-((R - .86) / .035) ** 2) * (.35 + .65 * (np.cos(A * 3) > -.2)) + np.clip(1 - R / .86, 0, 1) * .10 * (R < .86))
    if name == 'shade': return np.zeros((N, N, 3)), np.clip(1 - R, 0, 1) ** 1.3
    if name == 'chevron': d = np.abs(np.abs(x) * .75 - (y + .35)); return white(np.clip((.17 - d) * 14, 0, 1) * (np.abs(x) < .74))
    if name == 'streak': return white(np.exp(-(x / .16) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .8)
    n = tile_noise(N, 2.4, 411, low=2); return np.repeat((.10 + .10 * n)[..., None], 3, -1), np.clip((1 - R) * 1.7 + (n - .5) * 1.3, 0, 1) * np.clip((1 - R) * 4, 0, 1)


big = np.zeros((4 * N, 4 * N, 4))
for i, name in enumerate(CELLS):
    c, a = draw(name); a = a.copy(); a[:2] = a[-2:] = 0; a[:, :2] = a[:, -2:] = 0
    if name == 'track': a[:2] = a[2]; a[-2:] = a[-3]
    big[i // 4 * N:(i // 4 + 1) * N, i % 4 * N:(i % 4 + 1) * N] = np.dstack([c, a])
Image.fromarray((np.clip(big, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{OUT}/sprites.png'); print('sprites.png')
