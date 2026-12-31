"""Leaves, fronds and tufts with see-through backgrounds. Trees in the game are built from these pictures on many small cards."""
import sys
from kit import *
from ground import blades
from PIL import Image
from scipy.ndimage import distance_transform_edt

# Name: place in the sheet, in squares of 256 pixels (x, y, wide, high).
SHEET = {
    'broad1': (0, 0, 2, 2), 'broad2': (2, 0, 2, 2), 'bush': (0, 2, 2, 2), 'flame': (2, 2, 2, 2), 'bamboo': (4, 2, 2, 2),
    'tuft1': (4, 0, 1, 1), 'tuft2': (5, 0, 1, 1), 'reeds': (4, 1, 1, 1), 'rice': (5, 1, 1, 1),
    'frond': (6, 0, 1, 4), 'banana': (7, 0, 1, 4),
    'mustard': (0, 4, 2, 2), 'mustem': (2, 4, 1, 1), 'daisy': (3, 4, 1, 1), 'marigold': (2, 5, 1, 1), 'pink': (3, 5, 1, 1), 'lily': (4, 4, 2, 2),
}
WIDE, HIGH = 8, 6


def leaves(where, facing, spin, length, width, tones, seed, curl=0.35, fold=0.25, seg=5, tip=1.6, rib=0.25):
    """Many leaves. where: N x 3 stems, facing: N x 3 normals, spin: angle about the normal."""
    r = np.random.default_rng(seed)
    n = len(where)
    f = facing / np.linalg.norm(facing, axis=1)[:, None]
    side = np.cross(f, np.array([0.0, 0.0, 1.0]) + r.normal(0, 1e-3, (n, 3))); side /= np.linalg.norm(side, axis=1)[:, None]
    ahead = np.cross(side, f)
    ca, sa = np.cos(spin)[:, None], np.sin(spin)[:, None]
    a = side * ca + ahead * sa; b = np.cross(f, a)
    L = length * r.uniform(0.7, 1.25, n)[:, None]; W = width * r.uniform(0.8, 1.2, n)[:, None]
    C = curl * r.uniform(0.2, 1.4, n)[:, None]
    tones = np.array([lin(t) for t in tones]); c = tones[r.integers(0, len(tones), n)] * r.uniform(0.75, 1.25, (n, 1))
    V, K = [], []
    for s in range(seg + 1):
        t = s / seg
        w = np.sin(np.pi * min(1.0, 0.04 + t ** 0.75 * 0.96)) ** (1 / tip) * (1 - 0.35 * t)
        mid = where + a * L * t * 1.0 - f * L * C * t * t
        for j, sg in enumerate((-1, 0, 1)):
            up = fold * abs(sg) * W * w
            V.append(mid + b * W * 0.5 * w * sg + f * up)
            K.append(c * ((1 + rib) if sg == 0 else (0.92 + 0.12 * t)))
    k = (seg + 1) * 3
    V = np.stack(V, 1).reshape(-1, 3); K = np.stack(K, 1).reshape(-1, 3)
    F = []
    o = np.arange(n)[:, None] * k
    for s in range(seg):
        for j in (0, 1): F.append(o + np.array([s * 3 + j, s * 3 + j + 1, s * 3 + j + 4, s * 3 + j + 3]))
    return V, np.concatenate(F), K


def twig(p, q, r0, r1, sides=5):
    p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; d /= np.linalg.norm(d)
    s = np.cross(d, [0, 0, 1.0]) + 1e-4; s /= np.linalg.norm(s); u = np.cross(s, d)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(a)[:, None] * s + np.sin(a)[:, None] * u
    V = np.concatenate([p + ring * r0, q + ring * r1]); i = np.arange(sides); j = (i + 1) % sides
    return V, np.stack([i, j, j + sides, i + sides], 1)


def cluster(name, n, spread, length, width, tones, seed, tilt=0.55, twigs=9, zspread=0.35, curl=0.35, tip=1.6, bark=0x5a4630):
    r = np.random.default_rng(seed)
    wood = material('wood', lin(bark), rough=0.9)
    P, spins = [], []
    for k in range(twigs):
        a = 2 * np.pi * (k + r.uniform(-0.3, 0.3)) / twigs; L = spread * r.uniform(0.65, 1.0)
        end = np.array([np.cos(a) * L, np.sin(a) * L, r.uniform(-0.2, 0.25) * spread])
        V, F = twig((0, 0, -0.1), end, 0.022 * spread, 0.006 * spread); mesh('twig', V, F, wood)
        m = n // twigs
        t = r.uniform(0.12, 1.0, m) ** 0.7
        base = end[None] * t[:, None]; P.append(base + r.normal(0, 0.05 * spread, (m, 3)))
        sgn = np.where(np.arange(m) % 2 == 0, 1, -1)
        spins.append(a + sgn * r.uniform(0.35, 1.25, m) * (1 - 0.6 * t))
    P = np.concatenate(P); sp = np.concatenate(spins)
    P[:, 2] += r.normal(0, zspread * 0.3 * spread, len(P))
    face = np.stack([r.normal(0, tilt, len(P)), r.normal(0, tilt, len(P)), np.ones(len(P))], 1)
    # `leaves` measures spin from its own side vector, so aim with an explicit frame instead.
    V, F, C = leaves(P, face, np.zeros(len(P)), length, width, tones, seed + 1, curl=curl, tip=tip)
    k = len(V) // len(P)
    V = V.reshape(len(P), k, 3)
    d = V[:, -2] - V[:, 1]; have = np.arctan2(d[:, 1], d[:, 0]); turn = sp - have
    q = V - P[:, None]; ct, st = np.cos(turn)[:, None], np.sin(turn)[:, None]
    x = q[..., 0] * ct - q[..., 1] * st; y = q[..., 0] * st + q[..., 1] * ct
    V = np.stack([x, y, q[..., 2]], -1) + P[:, None]
    low = np.clip((V[..., 2] + 0.35 * spread) / (0.7 * spread), 0, 1)
    C = C.reshape(len(P), k, 3) * (0.55 + 0.55 * low)[..., None]
    mesh('leaves', V.reshape(-1, 3), F, material('leaf', rough=0.42, spec=0.45, attribute=True, translucent=0.25), C.reshape(-1, 3), smooth=True)


def soft_light():
    sky(1.0, (0.80, 0.88, 1.0)); sun(2.6, 12, frm=(-0.25, 0.25, 1.0))


def frond():
    r = np.random.default_rng(7); n = 58
    L = 4.4
    # The stalk bends a little to one side and thins towards the end.
    t = np.linspace(0, 1, 24); X = 0.10 * np.sin(t * 2.2); Y = t * L; Z = 0.45 * np.sin(t * np.pi * 0.8)
    wood = material('stalk', lin(0xa8a04c), rough=0.6)
    for i in range(23):
        V, F = twig((X[i], Y[i], Z[i]), (X[i + 1], Y[i + 1], Z[i + 1]), 0.045 * (1 - t[i] * 0.85), 0.045 * (1 - t[i + 1] * 0.85)); mesh('s', V, F, wood, smooth=True)
    P, A, LL = [], [], []
    for side in (-1, 1):
        for i in range(n):
            u = 0.10 + 0.90 * (i + r.uniform(-0.2, 0.2)) / n
            P.append((np.interp(u, t, X), u * L, np.interp(u, t, Z))); ang = np.radians(66 - 44 * u + r.normal(0, 3.5)); A.append(np.pi / 2 - side * ang)
            LL.append((0.35 + 1.05 * np.sin(np.pi * min(1, u * 0.86 + 0.12)) ** 0.8) * r.uniform(0.88, 1.08))
    P = np.array(P); A = np.array(A); LL = np.array(LL)
    seg = 6; V = []; C = []
    tone = np.array([lin(q) for q in (0x5b8a2c, 0x6d9c34, 0x4c7a26, 0x86a83c)])[r.integers(0, 4, len(P))] * r.uniform(0.85, 1.15, (len(P), 1))
    ux, uy = np.cos(A), np.sin(A)
    for s in range(seg + 1):
        q = s / seg; w = 0.052 * (1 - q ** 2.2) * (0.55 + 0.45 * min(1, q * 6))
        cx = P[:, 0] + ux * LL * q; cy = P[:, 1] + uy * LL * q + 0.10 * LL * q * q; cz = P[:, 2] + 0.05 * q - 0.42 * LL * q * q
        for sg in (-1, 0, 1):
            V.append(np.stack([cx - uy * w * sg, cy + ux * w * sg, cz + 0.02 * abs(sg)], 1)); C.append(tone * (1.2 if sg == 0 else 0.92) * (0.8 + 0.3 * q))
    k = (seg + 1) * 3; V = np.stack(V, 1).reshape(-1, 3); C = np.stack(C, 1).reshape(-1, 3)
    o = np.arange(len(P))[:, None] * k
    F = np.concatenate([o + np.array([s * 3 + j, s * 3 + j + 1, s * 3 + j + 4, s * 3 + j + 3]) for s in range(seg) for j in (0, 1)])
    mesh('leaflets', V, F, material('leaf', rough=0.45, spec=0.4, attribute=True, translucent=0.25), C, smooth=True)


def banana():
    r = np.random.default_rng(9); L = 3.6; n = 150
    t = np.linspace(0, 1, n)
    w = 0.46 * np.sin(np.pi * np.clip(t * 0.93 + 0.05, 0, 1)) ** 0.55 * (0.4 + 0.6 * np.clip(t * 5, 0, 1))
    X = 0.10 * np.sin(t * 2.0 + 0.4)
    V, C, F = [], [], []
    m = 9
    for side in (-1, 1):
        cut = np.zeros(n); last = 0
        # The wind tears the blade between its veins.
        for i in range(4, n - 4):
            if i - last > r.integers(5, 22): cut[i] = r.uniform(0.35, 1.0); last = i
        group = np.cumsum(cut > 0); droop = r.uniform(-0.05, 0.22, group.max() + 1)[group]; shear = r.uniform(-0.02, 0.05, group.max() + 1)[group]
        base = len(V) * 0
        G = np.zeros((n, m, 3)); K = np.zeros((n, m, 3))
        for j in range(m):
            q = j / (m - 1)
            G[:, j, 0] = X + side * w * q; G[:, j, 1] = t * L + 0.16 * q + shear * q; G[:, j, 2] = 0.30 * np.sin(t * np.pi) + 0.10 * q - (0.16 + droop) * q * q
            vein = 0.86 + 0.14 * (np.arange(n) % 3 == 0)
            K[:, j] = (lin(0x6fa336) * (1 - q) + lin(0x4f8a28) * q)[None] * vein[:, None] * (1.0 - 0.25 * q)
            edge = q > 0.9
            if edge: K[:, j] = lin(0x9a8a45)
        i = np.arange(n * m).reshape(n, m) + sum(len(v) for v in V)
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)
        keep = np.ones((n - 1, m - 1), bool)
        for a in range(n - 1):
            if cut[a] > 0: keep[a, int((1 - cut[a]) * (m - 1)):] = False
        F.append(q[keep]); V.append(G.reshape(-1, 3)); C.append(K.reshape(-1, 3))
    mesh('blade', np.concatenate(V), np.concatenate(F), material('leaf', rough=0.35, spec=0.5, attribute=True, translucent=0.3), np.concatenate(C), smooth=True)
    rib = material('rib', lin(0xc9d08a), rough=0.5)
    for i in range(0, n - 5, 5):
        a, b = i, i + 5
        z = lambda k: 0.30 * np.sin(t[k] * np.pi) + 0.02
        V1, F1 = twig((X[a], t[a] * L, z(a)), (X[b], t[b] * L, z(b)), 0.034 * (1 - t[a] * 0.8), 0.034 * (1 - t[b] * 0.8)); mesh('r', V1, F1, rib, smooth=True)


def tuft(tones, seed, length, width, per=46, lean=0.75, spread=0.07):
    V, F, C = blades(1, per, 40.0, length, width, tones, seed, spread=spread, lean=lean)
    c = V.reshape(-1, 9, 3)[:, 0].mean(0); V -= np.array([c[0], c[1], 0])
    mesh('tuft', V, F, material('leaf', rough=0.5, attribute=True, translucent=0.25), C)


def flowers(name, P, up, size, petals, tones, heart, seed, wide=.8, cup=.25):
    """Open flowers at points P, looking along `up`."""
    r = np.random.default_rng(seed); n = len(P); a = r.uniform(0, 6.28, n); W, S = np.repeat(P, petals, 0), (np.repeat(a, petals) + np.tile(np.arange(petals), n) * 2 * np.pi / petals)
    f = np.repeat(up, petals, 0); s = np.repeat(np.broadcast_to(size, n), petals)
    V, F, C = leaves(W, f, S, 1.0, wide, tones, seed + 1, curl=-cup, fold=.12, seg=3, tip=1.0, rib=.05); k = len(V) // len(W); V = (V.reshape(len(W), k, 3) - W[:, None]) * s[:, None, None] + W[:, None]
    mesh('petals', V.reshape(-1, 3), F, material('petal', rough=.5, attribute=True, translucent=.35), C, smooth=True)
    V, F, C = leaves(np.repeat(P, 5, 0) + np.repeat(up, 5, 0) * .02, np.repeat(up, 5, 0), np.tile(np.arange(5) * 1.2566, n), 1.0, 1.0, (heart,), seed + 2, curl=0, seg=2, tip=1.0); k = len(V) // (5 * n); W = np.repeat(P, 5, 0); V = (V.reshape(5 * n, k, 3) - W[:, None]) * (np.repeat(np.broadcast_to(size, n), 5) * .26)[:, None, None] + W[:, None] + np.repeat(up, 5, 0)[:, None] * (np.repeat(np.broadcast_to(size, n), 5) * .10)[:, None, None]
    mesh('hearts', V.reshape(-1, 3), F, material('heart', rough=.7, attribute=True), C, smooth=True)


def mustard():
    """A patch of flowering mustard from above: heads of many small yellow flowers over green."""
    r = np.random.default_rng(61); cluster('under', 260, 1.0, .20, .07, (0x5f8a2e, 0x779c3a, 0x4c7426), 62, twigs=13, tilt=.7)
    n = 250; i = np.arange(n) + .5; q = 1.04 * np.sqrt(i / n); a = 2.39996 * i; H = np.stack([np.cos(a) * q, np.sin(a) * q, .30 + 0 * q], 1) + r.normal(0, .035, (n, 3)); m = 11; d = r.normal(size=(n, m, 3)); d[..., 2] = np.abs(d[..., 2]) + .6; d /= np.linalg.norm(d, axis=2)[..., None]
    flowers('mustard', (H[:, None] + d * r.uniform(.03, .066, (n, m, 1))).reshape(-1, 3), d.reshape(-1, 3), r.uniform(.030, .042, n * m), 4, (0xffd21a, 0xffc400, 0xffe14d, 0xf4b800), 0xb9a21c, 63, wide=.95, cup=.1)


def stems(seed, many, heads, size, petals, tones, heart, green=(0x5c7f2c, 0x7a9a3c), tall=.80, spread=.24, wide=.6):
    """A tuft of flowers seen from the side."""
    r = np.random.default_rng(seed); tuft(green, seed, .55, .040, per=34, lean=.7); wood = material('stem', lin(green[0]), rough=.6); P, U, S = [], [], []
    for k in range(many):
        a = 6.283 * k / many + r.uniform(-.3, .3); q = spread * r.uniform(.4, 1.25); h = tall * r.uniform(.72, 1.05); b = np.array([.02 * np.cos(a), .02 * np.sin(a), 0]); e = np.array([np.cos(a) * q, np.sin(a) * q, h]); V, F = twig(b, e, .009, .006); mesh('stem', V, F, wood)
        for _ in range(heads):
            d = np.array([r.normal(0, .5), -abs(r.normal(.55, .4)), r.uniform(.3, 1.0)]); d /= np.linalg.norm(d); P.append(e + (r.normal(0, .035, 3) if heads > 1 else 0)); U.append(d); S.append(size * r.uniform(.8, 1.2))
    flowers('heads', np.array(P), np.array(U), np.array(S), petals, tones, heart, seed + 5, wide=wide)


def lily():
    """Water lilies from above."""
    r = np.random.default_rng(81); P = []
    for _ in range(900):
        q = np.sqrt(r.random()) * .98; a = r.uniform(0, 6.283); s = r.uniform(.13, .23); c = np.array([np.cos(a) * q, np.sin(a) * q])
        if q + s < 1.12 and all(np.hypot(*(c - p[:2])) > (s + p[2]) * .86 for p in P): P.append((*c, s))
    for i, (x, y, s) in enumerate(P):
        a = np.linspace(.16, 6.283 - .16, 26) + r.uniform(0, 6.283); w = s * (1 + .03 * np.sin(a * 7)); z = .02 + .004 * i; V = np.concatenate([[[x, y, z]], np.stack([x + np.cos(a) * w, y + np.sin(a) * w, z + .010 + .012 * np.sin(a * 5)], 1)]); F = np.array([[0, k + 1, k + 2] for k in range(25)]); t = lin([0x4d8a34, 0x5f9a3a, 0x3f7a34, 0x76a845][i % 4]); C = np.concatenate([[t * 1.25], np.repeat((t * .95)[None], 26, 0)]); mesh('pad', V, F, material('pad', rough=.30, spec=.6, attribute=True), C, smooth=True)
    B = np.array([(p[0] + p[2] * .9, p[1] - p[2] * .3, .10) for p in P[1::5]])
    for g, (k, c, n) in enumerate(((1.0, .10, 9), (.72, -.35, 7), (.46, -.8, 5))): flowers('lotus', B + [0, 0, g * .015], np.tile([[0, 0, 1.0]], (len(B), 1)), .15 * k, n, (0xf06aa8, 0xf7a3c8, 0xe85a98), 0xf6cf3a, 82 + g, wide=.46, cup=c)


def paint(name, px=256, samples=64):
    x, y, w, h = SHEET[name]
    s = fresh(samples, (w * px, h * px), film_clear=True); soft_light()
    green = (0x4f7d2a, 0x5f8f31, 0x3f6a22, 0x74a03c, 0x8aa944)
    if name == 'broad1': cluster(name, 300, 1.0, 0.33, 0.135, green, 1, twigs=13, tilt=0.6)
    elif name == 'broad2': cluster(name, 340, 1.0, 0.29, 0.12, (0x5d8a2f, 0x73a03a, 0x4a7426, 0x93b04a, 0x3d6420), 12, twigs=16, tilt=0.7)
    elif name == 'bush': cluster(name, 520, 1.0, 0.19, 0.095, (0x55802e, 0x6b9638, 0x456e26, 0x86a643, 0x9aac50), 23, twigs=15, tilt=0.7, tip=1.3)
    elif name == 'flame':
        cluster(name, 130, 1.0, 0.24, 0.07, (0x4f7a2a, 0x638c33), 31, twigs=11)
        cluster(name, 420, 0.98, 0.155, 0.12, (0xd8421c, 0xe85a22, 0xc2301a, 0xf07a2c), 34, twigs=12, tilt=0.8, tip=1.1, curl=0.7)
    elif name == 'bamboo': cluster(name, 330, 1.0, 0.44, 0.058, (0x7d9a38, 0x90aa42, 0x688830, 0xa8b452), 45, twigs=10, tilt=0.45, tip=2.0, bark=0x9a9a50)
    elif name == 'frond': frond()
    elif name == 'banana': banana()
    elif name == 'tuft1': tuft((0x4c6d24, 0x678a30, 0x86a040, 0x9aa650), 3, 0.92, 0.052)
    elif name == 'tuft2': tuft((0x8f8a42, 0xb0a058, 0xc9b878, 0x77803a), 5, 0.88, 0.042, per=40)
    elif name == 'reeds': tuft((0x5c7a2e, 0x74913a, 0x90a24a), 8, 1.05, 0.040, per=34, lean=0.42)
    elif name == 'rice': tuft((0x6f9a30, 0x86ae3c, 0xa3bf4c), 11, 0.95, 0.045, per=52, lean=0.6)
    elif name == 'mustard': mustard()
    elif name == 'mustem': stems(65, 9, 9, .052, 4, (0xffd21a, 0xffc400, 0xffe14d), 0xb9a21c, wide=.95)
    elif name == 'daisy': stems(67, 13, 1, .125, 11, (0xfffdf2, 0xf4f0e4, 0xffffff), 0xf2b21c, wide=.30)
    elif name == 'marigold': stems(69, 12, 2, .085, 13, (0xff8a1c, 0xffa424, 0xf2701a), 0xd9601a, wide=.50)
    elif name == 'pink': stems(73, 12, 1, .120, 7, (0xe85a9c, 0xf08ab8, 0xd23f86), 0xf6d24a, wide=.62)
    elif name == 'lily': lily()
    if name == 'frond': camera_top(2.05, 4.6, y=2.25, z=20); squash = (2.05, 4.6)
    elif name == 'banana': camera_top(1.1, 3.9, y=1.88, z=20); squash = (1.1, 3.9)
    elif name in ('tuft1', 'tuft2', 'reeds', 'rice', 'mustem', 'daisy', 'marigold', 'pink'): camera_at((0, -10, 0.46), (0, 0, 0.46), ortho=0.98); squash = None
    else: camera_top(2.3, z=20); squash = None
    if squash:
        # Long pictures are photographed with true proportions, then fitted to their slot.
        s.render.resolution_x = int(h * px * squash[0] / squash[1]); s.render.resolution_y = h * px
    render(f'{OUT}/leaf_{name}.png')


def sheet_up(px=256):
    A = np.zeros((HIGH * px, WIDE * px, 4), np.float32)
    for name, (x, y, w, h) in SHEET.items():
        im = Image.open(f'{OUT}/leaf_{name}.png').convert('RGBA').resize((w * px, h * px), Image.LANCZOS)
        A[y * px:(y + h) * px, x * px:(x + w) * px] = np.asarray(im, np.float32) / 255
        # Spread leaf colours into the empty parts, so edges never pick up black.
        cell = A[y * px:(y + h) * px, x * px:(x + w) * px]
        solid = cell[..., 3] > 0.55
        i = distance_transform_edt(~solid, return_distances=False, return_indices=True)
        cell[..., :3] = cell[i[0], i[1], :3]
        cell[:2, :, 3] = 0; cell[-2:, :, 3] = 0; cell[:, :2, 3] = 0; cell[:, -2:, 3] = 0
    Image.fromarray((np.clip(A, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(f'{OUT}/leaves.png')
    print('leaves.png', flush=True)


if __name__ == '__main__':
    names = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] != 'all' else list(SHEET)
    for n in names: paint(n, samples=int(sys.argv[2]) if len(sys.argv) > 2 else 64)
    if len(sys.argv) < 2 or sys.argv[1] == 'all': sheet_up()
