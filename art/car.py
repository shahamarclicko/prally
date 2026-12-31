"""The rally car. The body is one curved sheet, like pressed steel, cut into a long painted strip (nose, bonnet, glass, roof, tail)
and two sides. Everything is built nose towards north, in real metres, then enlarged for the game."""
import math
import numpy as np
from shape import *

GAME = 1.29
WHEEL_R, AXLE_F, AXLE_R, TRACK = 0.335, 1.28, -1.27, 0.80

# Places on the livery picture, in parts of its width and height. The game picks one of four liveries on the sheet.
STRIP = (0.0, 0.0, 0.40, 1.0)
SIDE_L = (0.40, 0.0, 0.56, 1.0)
SIDE_R = (0.56, 0.0, 0.72, 1.0)
WING = (0.72, 0.0, 1.0, 0.10)
BLACK = (0.73, 0.115, 0.80, 0.135)
CHROME = (0.82, 0.115, 0.89, 0.135)
LAMP = (0.905, 0.105, 0.995, 0.15)
BODY = (0.73, 0.145, 0.80, 0.165)
ACCENT = (0.82, 0.145, 0.89, 0.165)
WHEEL = (0.72, 0.17, 1.0, 0.45)
TREAD = (0.72, 0.46, 1.0, 0.53)

# Along the car: place, height in the middle, then for the outer lines (inner bonnet, bonnet edge or roof edge, belt,
# widest upper, widest lower, sill): half width, height, and how far back they sit from the middle.
#        y      z     x1    z1    b1    x2    z2    b2    x3    z3    b3    x4    z4    b4    x5    z5    b5    x6    z6
S = [
    (1.975, 0.175, 0.36, 0.175, .010, 0.64, 0.175, .060, 0.80, 0.18, .19, 0.84, 0.18, .26, 0.84, 0.18, .26, 0.80, 0.17),
    (2.075, 0.300, 0.36, 0.300, .010, 0.64, 0.300, .060, 0.81, 0.30, .20, 0.86, 0.28, .30, 0.87, 0.25, .30, 0.83, 0.19),
    (2.085, 0.480, 0.36, 0.480, .012, 0.64, 0.480, .070, 0.81, 0.48, .21, 0.87, 0.43, .32, 0.88, 0.32, .32, 0.84, 0.20),
    (2.010, 0.640, 0.36, 0.640, .015, 0.64, 0.640, .080, 0.80, 0.66, .20, 0.88, 0.56, .30, 0.89, 0.40, .30, 0.85, 0.21),
    (1.900, 0.735, 0.38, 0.735, .015, 0.65, 0.740, .060, 0.80, 0.77, .12, 0.90, 0.68, .16, 0.915, 0.45, .16, 0.86, 0.21),
    (1.550, 0.815, 0.38, 0.820, .010, 0.66, 0.815, .020, 0.81, 0.850, .03, 0.92, 0.74, .03, 0.935, 0.47, .03, 0.87, 0.21),
    (1.150, 0.880, 0.38, 0.885, .006, 0.66, 0.875, .010, 0.81, 0.900, .01, 0.92, 0.77, .01, 0.930, 0.47, .01, 0.87, 0.21),
    (0.800, 0.935, 0.38, 0.930, .020, 0.68, 0.915, .080, 0.81, 0.925, .05, 0.885, 0.78, .00, 0.895, 0.47, .00, 0.86, 0.21),
    (0.140, 1.375, 0.34, 1.365, .020, 0.575, 1.325, .075, 0.805, 0.955, .02, 0.875, 0.80, .00, 0.885, 0.47, .00, 0.86, 0.21),
    (-0.42, 1.425, 0.34, 1.415, .000, 0.585, 1.375, .000, 0.805, 0.970, .00, 0.880, 0.81, .00, 0.890, 0.47, .00, 0.86, 0.21),
    (-1.12, 1.395, 0.34, 1.385, .000, 0.575, 1.345, .000, 0.810, 0.990, .00, 0.915, 0.82, .00, 0.930, 0.48, .00, 0.87, 0.21),
    (-1.46, 1.345, 0.34, 1.335, -.01, 0.560, 1.295, -.03, 0.810, 0.990, -.06, 0.915, 0.82, -.04, 0.930, 0.48, -.04, 0.87, 0.21),
    (-1.84, 0.985, 0.36, 0.985, -.01, 0.620, 0.980, -.05, 0.790, 0.965, -.13, 0.890, 0.80, -.18, 0.900, 0.48, -.18, 0.86, 0.21),
    (-1.945, 0.80, 0.36, 0.800, -.01, 0.640, 0.800, -.05, 0.785, 0.790, -.15, 0.870, 0.70, -.24, 0.880, 0.45, -.24, 0.85, 0.21),
    (-2.030, 0.62, 0.36, 0.620, -.01, 0.650, 0.620, -.06, 0.800, 0.610, -.18, 0.870, 0.56, -.28, 0.880, 0.40, -.28, 0.85, 0.21),
    (-2.050, 0.42, 0.36, 0.420, -.01, 0.650, 0.420, -.06, 0.800, 0.410, -.19, 0.860, 0.38, -.28, 0.870, 0.32, -.28, 0.84, 0.20),
    (-1.960, 0.20, 0.36, 0.200, -.01, 0.640, 0.200, -.05, 0.780, 0.200, -.16, 0.830, 0.20, -.24, 0.840, 0.19, -.24, 0.81, 0.18),
]
# Lines that stay sharp: rows (across the car) and columns (along it). 3 is a knife edge, 2 a pressed edge.
SHARP_ROWS = {0: 3, 4: 2, 7: 3, 8: 2, 11: 2, 12: 3, 16: 3}
SHARP_COLS = {0: 1, 2: 2, 3: 3, 6: 3}


def basis(t):
    return np.array([(1 - t) ** 3, 3 * t ** 3 - 6 * t ** 2 + 4, -3 * t ** 3 + 3 * t ** 2 + 3 * t + 1, t ** 3]) / 6


def body(per_row=4, per_col=3):
    P = np.zeros((len(S), 7, 3))
    for i, r in enumerate(S):
        y, z = r[0], r[1]; P[i, 0] = (0, y, z)
        for j in range(1, 6): x, zz, b = r[2 + (j - 1) * 3:5 + (j - 1) * 3]; P[i, j] = (x, y - b, zz)
        P[i, 6] = (r[17], y - r[16], r[18])
    rows = [i for i in range(len(S)) for _ in range(SHARP_ROWS.get(i, 1))]
    cols = [j for j in range(7) for _ in range(SHARP_COLS.get(j, 1))]
    Q = P[rows][:, cols]
    # Mirror across the middle so the sheet is smooth there.
    Q = np.concatenate([Q[:, 1:2] * np.array([-1, 1, 1]), Q], 1)
    cols = [-1] + cols

    def spans(idx, per):
        out = []
        for a in range(len(idx) - 3):
            for k in range(per): out.append((a, k / per))
        out.append((len(idx) - 4, 1.0)); return out
    U = spans(rows, per_row); W = spans(cols, per_col)
    G = np.zeros((len(U), len(W), 3)); ru = np.zeros(len(U)); cw = np.zeros(len(W))
    for a, (i, t) in enumerate(U):
        bu = basis(t); ru[a] = bu @ np.array(rows[i:i + 4], float)
        for b, (j, s) in enumerate(W):
            bw = basis(s); G[a, b] = np.einsum('i,j,ijk', bu, bw, Q[i:i + 4, j:j + 4]); cw[b] = bw @ np.array(cols[j:j + 4], float)
    return G, ru, cw


def dedupe(G, ru, cw):
    keep = [0] + [i for i in range(1, len(ru)) if np.abs(G[i] - G[i - 1]).max() > 1e-4]; G = G[keep]; ru = ru[keep]
    keep = [0] + [j for j in range(1, len(cw)) if np.abs(G[:, j] - G[:, j - 1]).max() > 1e-4]; return G[:, keep], ru, cw[keep]


def spine():
    """Distance along the middle of the car from under the nose to under the tail, for each line in S."""
    p = np.array([(r[0], r[1]) for r in S]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); return d / d[-1], d[-1]


def split_normals(G, ru, cw):
    """Normals that stay hard across sharp lines."""
    a = np.gradient(G, axis=1); b = np.gradient(G, axis=0); n = np.cross(b, a); return n / np.maximum(np.linalg.norm(n, axis=-1), 1e-9)[..., None]


def arches(G):
    """Cuts round openings for the wheels by pushing the sheet out to a circle."""
    for ya in (AXLE_F, AXLE_R):
        R = 0.405; dy = G[..., 1] - ya; dz = G[..., 2] - 0.315; r = np.hypot(dy, dz)
        k = (r < R) & (np.abs(G[..., 0]) > 0.70)
        s = R / np.maximum(r, 1e-6)
        ny = np.where(k, ya + dy * s, G[..., 1]); nz = np.where(k, 0.315 + dz * s, G[..., 2])
        low = k & (dz < 0); ny = np.where(low, ya + np.sign(dy) * R, ny); nz = np.where(low, G[..., 2], nz)
        G[..., 1] = ny; G[..., 2] = nz
    return G


def build(per_row=3, per_col=2):
    out = Mesh()
    G, ru, cw = dedupe(*body(per_row, per_col))
    line, _ = spine()
    belt = int(np.argmin(np.abs(cw - 3)))
    where = np.interp(ru, np.arange(len(S)), line)
    paint = (0, 1.0, 0, 1)
    # Sharp rows split the strip so light breaks on them.
    cuts = [0] + [int(np.argmin(np.abs(ru - r))) for r in (7, 12)] + [len(ru) - 1]
    for side in (1, -1):
        top = G[:, :belt + 1].copy(); top[..., 0] *= side
        for a, b in zip(cuts[:-1], cuts[1:]):
            q = top[a:b + 1]; f = cw[:belt + 1] / 3
            T = np.stack(np.meshgrid(0.5 + 0.5 * side * f, where[a:b + 1]), -1)
            out.join(grid(q, cell(STRIP, T, 0.0), paint, flip=side > 0))
        s = arches(G[:, belt:].copy()); s[..., 0] *= side
        yy = (2.12 - s[..., 1]) / 4.24; zz = np.clip((1.02 - s[..., 2]) / 0.86, 0, 1)
        T = np.stack([zz if side > 0 else 1 - zz, yy], -1)
        panel = grid(s, cell(SIDE_R if side > 0 else SIDE_L, T, 0.0), paint, flip=side > 0)
        mid = panel.v[panel.f].mean(1); open_ = np.zeros(len(mid), bool)
        for ya in (AXLE_F, AXLE_R): open_ |= np.hypot(mid[:, 1] - ya, np.maximum(mid[:, 2], 0.24) - 0.315) < 0.392
        panel.f = panel.f[~open_]; out.join(panel)
    out.join(box((1.52, 3.5, 0.55), BLACK, (0, 0, 0, 0.12), centre=(0, 0, 0.47)))
    # Flared arches.
    for side in (1, -1):
        for ya in (AXLE_F, AXLE_R):
            a = np.linspace(math.radians(-8), math.radians(188), 15); P = []
            for r, x in ((0.400, 0.60), (0.395, 0.915), (0.420, 0.955), (0.462, 0.945), (0.490, 0.900)):
                P.append(np.stack([np.full_like(a, x * side), ya + np.cos(a) * r, 0.315 + np.sin(a) * r], -1))
            P = np.array(P); T = np.stack(np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 5)), -1)
            out.join(grid(P, cell(BLACK, T), (0, 0.35, 0, 1), flip=side < 0))
    # Front splitter, side skirts and rear diffuser.
    out.join(box((1.62, 0.34, 0.035), BLACK, (0, 0.2, 0, 1), centre=(0, 1.98, 0.165), bevel=0.012))
    for side in (1, -1): out.join(box((0.10, 1.72, 0.07), BLACK, (0, 0.2, 0, 1), centre=(0.90 * side, 0, 0.20), bevel=0.02))
    out.join(box((1.35, 0.26, 0.10), BLACK, (0, 0.2, 0, 1), centre=(0, -1.99, 0.22), bevel=0.02))
    # Wing on two struts, with end plates.
    a = np.linspace(-1, 1, 9); prof = [(-0.02, 0.0), (0.05, 0.030), (0.16, 0.034), (0.30, 0.006), (0.16, 0.004), (0.05, 0.002), (-0.02, 0.0)]
    P = np.array([[(0.80 * x, -1.52 - p, 1.475 + h + 0.018 * (1 - x * x) + p * 0.22) for x in a] for p, h in prof])
    T = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, len(prof))), -1); T[..., 1] = np.clip((0.30 - np.array([p for p, _ in prof]))[:, None] / 0.32, 0, 1) * 0 + np.array([1 - (p + 0.02) / 0.32 for p, _ in prof])[:, None]; T[..., 1] = 1 - T[..., 1]; out.join(grid(P, cell(WING, T, 0.02), (0, 0.9, 0, 1), flip=False))
    for side in (1, -1):
        out.join(box((0.022, 0.40, 0.17), ACCENT, (0, 0.8, 0, 1), centre=(0.805 * side, -1.69, 1.475), bevel=0.006))
        out.join(box((0.035, 0.22, 0.20), BLACK, (0, 0.4, 0, 1), centre=(0.42 * side, -1.56, 1.40), bevel=0.008), at=(0, 0, 0))
    # Roof scoop, mirrors, lamp pod, exhaust, mud flaps, aerial.
    P = np.array([[(x * w, y, z) for x in (-1, -0.7, 0, 0.7, 1)] for y, z, w in ((0.02, 1.365, 0.20), (0.03, 1.475, 0.19), (-0.18, 1.480, 0.19), (-0.42, 1.420, 0.17))])
    P[:, 0, 2] = [1.35, 1.38, 1.39, 1.40]; P[:, 4, 2] = P[:, 0, 2]
    T = np.stack(np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 4)), -1); out.join(grid(P, cell(BODY, T), (0, 0.9, 0, 1), flip=True))
    out.join(box((0.30, 0.02, 0.055), BLACK, (0, 0, 0, 0.4), centre=(0, 0.036, 1.425)))
    for side in (1, -1):
        out.join(ball(1, BODY, (0, 1, 0, 1), 10, 6, (0.105, 0.065, 0.062)), at=(0.945 * side, 0.60, 1.00))
        out.join(tube([(0.80 * side, 0.60, 0.95), (0.90 * side, 0.60, 0.985)], 0.022, 5, BLACK, (0, 0.2, 0, 1)))
        out.join(box((0.26, 0.015, 0.22), ACCENT, (0, 0.2, 0, 1), centre=(0.80 * side, AXLE_R - 0.44, 0.20)))
        out.join(box((0.24, 0.015, 0.20), ACCENT, (0, 0.2, 0, 1), centre=(0.80 * side, AXLE_F - 0.44, 0.19)))
    out.join(box((1.02, 0.07, 0.16), BLACK, (0, 0.5, 0, 1), centre=(0, 1.96, 0.715), bevel=0.02))
    for x in (-0.375, -0.125, 0.125, 0.375):
        out.join(tube([(x, 1.93, 0.765), (x, 2.030, 0.765)], [0.084, 0.096], 12, BLACK, (0, 0.6, 0, 1)))
        v = [[x, 2.034, 0.765]] + [[x + 0.090 * math.cos(t), 2.031, 0.765 + 0.090 * math.sin(t)] for t in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
        f = [[0, 1 + (i + 1) % 14, 1 + i] for i in range(14)]; t = [[0.5, 0.5]] + [[0.5 + 0.48 * math.cos(q), 0.5 + 0.48 * math.sin(q)] for q in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
        out.add(v, f, [[0, 1, 0]] * 15, cell(LAMP, t), (0, 1, 0, 1))
    out.join(tube([(-0.48, -1.95, 0.24), (-0.48, -2.13, 0.25)], 0.052, 10, CHROME, (0, 1, 0, 1), caps=False))
    out.join(tube([(0.25, -0.95, 1.40), (0.27, -1.10, 1.78)], [0.010, 0.005], 4, BLACK, (0, 0, 0.0, 1)))
    return out


def wheel(sides=24):
    """One wheel, its axle along x, the painted face looking right."""
    w = 0.115; r = WHEEL_R; out = Mesh()
    prof = [(0.20, w * 0.80), (0.232, w), (0.300, w * 1.02), (r - 0.012, w * 0.86), (r, w * 0.62), (r, -w * 0.62), (r - 0.012, -w * 0.86), (0.300, -w), (0.20, -w)]
    a = np.linspace(0, 2 * np.pi, sides + 1); P = np.array([[(x, math.cos(t) * q, math.sin(t) * q) for t in a] for q, x in prof])
    d = np.gradient(np.array(prof), axis=0); nr = np.stack([-d[:, 1], d[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]
    N = np.array([[(nn[1], math.cos(t) * nn[0], math.sin(t) * nn[0]) for t in a] for nn in nr]); N *= np.sign(np.sum(N * np.array([0, 1, 1]) * P, -1, keepdims=True) + np.sign(P[..., :1]) * 1e-3 + 1e-6)
    T = np.zeros(P.shape[:2] + (2,))
    for i, (q, x) in enumerate(prof):
        if i <= 2: T[i] = cell(WHEEL, np.stack([0.5 + np.cos(a) * q / r * 0.49, 0.5 + np.sin(a) * q / r * 0.49], -1))
        else: T[i] = cell(TREAD, np.stack([(a / (2 * np.pi) * 3) % 1.0001, np.full_like(a, (i - 3) / 5)], -1))
    out.join(grid(P[:3], T[:3], (0, 0.1, 0, 1), N=N[:3], flip=True)); out.join(grid(P[2:], np.concatenate([cell(TREAD, np.stack([(a / (2 * np.pi) * 3) % 1.0001, np.zeros_like(a)], -1))[None], T[3:]]), (0, 0.1, 0, 1), N=N[2:], flip=True))
    # The rim: a shallow dish with the spokes painted on.
    rim = [(0.0, w * 0.62), (0.07, w * 0.66), (0.13, w * 0.52), (0.205, w * 0.80)]
    P = np.array([[(x, math.cos(t) * q, math.sin(t) * q) for t in a] for q, x in rim]); T = np.array([cell(WHEEL, np.stack([0.5 + np.cos(a) * q / r * 0.49, 0.5 + np.sin(a) * q / r * 0.49], -1)) for q, _ in rim])
    N = np.zeros_like(P); N[..., 0] = 1
    out.join(grid(P, T, (0, 0.6, 0, 1), N=N, flip=False))
    return out
