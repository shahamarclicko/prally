"""Every model in the game except the car. North is y, up is z, in game metres (about a third bigger than life, like the cars)."""
import math
import numpy as np
from shape import *
from swatches import REGION as R, chip
import foliage
from kit import OUT

LEAF = {k: (x / foliage.WIDE, y / foliage.HIGH, (x + w) / foliage.WIDE, (y + h) / foliage.HIGH) for k, (x, y, w, h) in foliage.SHEET.items()}
TAU = 2 * math.pi


def both_sides(m):
    b = Mesh().join(m); b.f = b.f[:, ::-1]; b.n = -b.n; return Mesh().join(m).join(b)


def crown(blobs, per, size, regions, seed, sway=0.6, up=0.45, dark=0.34, wild=0.40):
    """Leaves on several rounded clumps. blobs: (x, y, z, wide, high)."""
    r = np.random.default_rng(seed); out = Mesh(); B = np.array(blobs, float)
    mid = B[:, :3].mean(0); top = (B[:, 2] + B[:, 4]).max(); low = (B[:, 2] - B[:, 4] * 0.5).min()
    for b in B:
        n = int(per * b[3] * b[3]); i = np.arange(n) + .5
        z = 1 - i / n * 1.42; a = math.pi * (1 + 5 ** .5) * i; q = np.sqrt(np.maximum(0, 1 - z * z))
        d = np.stack([np.cos(a) * q, np.sin(a) * q, z], 1); d += r.normal(0, .10, d.shape); d /= np.linalg.norm(d, axis=1)[:, None]
        p = b[:3] + d * np.array([b[3], b[3], b[4]]) * r.uniform(.74, 1.02, (n, 1))
        # Leave out what other clumps would hide.
        hid = np.zeros(n, bool)
        for o in B:
            if o is not b and not np.array_equal(o, b): hid |= np.linalg.norm((p - o[:3]) / np.array([o[3], o[3], o[4]]), axis=1) < .70
        p, d = p[~hid], d[~hid]; n = len(p)
        face = d + np.array([0, 0, up]) + r.normal(0, wild, (n, 3))
        nn = (p - (mid * .5 + b[:3] * .5)) / np.array([1, 1, .8]); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn = nn + np.array([0, 0, .30]); nn /= np.linalg.norm(nn, axis=1)[:, None]
        sky = np.clip((p[:, 2] - low) / (top - low), 0, 1); ao = dark + (1 - dark) * sky ** .9
        m = np.stack([np.ones(n), r.uniform(0, 1, n), np.full(n, sway), ao], 1)
        pick = r.integers(0, len(regions), n)
        for k, reg in enumerate(regions):
            s = pick == k
            if s.any(): out.join(cards(p[s], face[s], r.uniform(0, TAU, s.sum()), size * r.uniform(.82, 1.18, s.sum()), size * r.uniform(.82, 1.18, s.sum()), LEAF[reg], nn[s], m[s]))
    return out


def limb(a, b, r0, r1, sag=0.0, sides=6, region='bark', seg=4, m=(0, 0, 0, 1)):
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, seg + 1)[:, None]
    p = a + (b - a) * t; p[:, 2] += sag * np.sin(t[:, 0] * math.pi)
    return tube(p, np.linspace(r0, r1, seg + 1), sides, R[region], m, wraps=2 if sides % 2 == 0 and sides >= 4 else 1, along=max(1, round(np.linalg.norm(b - a) / 2)))


def tree(seed, blobs, per, size, regions, trunk=0.34, fork=2.0, sway=.55):
    r = np.random.default_rng(seed); wood = Mesh()
    top = np.array([r.normal(0, .15), r.normal(0, .15), fork])
    wood.join(tube([(0, 0, -.5), (0, 0, .15), top * [.5, .5, .5], top], [trunk * 1.7, trunk * 1.15, trunk, trunk * .85], 8, R['bark'], wraps=2, along=2))
    for b in blobs: wood.join(limb(top - [0, 0, .1], np.array(b[:3]) - [0, 0, b[4] * .25], trunk * .62, trunk * .16, .12, 5, seg=3))
    return sky_seen(align(wood), rays=40, far=2), crown(blobs, per, size, regions, seed + 1, sway=sway)


def frond(base, way, rise, length, wide, region, droop, seg=7, fold=.32, twist=0.0, sway=1.0, ao=1.0, tint=.5):
    """A long leaf that leaves the stem at an angle and bends down under its own weight."""
    p = np.array(base, float); el = rise; pts = [p.copy()]; dirs = []
    for i in range(seg):
        d = np.array([math.sin(way) * math.cos(el), math.cos(way) * math.cos(el), math.sin(el)]); dirs.append(d); p = p + d * length / seg; pts.append(p.copy()); el -= droop / seg * (0.6 + 1.1 * i / seg)
    dirs.append(dirs[-1]); pts = np.array(pts); dirs = np.array(dirs); t = np.linspace(0, 1, seg + 1)
    s = np.array([math.cos(way), -math.sin(way), 0.0]); out = Mesh(); reg = LEAF[region]
    for side in (-1, 1):
        a = side * s; nup = np.cross(a, dirs) * side; nup /= np.linalg.norm(nup, axis=1)[:, None]
        edge = pts + a * wide / 2 * math.cos(fold) - nup * wide / 2 * math.sin(fold) * (.5 + t[:, None])
        P = np.stack([pts, edge], 1); u = np.array([.5, .5 + side * .5])
        T = np.stack([np.broadcast_to(u, (seg + 1, 2)), np.repeat(1 - t[:, None], 2, 1)], -1)
        N = np.stack([nup * .8 + a * .15, nup * .75 + a * .4], 1) + np.array([0, 0, .25]); N /= np.linalg.norm(N, axis=-1)[..., None]
        m = np.zeros((seg + 1, 2, 4)); m[..., 0] = 1; m[..., 1] = tint; m[..., 2] = (t[:, None] ** 1.5) * sway; m[..., 3] = ao * (.55 + .45 * t[:, None])
        out.join(grid(P, cell(reg, T, 0.0), m, N=N, flip=side > 0))
    return out


def palm(seed, height, lean, n=17, length=4.7, wide=2.1):
    r = np.random.default_rng(seed); w = r.uniform(0, TAU); t = np.linspace(0, 1, 9)
    bend = lean * t ** 1.8; path = np.stack([math.sin(w) * bend, math.cos(w) * bend, -.4 + t * (height + .4)], 1)
    trunk = tube(path, .20 + .16 * (1 - t) ** 5 + .03 * (1 - t), 8, R['palm'], wraps=2, along=4); top = path[-1]
    for k in range(6):
        a = k * TAU / 6 + r.uniform(-.3, .3); trunk.join(ball(.17, chip(10), sides=7, rings=5), at=top + [math.sin(a) * .30, math.cos(a) * .30, -.28 + r.uniform(-.08, .08)])
    leaf = Mesh()
    for k in range(n):
        q = k / (n - 1); a = k * 2.39996 + r.uniform(-.2, .2); rise = math.radians(68 - 92 * q ** .85 + r.uniform(-6, 6))
        leaf.join(frond(top + [0, 0, .05], a, rise, length * r.uniform(.88, 1.06) * (.80 + .2 * min(1, q * 2.5)), wide, 'frond', math.radians(62 + 30 * q), ao=1.0 - .38 * q, tint=r.uniform(.2, .9), sway=1.1))
    return sky_seen(align(trunk), rays=40, far=2), leaf


def bamboo(seed, n=17):
    r = np.random.default_rng(seed); wood, leaf = Mesh(), Mesh(); W, Fc, Nn, M = [], [], [], []
    for k in range(n):
        a = r.uniform(0, TAU); q = math.sqrt(r.random()) * .75; h = r.uniform(5.2, 8.0); out = r.uniform(.8, 2.7); t = np.linspace(0, 1, 7)
        d = np.array([math.sin(a), math.cos(a)]); x = d[None] * (q + out * t[:, None] ** 2.1)
        path = np.concatenate([x, (h * (t - .13 * t ** 4))[:, None] - .3], 1); wood.join(tube(path, .062 * (1 - .65 * t), 5, R['cane'], along=3))
        for j in range(5):
            u = .42 + .58 * (j + r.random() * .6) / 5; p = np.array([np.interp(u, t, path[:, i]) for i in range(3)]) + r.normal(0, .28, 3)
            W.append(p); dd = np.array([d[0], d[1], .9]) + r.normal(0, .45, 3); Fc.append(dd); nn = np.array([p[0] * .5, p[1] * .5, 1.3]); Nn.append(nn / np.linalg.norm(nn)); M.append((1, r.random(), .5 + .5 * u, .42 + .58 * min(1, p[2] / 7)))
    k = len(W); leaf.join(cards(W, Fc, r.uniform(0, TAU, k), 1.95 * r.uniform(.8, 1.2, k), 1.95 * r.uniform(.8, 1.2, k), LEAF['bamboo'], Nn, np.array(M)))
    return sky_seen(align(wood), rays=30, far=2, low=.25), leaf


def banana(seed, stems=4):
    r = np.random.default_rng(seed); wood, leaf = Mesh(), Mesh()
    for s in range(stems):
        a = s * TAU / stems + r.uniform(-.5, .5); q = .30 + .55 * r.random(); h = r.uniform(1.5, 2.7); p = np.array([math.sin(a) * q, math.cos(a) * q, 0])
        wood.join(tube([p - [0, 0, .3], p + [0, 0, h * .5], p + [math.sin(a) * .2, math.cos(a) * .2, h]], [.20, .16, .09], 7, R['cane'], along=1)); t = p + [math.sin(a) * .2, math.cos(a) * .2, h - .1]
        for k in range(8):
            u = k / 7; leaf.join(frond(t, a + k * 2.39996 + r.uniform(-.3, .3), math.radians(74 - 62 * u + r.uniform(-8, 8)), r.uniform(2.5, 3.2) * (.75 + .25 * min(1, u * 3)), .95, 'banana', math.radians(70 + 34 * u), seg=6, fold=.30, ao=1 - .35 * u, tint=r.uniform(.3, 1), sway=.8))
    return sky_seen(align(wood), rays=30, far=2), leaf


def bush(seed, n=30, wide=1.25, high=1.0, region='bush', size=1.45):
    r = np.random.default_rng(seed); i = np.arange(n) + .5; z = 1 - i / n * .95; a = math.pi * (1 + 5 ** .5) * i; q = np.sqrt(1 - z * z)
    d = np.stack([np.cos(a) * q, np.sin(a) * q, z], 1); p = d * [wide, wide, high] * r.uniform(.6, 1, (n, 1)) + [0, 0, .12]; nn = d + [0, 0, .5]; nn /= np.linalg.norm(nn, axis=1)[:, None]
    m = np.stack([np.ones(n), r.random(n), np.full(n, .5), .42 + .58 * np.clip(p[:, 2] / high, 0, 1)], 1)
    return cards(p, d + [0, 0, .5] + r.normal(0, .3, (n, 3)), r.uniform(0, TAU, n), size * r.uniform(.8, 1.15, n), size * r.uniform(.8, 1.15, n), LEAF[region], nn, m)


def tuft(seed, region, n=6, size=1.0, lean=.85, spread=.12):
    r = np.random.default_rng(seed); a = np.arange(n) * TAU / n + r.uniform(-.3, .3, n)
    o = np.stack([np.sin(a), np.cos(a), np.zeros(n)], 1); face = o * math.cos(lean) + np.array([0, 0, math.sin(lean)]); w = size * r.uniform(.85, 1.2, n)
    # Cards stand on their bottom edge and lean outwards.
    out = Mesh()
    for k in range(n):
        s = np.array([math.cos(a[k]), -math.sin(a[k]), 0]); up = o[k] * math.sin(lean) + np.array([0, 0, math.cos(lean)]); b = o[k] * spread * size - [0, 0, .06]
        V = np.array([b - s * w[k] / 2, b + s * w[k] / 2, b + s * w[k] / 2 + up * w[k], b - s * w[k] / 2 + up * w[k]]); nn = np.array([0, 0, 1.0]) + o[k] * .35; nn /= np.linalg.norm(nn)
        out.add(V, [[0, 1, 2, 3]], np.repeat(nn[None], 4, 0), cell(LEAF[region], [[0, 1], [1, 1], [1, 0], [0, 0]], 0), np.array([[1, .5, 0, .50], [1, .5, 0, .50], [1, .5, .8, 1], [1, .5, .8, 1]]))
    return out


def rice(seed):
    """Four metres square of paddy: rows of full, leafy plants."""
    r = np.random.default_rng(seed); out = Mesh()
    for i in range(4):
        for j in range(5):
            x, y = -2 + (i + .5) + r.uniform(-.06, .06), -2 + (j + .5) * .8 + r.uniform(-.06, .06); s = r.uniform(.88, 1.15); turn = r.uniform(0, math.pi)
            for k in range(3):
                a = turn + k * math.pi / 1.5; side = np.array([math.cos(a), -math.sin(a), 0]) * .62 * s; o = np.array([math.sin(a), math.cos(a), 0]); up = o * math.sin(.75) + np.array([0, 0, math.cos(.75)]); b = np.array([x, y, -.06]) - o * .10
                V = np.array([b - side, b + side, b + side + up * 1.12 * s, b - side + up * 1.12 * s]); n = o * .3 + np.array([0, 0, 1.0]); n /= np.linalg.norm(n); g = r.random()
                out.add(V, [[0, 1, 2, 3]], np.repeat(n[None], 4, 0), cell(LEAF['rice'], [[0, 1], [1, 1], [1, 0], [0, 0]], 0), np.array([[1, g, 0, .40], [1, g, 0, .40], [1, g, .7, 1], [1, g, .7, 1]]))
    return out


def bank(seed):
    """Four metres of low earth bank between two fields: worn earth at the foot, grass along the top. Runs along x."""
    r = np.random.default_rng(seed); nu, nv = 9, 8; u = np.linspace(-2.12, 2.12, nu); q = np.linspace(-1, 1, nv); P = np.zeros((nv, nu, 3))
    for i, x in enumerate(u):
        w = .80 + .10 * math.sin(x * 2.1 + seed); h = .46 + .06 * math.sin(x * 1.3 + seed * 2) - .10 * (abs(x) > 2)
        for j, k in enumerate(q): P[j, i] = (x + r.normal(0, .02), k * w + .07 * math.sin(x * 1.7), -.35 + (h + .35) * (1 - abs(k) ** 2.6) + r.normal(0, .025))
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=-1)[..., None]
    if N[nv // 2, nu // 2, 2] < 0: N = -N
    v, n = P.reshape(-1, 3), N.reshape(-1, 3); m = np.zeros((nv, nu, 4)); m[..., 2] = np.clip((1 - np.abs(q)[:, None]) * 1.9 - .05, 0, 1); m[..., 0] = 1; m[..., 3] = .72 + .28 * (1 - np.abs(q)[:, None])
    return align(grid(P, tile6(v, n).reshape(nv, nu, 2), m, N=N))


def lumps(d, seed, amps=((1.7, .20), (3.3, .11), (7.0, .045))):
    r = np.random.default_rng(seed); h = np.zeros(len(d))
    for f, a in amps:
        for _ in range(5): k = r.normal(size=3); k *= f / np.linalg.norm(k); h += a * np.sin(d @ k * 2.0 + r.uniform(0, TAU)) / 2.2
    return h


def tile6(p, n):
    """Rock texture laid on from whichever side a face looks; one picture is six metres. The game multiplies by 8."""
    a = np.abs(n); T = np.where((a[:, 2:3] >= a[:, 0:1]) & (a[:, 2:3] >= a[:, 1:2]), p[:, [0, 1]], np.where(a[:, 0:1] >= a[:, 1:2], p[:, [1, 2]], p[:, [0, 2]])); return (T / 6 + 4) / 8


def boulder(seed, size, cuts=11, sub=3):
    import bpy
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); ob = bpy.context.object; me = ob.data
    v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.array([list(p.vertices) for p in me.polygons]); bpy.data.objects.remove(ob)
    r = np.random.default_rng(seed); d = v / np.linalg.norm(v, axis=1)[:, None]; v = d * (1 + lumps(d, seed))[:, None]
    for _ in range(cuts):
        n = r.normal(size=3); n[2] = abs(n[2]) * .8; n /= np.linalg.norm(n); k = r.uniform(.60, .88); h = v @ n - k; v = v - n * np.maximum(h, 0)[:, None] * .93
    v = v * np.array(size); v[:, 2] += size[2] * .42
    p = v[f]; g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n = np.zeros_like(v)
    for k in range(3): np.add.at(n, f[:, k], g)
    n /= np.linalg.norm(n, axis=1)[:, None]
    # Split corners where the texture changes direction.
    fn = g / np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]; ax = np.argmax(np.abs(fn) * [1, 1, 1.15], 1); out = Mesh()
    for a in range(3):
        s = f[ax == a]
        if len(s) == 0: continue
        u, i = np.unique(s, return_inverse=True); q = v[u]; T = (q[:, [[1, 2], [0, 2], [0, 1]][a]] / 6 + 4) / 8
        moss = np.clip((n[u][:, 2] - .72) * 3.2, 0, 1) * np.clip(lumps(q * .9, seed + 9) * 6 + .3, 0, 1)
        out.add(q, i.reshape(-1, 3), n[u], T, np.stack([np.ones(len(u)), np.zeros(len(u)), moss, np.ones(len(u))], 1))
    return sky_seen(align(out), rays=60, far=2.5)


def cliff(seed, length=15.0, height=5.6, deep=7.0):
    """A broken rock face looking south (towards -y), with ledges and a grassy top that runs back into the hill."""
    r = np.random.default_rng(seed); nu, nv = 46, 26; u = np.linspace(-1, 1, nu); t = np.linspace(0, 1, nv)
    prof = np.array([(-.9, -1.2), (-.5, .35), (-.25, .36), (-.05, .62), (.55, .66), (.70, 1.0), (1.8, 1.04), (4.6, .92), (deep, .1)])
    tt = np.array([0, .16, .24, .42, .50, .68, .78, .90, 1.0]); Y = np.interp(t, tt, prof[:, 0]); Z = np.interp(t, tt, prof[:, 1]) * height; Z[0] = -1.2
    U, _ = np.meshgrid(u, t); P = np.stack([U * length / 2, np.repeat(Y[:, None], nu, 1), np.repeat(Z[:, None], nu, 1)], -1)
    fall = 1 - np.abs(U) ** 3.2; P[..., 2] = np.where(P[..., 2] > 0, P[..., 2] * (.10 + .90 * fall) * (1 + .20 * np.sin(U * 5 + seed)), P[..., 2]); P[..., 1] += (1 - fall) * 2.6 + .8 * np.sin(U * 3.1 + seed * 1.7)
    q = P.reshape(-1, 3); blocks = np.floor(q[:, 0] / 2.3 + np.sin(q[:, 2] * .8) * .3 + 20); amt = np.clip(1 - np.abs(t - .42) / .40, 0, 1).repeat(nu)
    push = ((blocks * 12.9898 + np.floor(q[:, 2] / 1.9 + .3) * 78.233) % 1.7) / 1.7 - .5
    q = q + np.stack([lumps(q * .5, seed + 1) * .7, -push * 1.1 * amt + lumps(q * .6, seed + 2) * 1.5 * amt, lumps(q * .55, seed + 3) * .9 * (t.repeat(nu) > .1)], 1); P = q.reshape(nv, nu, 3)
    a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); N = np.cross(a, b); N /= np.linalg.norm(N, axis=-1)[..., None]
    if N[nv // 2, nu // 2, 1] > 0: N = -N
    out = Mesh(); i = np.arange(nv * nu).reshape(nv, nu); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    v = P.reshape(-1, 3); n = N.reshape(-1, 3); fn = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-9)[:, None]; ax = np.argmax(np.abs(fn), 1)
    for k in range(3):
        s = F[ax == k]
        if len(s) == 0: continue
        w, j = np.unique(s, return_inverse=True); g = v[w]; T = (g[:, [[1, 2], [0, 2], [0, 1]][k]] / 6 + 4) / 8
        moss = np.clip((n[w][:, 2] - .62) * 4, 0, 1) * np.clip((g[:, 2] / height - .42) * 5, 0, 1); moss = np.maximum(moss, np.clip((g[:, 1] - 2.6) / 1.5, 0, 1))
        out.add(g, j.reshape(-1, 3), n[w], T, np.stack([np.ones(len(w)), np.zeros(len(w)), moss, np.ones(len(w))], 1))
    return sky_seen(align(out), rays=60, far=4)


def slab(p, region, m=(0, 0, 0, 1), t=((0, 1), (1, 1), (1, 0), (0, 0))):
    """A flat four-cornered sheet seen from both sides."""
    return both_sides(Mesh().add(np.array(p, float), [[0, 1, 2, 3]], None, cell(region, t), m))


def hut(kind):
    out = Mesh(); w, d, h = 5.0, 3.6, 2.3
    out.join(box((w + 1.3, d + 1.5, .8), R['mud'], centre=(0, -.1, 0), bevel=.08)); wall = R['mat'] if kind == 'tin' else R['mud']
    for sx, sy, a in ((0, -1, 0), (0, 1, math.pi), (1, 0, -math.pi / 2), (-1, 0, math.pi / 2)):
        L = w if sx == 0 else d; o = Mesh().add([[-L / 2, 0, .3], [L / 2, 0, .3], [L / 2, 0, h + .3], [-L / 2, 0, h + .3]], [[0, 1, 2, 3]], [[0, -1, 0]] * 4, cell(wall, [[0, 1], [1, 1], [1, 0], [0, 0]]))
        out.join(o, at=(sx * w / 2, sy * d / 2, 0), turn=a)
    dark = chip(7)
    for x, ww, z0, z1 in ((0, 1.0, .42, 2.2), (-1.65, .8, 1.15, 1.95), (1.65, .8, 1.15, 1.95)):
        out.join(box((ww + .16, .06, z1 - z0 + .12), R['planks'], centre=(x, -d / 2 - .01, (z0 + z1) / 2))); out.join(box((ww, .08, z1 - z0), dark, (0, 0, 0, .8), centre=(x, -d / 2 - .02, (z0 + z1) / 2)))
    ov = .85; hw, hd = w / 2 + ov, d / 2 + ov + .15; ze, zr = 2.35, 4.15; n = 11; u = np.linspace(-1, 1, n)
    curve = .0 if kind == 'tin' else .42; reg = R['tin'] if kind == 'tin' else R['thatch']; thick = .07 if kind == 'tin' else .30
    for side in (-1, 1):
        rows = 5; q = np.linspace(0, 1, rows); P = np.zeros((rows, n, 3))
        for i, s in enumerate(q):
            sag = .10 * math.sin(s * math.pi) if kind != 'tin' else 0
            P[i, :, 0] = u * hw * (1 - (.0 if kind == 'tin' else .10) * s); P[i, :, 1] = side * hd * (1 - s); P[i, :, 2] = ze + (zr - ze) * s - curve * u ** 2 * (1 - .15 * s) + sag
        T = np.stack(np.meshgrid(wave(np.linspace(0, 2 if kind != 'tin' else 2, n)), np.linspace(1, 0, rows)), -1); g = grid(P, cell(reg, T), flip=side > 0); out.join(g)
        lo = P[0]; e = np.stack([lo, lo - [0, side * .05, thick]]); T = np.stack(np.meshgrid(np.linspace(0, 1, n), [.96, 1]), -1); out.join(grid(e, cell(reg, T), (0, 0, 0, .75), flip=side < 0))
        under = P[[0, -1]].copy(); under[..., 2] -= thick; out.join(grid(under, cell(R['planks'], np.stack(np.meshgrid(np.linspace(0, 1, n), [0, 1]), -1)), (0, 0, 0, .35), flip=side < 0))
        for ex in (0, n - 1): c = np.stack([P[:, ex], P[:, ex] - [0, 0, thick]]); out.join(grid(c, cell(reg, np.stack(np.meshgrid(np.linspace(0, 1, rows), [.95, 1]), -1)), (0, 0, 0, .8), flip=(side > 0) == (ex == 0)))
    for ex in (-1, 1): out.join(both_sides(Mesh().add([[ex * w / 2, -d / 2, h + .3], [ex * w / 2, d / 2, h + .3], [ex * w / 2, 0, zr - .15 - curve * .7]], [[0, 1, 2]], None, cell(wall, [[0, 1], [1, 1], [.5, 0]]))))
    ridge = np.stack([u * hw * (1 if kind == 'tin' else .90), np.zeros(n), zr + .03 - curve * u ** 2 * .85], 1); out.join(tube(ridge, .10 if kind == 'tin' else .17, 6, R['steel'] if kind == 'tin' else R['hay'], caps=True))
    for x in (-w / 2 - .3, -w / 6, w / 6, w / 2 + .3): out.join(tube([(x, -d / 2 - .85, .2), (x, -d / 2 - .85, 2.5)], .07, 5, R['cane']))
    return sky_seen(align(out), rays=64, far=3, low=.12)


def haystack():
    p = [(1.05, -.2), (1.25, .35), (1.62, .95), (1.72, 1.55), (1.40, 2.25), (.80, 2.85), (.28, 3.20), (.06, 3.32)]
    o = lathe(p, 16, R['hay'], wraps=4, along=2); r = np.random.default_rng(3); o.v[:, :2] *= 1 + .05 * np.sin(np.arctan2(o.v[:, 1], o.v[:, 0]) * 3 + o.v[:, 2:3].ravel() * 2)[:, None]
    o.join(tube([(0, 0, 3.0), (.05, 0, 4.0)], .05, 5, R['cane'])); return sky_seen(align(o), rays=48, far=2.5)


def fence():
    o = Mesh()
    for x in (-1.95, 0, 1.95): o.join(limb((x, 0, -.4), (x + .03, .02, 1.35), .075, .065, 0, 6, 'cane', 1))
    for z, a in ((.45, .05), (.80, -.04), (1.13, .03)): o.join(limb((-2.15, -.07, z - a), (2.15, -.07, z + a), .055, .050, 0, 5, 'cane', 2))
    o.join(limb((-1.9, .07, .3), (1.9, .07, 1.2), .045, .045, 0, 5, 'cane', 1)); return sky_seen(align(o), rays=40, far=1.5)


def tyre(at, paint=None, lie=0.0):
    p = [(.34, .10), (.36, .26), (.52, .30), (.60, .24), (.63, .15), (.60, .06), (.52, 0), (.36, .04), (.34, .10)]; reg = paint or R['tyre']; o = lathe(p[:4][::-1], 14, reg, (0, .15, 0, 1))
    a = np.arctan2(o.v[:, 1], o.v[:, 0]); q = np.hypot(o.v[:, 0], o.v[:, 1]) / .64
    if not paint: o.t = cell(R['tyre'], np.stack([.5 + np.cos(a) * q * .49, .5 + np.sin(a) * q * .49], 1))
    o.join(lathe(p[3:7][::-1], 14, reg if paint else R['tread'], (0, .1, 0, 1), wraps=2)); o.join(lathe([(.34, .04), (.34, .26)], 14, chip(7), (0, 0, 0, .3))); o.f = o.f; return Mesh().join(o, at=at, turn=lie)


def tyres():
    o = Mesh(); r = np.random.default_rng(4)
    for i in range(4):
        for k in range(3):
            c = chip(0) if (i + k) % 4 == 0 else chip(4) if (i + k) % 2 == 0 else None
            o.join(tyre((-1.95 + i * 1.3 + r.normal(0, .03), r.normal(0, .04), k * .29), c, r.uniform(0, 6)))
    # The hole must be dark, not see-through.
    for i in range(4): o.add([[-1.95 + i * 1.3 + .36 * math.cos(a), .36 * math.sin(a), .30] for a in np.linspace(0, TAU, 9)[:-1]], [[0, j, j + 1] for j in range(1, 7)], [[0, 0, 1]] * 8, cell(chip(7), np.full((8, 2), .5)), (0, 0, 0, .3))
    return sky_seen(align(o), rays=40, far=1.2, low=.2)


def board(name):
    o = Mesh(); w, h, lean = 5.1, 1.7, math.radians(48); c, s = math.cos(lean), math.sin(lean)
    P = lambda x, q, off=0.0: (x, q * s * h - .35 + off * c, .45 + q * c * h - off * s * -1)
    f = [(-w / 2, 0), (w / 2, 0), (w / 2, 1), (-w / 2, 1)]; front = np.array([(x, .10 + q * s * h, .42 + q * c * h) for x, q in f]); n = np.array([0, -c, s])
    o.add(front, [[0, 1, 2, 3]], [n] * 4, cell(R[name], [[0, 1], [1, 1], [1, 0], [0, 0]]), (0, .25, 0, 1)); back = front - n * .08; o.add(back, [[3, 2, 1, 0]], [-n] * 4, cell(R['planks'], [[0, 1], [1, 1], [1, 0], [0, 0]]), (0, 0, 0, .6))
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)): q = np.array([front[a], front[b], back[b], back[a]]); o.add(q, [[0, 1, 2, 3]], None, cell(chip(4), np.full((4, 2), .5)))
    for x in (-w * .36, w * .36): o.join(limb((x, h * s * .85, -.4), (x, h * s * .85 + .05, .42 + h * c * .85), .07, .07, 0, 6, 'cane', 1)); o.join(limb((x, .15, -.4), (x, .15, .55), .07, .07, 0, 6, 'cane', 1))
    return sky_seen(align(o), rays=40, far=2, low=.1)


def truss(a, b, side, region='steel', bays=6, r=.055):
    """A square lattice beam between two points."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; ref = np.array([0, 1.0, 0]) if abs(d[1]) < .9 else np.array([1.0, 0, 0]); s = np.cross(d, ref); s /= np.linalg.norm(s); u = np.cross(s, d); o = Mesh()
    C = [(s * i + u * j) * side / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for c in C: o.join(tube([a + c, b + c], r, 5, R[region], (0, .4, 0, 1)))
    for k in range(bays):
        for i in range(4): p = a + d * L * (k + (i % 2 == 0) * 0) / bays + C[i]; q = a + d * L * (k + 1) / bays + C[(i + 1) % 4]; o.join(tube([p, q], r * .55, 4, R[region], (0, .4, 0, 1)))
    return o


def gate():
    """The start gate. Its banner leans back so it reads from the driver's side and from above."""
    o = Mesh(); X = 9.3; H = 6.4
    for s in (-1, 1): o.join(truss((s * X, 0, 0), (s * X, 0, H + .6), .75, bays=7)); o.join(box((1.7, 1.7, .5), R['stripes'], centre=(s * X, 0, .2), bevel=.08))
    o.join(truss((-X, .35, H), (X, .35, H), .70, bays=16)); lean = math.radians(42); n = np.array([0, -math.cos(lean), math.sin(lean)]); up = np.array([0, math.sin(lean), math.cos(lean)]); w, h = 16.2, 2.7; c = np.array([0, -.35, H + .15])
    q = np.array([c + [-w / 2, 0, 0], c + [w / 2, 0, 0], c + np.array([w / 2, 0, 0]) + up * h, c + np.array([-w / 2, 0, 0]) + up * h]); o.add(q, [[0, 1, 2, 3]], [n] * 4, cell(R['start'], [[0, 1], [1, 1], [1, 0], [0, 0]]), (0, .15, 0, 1))
    b = q - n * .10; o.add(b, [[3, 2, 1, 0]], [-n] * 4, cell(R['start'], [[1, 1], [0, 1], [0, 0], [1, 0]]), (0, .1, 0, .8))
    for a, e in ((0, 1), (1, 2), (2, 3), (3, 0)): o.add([q[a], q[e], b[e], b[a]], [[0, 1, 2, 3]], None, cell(chip(1), np.full((4, 2), .5)))
    return sky_seen(align(o), rays=36, far=2, low=.25)


def bridge():
    """A bamboo and plank footbridge high over the road."""
    o = Mesh(); L = 11.5; top = lambda x: 5.0 + 1.0 * (1 - (x / L) ** 2); xs = np.linspace(-L, L, 24); w = 1.15
    P = np.array([[(x, y, top(x)) for x in xs] for y in (-w, w)]); T = np.stack(np.meshgrid(wave(np.linspace(0, 8, 24)), [0, 1]), -1); T2 = T.copy(); o.join(grid(P, cell(R['planks'], T2), flip=False)); o.join(grid(P - [0, 0, .12], cell(R['planks'], T2), (0, 0, 0, .4), flip=True))
    for y in (-w, w): o.join(tube([(x, y, top(x) - .08) for x in xs], .13, 6, R['cane'], along=6)); o.join(tube([(x, y * 1.02, top(x) + 1.0) for x in xs], .065, 5, R['cane'], along=6)); o.join(tube([(x, y * 1.02, top(x) + .55) for x in xs], .05, 5, R['cane'], along=6)); [o.join(tube([(x, y, top(x) - .1), (x, y * 1.02, top(x) + 1.05)], .055, 5, R['cane'])) for x in xs[::2]]
    for s in (-1, 1):
        for x in (L * .78, L): z = top(x); [o.join(limb((s * x + dx * .3, dy * 2.1, -.6), (s * x, dy * w * .8, z - .1), .11, .09, 0, 6, 'cane', 2)) for dx, dy in ((0, -1), (0, 1))]; o.join(limb((s * x, -1.8, 1.0), (s * x, 1.4, z - .7), .07, .07, 0, 5, 'cane', 1)); o.join(limb((s * x, 1.8, 1.0), (s * x, -1.4, z - .7), .07, .07, 0, 5, 'cane', 1))
        o.join(limb((s * L, 0, 5.0), (s * (L + 7), 0, .1), .10, .10, 0, 6, 'cane', 3)); q = np.array([(s * L, -w * .8, 5.02), (s * L, w * .8, 5.02), (s * (L + 7), w * .8, .1), (s * (L + 7), -w * .8, .1)]); o.join(slab(q, R['planks']))
    return sky_seen(align(o), rays=36, far=2.5, low=.15)


def bunting(span=19.0, flags=22):
    o = Mesh(); H = 5.6; z = lambda t: H - 1.5 * (1 - (2 * t - 1) ** 2)
    for s in (-1, 1): o.join(limb((s * span / 2, 0, -.5), (s * span / 2 * 1.01, 0, H + .3), .095, .07, 0, 6, 'cane', 3))
    ts = np.linspace(0, 1, 14); o.join(tube([(span * (t - .5), 0, z(t)) for t in ts], .025, 4, R['rope'], (0, 0, .25, 1)))
    for k in range(flags):
        t = (k + .5) / flags; x = span * (t - .5); w = .33; c = np.array([x, 0, z(t)]); d = np.array([0, .52, -.62]); reg = chip([0, 1, 3, 4, 2, 8, 5, 9][k % 8]); tri = np.array([c + [-w, 0, .05 * 0], c + [w, 0, 0], c + d])
        o.join(both_sides(Mesh().add(tri, [[0, 1, 2]], None, cell(reg, [[0, 0], [1, 0], [.5, 1]]), np.array([[0, 0, .25, 1], [0, 0, .25, 1], [0, 0, 1, 1]])[[0, 1, 2]])))
    return o


def flag():
    o = Mesh(); o.join(limb((0, 0, -.4), (.05, 0, 5.2), .08, .05, 0, 6, 'cane', 3)); n = 6; u = np.linspace(0, 1, n)
    P = np.array([[(.05 + 2.3 * q, .25 * math.sin(q * 5) * q + v * .15, 5.05 - (1.25 * (1 - .75 * q)) * v - .15 * q) for q in u] for v in (0, 1)]); T = np.stack(np.meshgrid(u, [0, 1]), -1); m = np.zeros((2, n, 4)); m[..., 0] = 1; m[..., 2] = u ** 1.2 * 1.3; m[..., 3] = 1
    g = grid(P, cell(R['cloth'], T), m); o.join(both_sides(g)); return o


def boat():
    n = 15; t = np.linspace(-1, 1, n); half = .78 * (1 - np.abs(t) ** 2.6) + .02; sheer = .55 + .95 * np.abs(t) ** 3; keel = .02 + .75 * np.abs(t) ** 4; L = 3.6; o = Mesh()
    a = np.linspace(-math.pi / 2, math.pi / 2, 9); P = np.array([[(half[i] * math.sin(q), t[i] * L, keel[i] + (sheer[i] - keel[i]) * (1 - math.cos(q) ** .8)) for q in a] for i in range(n)]); T = np.stack(np.meshgrid(np.linspace(0, 1, 9), wave(np.linspace(0, 2, n))), -1)[..., ::-1]
    o.join(grid(P, cell(R['boat'], T), (0, .1, 0, .9), flip=True)); I = P.copy(); I[..., 0] *= .93; I[..., 2] += .05; o.join(grid(I, cell(R['boat'], T), (0, 0, 0, .75), flip=False))
    for s in (0, -1): o.join(tube(P[:, s] + [0, 0, .02], .045, 5, R['cane'], along=3))
    for y in (-1.9, 1.9): o.join(box((1.0, .28, .05), R['planks'], centre=(0, y, .52)))
    q = np.linspace(0, math.pi, 9); C = np.array([[(.74 * math.cos(b), y, .55 + .95 * math.sin(b)) for b in q] for y in np.linspace(-1.15, 1.15, 5)]); T = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 5)), -1); o.join(both_sides(grid(C, cell(R['mat'], T))))
    return sky_seen(align(o), floor=False, rays=40, far=1.5, low=.2)


SPAN, HUMP = 15.5, .90  # The same numbers as in game/river.blood.


def beam(a, b, wide, high, region, m=(0, .3, 0, 1)):
    """A straight four-sided bar from a to b, `high` measured upwards."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, [0, 0, 1.0]); s = s / np.linalg.norm(s) if np.linalg.norm(s) > .05 else np.array([1.0, 0, 0]); u = np.cross(s, d); o = Mesh(); L = np.linalg.norm(b - a) / 2
    for n, w, h, k in ((s, u, wide, high), (-s, -u, wide, high), (u, -s, high, wide), (-u, s, high, wide)): q = np.array([a + n * h / 2 - w * k / 2, b + n * h / 2 - w * k / 2, b + n * h / 2 + w * k / 2, a + n * h / 2 + w * k / 2]); o.add(q, [[0, 1, 2, 3]], np.repeat(n[None], 4, 0), cell(region, [[.1, 0], [.1, min(1, L)], [.4, min(1, L)], [.4, 0]]), m)
    return o


def arch_bridge():
    """The bridge over the river: a deck of boards between two red iron arches. The road runs along y, and lies at z = 0.09."""
    o = Mesh(); rise = lambda y: .09 + HUMP * (1 - (y / SPAN) ** 2); W = 7.35; red = (1, .55, 0, 1); iron = R['paint']
    ys = np.linspace(-SPAN, SPAN, 32); xs = np.linspace(-W, W, 9); P = np.array([[(x, y, rise(y)) for x in xs] for y in ys]); T = np.stack(np.meshgrid(wave(xs / 2 + 4), wave(np.arange(32) / 2)), -1); worn = np.zeros((32, 9, 4)); worn[..., 3] = 1; o.join(grid(P, cell(R['deck'], T), worn))
    o.join(grid(P - [0, 0, .42], cell(R['deck'], T), (0, 0, 0, .35), flip=True))
    # Boards laid along the deck for the wheels.
    for x in (-3.55, -1.35, 1.35, 3.55): Q = np.array([[(x + s, y, rise(y) + .045) for s in (-.62, .62)] for y in np.linspace(-SPAN, SPAN, 17)]); t = np.stack(np.meshgrid([.02, .98], wave(np.arange(17) * .97)), -1)[..., ::-1]; m = np.zeros((17, 2, 4)); m[..., 3] = 1; o.join(grid(Q, cell(R['deck'], t), m))
    n = 10; Y = np.linspace(-SPAN, SPAN, n + 1); top = lambda y: rise(y) + .55 + 2.55 * (1 - (y / SPAN) ** 2)
    for s in (-1, 1):
        x = s * (W + .22)
        for i in range(n):
            a, b = Y[i], Y[i + 1]; o.join(beam((x, a, top(a)), (x, b, top(b)), .34, .36, iron, red)); o.join(beam((x, a, rise(a) - .20), (x, b, rise(b) - .20), .30, .52, iron, red))
            for z in (.45, .85):
                if top((a + b) / 2) - rise((a + b) / 2) > z + .2: o.join(beam((x - s * .16, a, rise(a) + z), (x - s * .16, b, rise(b) + z), .07, .09, iron, (0, .3, 0, 1)))
            if 0 < i < n: o.join(beam((x, a, rise(a)), (x, a, top(a)), .20, .20, iron, red))
            if 0 < i < n - 1: up = a < 0; o.join(beam((x, a if up else b, rise(a if up else b)), (x, b if up else a, top(b if up else a)), .12, .12, iron, red))
        # Kerbs in red and white show where the deck ends.
        k = 16; E = np.linspace(-SPAN, SPAN, k + 1)
        for i in range(k): a, b = E[i], E[i + 1]; o.join(beam((s * (W - .28), a, rise(a) + .11), (s * (W - .28), b, rise(b) + .11), .36, .24, iron, (1 if i % 2 else 0, .3, 0, 1)))
        for y in (-SPAN - .1, SPAN + .1): o.join(box((.72, .72, 2.3), R['paint'], (0, .2, 0, 1), (x, y, .62))); o.join(box((.86, .86, .20), R['cap'], (0, .3, 0, 1), (x, y, 1.86)))
    return sky_seen(align(o), rays=30, far=2.2, low=.3)


def bridge_stone():
    """What carries the bridge: two stone piers in the water and a wall at each bank."""
    o = Mesh(); r = np.random.default_rng(7)
    def block(x0, x1, y0, y1, z0, z1, lean=.0):
        for f in range(5):
            nu, nv = (9, 5) if f < 4 else (9, 3); u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv); U, V = np.meshgrid(u, v); g = lean * (1 - V)
            if f == 0: P = np.stack([x0 - g + (x1 - x0 + 2 * g) * U, 0 * U + y0 - g, z0 + (z1 - z0) * V], -1); n = (0, -1, 0)
            elif f == 1: P = np.stack([x1 + g - (x1 - x0 + 2 * g) * U, 0 * U + y1 + g, z0 + (z1 - z0) * V], -1); n = (0, 1, 0)
            elif f == 2: P = np.stack([0 * U + x1 + g, y0 - g + (y1 - y0 + 2 * g) * U, z0 + (z1 - z0) * V], -1); n = (1, 0, 0)
            elif f == 3: P = np.stack([0 * U + x0 - g, y1 + g - (y1 - y0 + 2 * g) * U, z0 + (z1 - z0) * V], -1); n = (-1, 0, 0)
            else: P = np.stack([x0 + (x1 - x0) * U, y0 + (y1 - y0) * V, 0 * U + z1], -1); n = (0, 0, 1)
            t = np.stack([(P[..., 0] + P[..., 1] * .7) / 26 % 1.0, (P[..., 2] + P[..., 1] * (f == 4)) / 26 % 1.0], -1); N = np.broadcast_to(np.array(n, float), P.shape); o.join(grid(P, t, (0, 0, 0, 1), N=N.copy()))
    for y in (-5.2, 5.2): block(-6.9, 6.9, y - .75, y + .75, -3.6, .35, .28); block(-7.4, 7.4, y - 1.0, y + 1.0, .20, .52)
    for y in (-1, 1): block(-8.3, 8.3, y * 14.9 - .7, y * 14.9 + .7, -3.2, -.10, .15)
    return align(o)


def rail():
    """Four metres of roadside barrier: white posts with red heads and two iron pipes."""
    o = Mesh()
    for x in (-1.0, 1.0): o.join(tube([(x, 0, -.7), (x, 0, 1.12), (x, 0, 1.22)], [.15, .13, .06], 7, R['post'], (0, .25, 0, 1), caps=False)); o.t[-24:] = o.t[-24:]
    for z in (.48, .86): o.join(tube([(-2.06, -.13, z), (2.06, -.13, z)], .062, 6, R['paint'], (0, .5, 0, 1)))
    return sky_seen(align(o), rays=30, far=1.2, low=.3)


def mustard(seed):
    """Four metres square of flowering mustard: heads of flowers above, stems at the sides."""
    r = np.random.default_rng(seed); o = Mesh(); up = np.array([0, 0, 1.0])
    P = []
    while len(P) < 44:
        q = r.uniform(-1.9, 1.9, (40, 2)); far = [min([9] + [math.hypot((e[0] - p[0] + 2) % 4 - 2, (e[1] - p[1] + 2) % 4 - 2) for p in P]) for e in q]; P.append(q[int(np.argmax(far))])
    for x, y in P:
        a = r.uniform(0, TAU); s = r.uniform(.30, .50); f = np.array([r.normal(0, .30), r.normal(0, .30), 1.0]); f /= np.linalg.norm(f); e = np.cross(f, [math.cos(a), math.sin(a), 0]); e /= np.linalg.norm(e); q = np.cross(f, e); c = np.array([x, y, r.uniform(.42, 1.0)]); g = r.random()
        o.add([c - e * s - q * s, c + e * s - q * s, c + e * s + q * s, c - e * s + q * s], [[0, 1, 2, 3]], np.repeat(f[None], 4, 0), cell(LEAF['mustard'], [[0, 1], [1, 1], [1, 0], [0, 0]], 0), (1, g, .55, .58 + .42 * (c[2] - .42) / .58))
    for k in range(12):
        x, y = r.uniform(-1.8, 1.8, 2); a = r.uniform(0, math.pi); s = np.array([math.cos(a), math.sin(a), 0]) * .58; b = np.array([x, y, -.10]); n = up + np.array([-math.sin(a), math.cos(a), 0]) * .3; n /= np.linalg.norm(n); g = r.random(); h = np.array([0, 0, 1.12]); o.add([b - s, b + s, b + s + h, b - s + h], [[0, 1, 2, 3]], np.repeat(n[None], 4, 0), cell(LEAF['mustem'], [[0, 1], [1, 1], [1, 0], [0, 0]], 0), np.array([[1, g, 0, .45], [1, g, 0, .45], [1, g, .6, 1], [1, g, .6, 1]]))
    return o


def lily():
    """A raft of water lilies, almost flat on the water."""
    s = 1.0; return Mesh().add([[-s, -s, 0], [s, -s, 0], [s, s, 0], [-s, s, 0]], [[0, 1, 2, 3]], [[0, 0, 1]] * 4, cell(LEAF['lily'], [[0, 1], [1, 1], [1, 0], [0, 0]], 0), (0, .5, .12, 1))


def crate(i):
    o = box((2.05, 2.05, 1.7), R['crateside'], (0, .25, 0, 1), top=R[f'crate{i}'], bevel=.13); o.v += [0, 0, .85]; return sky_seen(align(o), floor=False, rays=24, far=1, low=.3)


def mine():
    o = lathe([(.02, .50), (.25, .47), (.50, .33), (.62, .16), (.64, .06), (.60, 0)][::-1], 18, R['steel'], (0, .5, 0, 1)); a = np.arctan2(o.v[:, 1], o.v[:, 0]); q = np.hypot(o.v[:, 0], o.v[:, 1]) / .64; o.t = cell(R['minetop'], np.stack([.5 + np.cos(a) * q * .49, .5 + np.sin(a) * q * .49], 1))
    for i in range(8): b = i * TAU / 8; d = np.array([math.cos(b), math.sin(b), .42]); o.join(tube([d * .55 + [0, 0, .02], d * .90 + [0, 0, .02]], [.085, .02], 6, chip(11), (0, .6, 0, 1), caps=True))
    o = align(o); o.v *= 1.25; return sky_seen(o, rays=30, far=1, low=.35)


def rocket():
    """Points north. The game adds the flame."""
    r = .24; prof = [(-.95, .16), (-.80, r), (.45, r), (.80, r * .72), (1.02, r * .35), (1.14, .01)]
    o = tube([(0, y, 0) for y, _ in prof], [q for _, q in prof], 12, (R['rocket'][0], R['rocket'][1], R['rocket'][2], R['rocket'][3]), (0, .8, 0, 1)); o.t = cell(R['rocket'], np.stack([1 - (o.v[:, 1] + .95) / 2.09, (np.arctan2(o.v[:, 2], o.v[:, 0]) / TAU + .5)], 1))
    for i in range(4): a = i * TAU / 4 + TAU / 8; s = np.array([math.cos(a), 0, math.sin(a)]); o.join(both_sides(Mesh().add(np.array([s * r * .8 + [0, -.35, 0], s * r * .8 + [0, -.92, 0], s * .56 + [0, -1.05, 0], s * .52 + [0, -.80, 0]]), [[0, 1, 2, 3]], None, cell(chip(0), np.full((4, 2), .5)), (0, .5, 0, 1))))
    return align(o)


def post():
    o = tube([(0, 0, -.3), (0, 0, 1.15)], .085, 7, R['stripes'], (0, .2, 0, 1), caps=True); return sky_seen(align(o), rays=30, far=1.2)


def bale(): return sky_seen(align(box((1.9, 1.0, 1.0), R['hay'], centre=(0, 0, .46), bevel=.09)), rays=36, far=1.5, low=.2)


def animal(name, paint, frame=None):
    """One of the models art/animals.py made. A cow keeps the marks that say how it moves; only the last one is light."""
    z = np.load(f'{OUT}/animal_{name}.npz'); m = Mesh(); pick = (lambda a: a) if frame is None else (lambda a: a[frame]); m.add(pick(z['v']), z['f'], pick(z['n']), cell(R[paint], z['t'], 0), z['m'] if 'm' in z else (0, .05, 0, 1)); return sky_seen(m, rays=40, far=1.2, low=.45) if frame is None else m


def fair(name, paint=None):
    """One of the parts art/fair.py made."""
    z = np.load(f'{OUT}/fair_{name}.npz'); return Mesh().add(z['v'], z['f'], z['n'], cell(R[paint], z['t'], 0) if paint else z['t'], z['m'])


def everything():
    """All meshes in drawing order: name, look, whether it casts a shadow, and the mesh."""
    import car
    L = []; add = lambda n, look, m, shade=True: L.append((n, look, shade, m))
    b = car.build(); sky_seen(align(b), rays=56, far=1.2, low=.18); b.v *= car.GAME; add('car', 'car', b); w = align(car.wheel()); w.v *= car.GAME; add('wheel', 'car', w)
    for i in range(4): add(f'crate_{i}', 'props', crate(i))
    add('mine', 'props', mine()); add('rocket', 'props', rocket()); add('gate', 'props', gate()); add('bridge', 'props', bridge()); add('bunting', 'props', bunting()); add('flag', 'props', flag())
    for i in range(1, 5): add(f'board_{i}', 'props', board(f'sign{i}'))
    add('hut_tin', 'props', hut('tin')); add('hut_thatch', 'props', hut('thatch')); add('haystack', 'props', haystack()); add('fence', 'props', fence()); add('tyres', 'props', tyres()); add('post', 'props', post()); add('bale', 'props', bale()); add('boat', 'props', boat()); add('rail', 'props', rail()); add('arch', 'props', arch_bridge()); add('piers', 'rock', bridge_stone())
    for n in ('wheel_frame', 'wheel_rotor', 'wheel_cabin', 'mill_tower', 'mill_sails', 'pump_tower', 'pump_head', 'pump_fan', 'tube'): add(n, 'props', fair(n, 'mill' if n.startswith('mill') else 'tube' if n == 'tube' else None))
    P = [palm(11, 6.6, 1.5), palm(23, 7.8, 2.4), palm(37, 5.6, .7, n=15)]
    A = tree(41, [(0, .2, 4.9, 2.5, 1.8), (1.9, .6, 4.1, 1.9, 1.4), (-1.7, -.8, 4.2, 2.0, 1.5), (-.5, 1.9, 4.0, 1.8, 1.3), (.6, -1.9, 3.9, 1.7, 1.3)], 11.5, 2.15, ('broad1', 'broad2'))
    B = tree(53, [(0, 0, 6.2, 2.3, 1.9), (1.4, -1.0, 5.0, 1.8, 1.5), (-1.3, .9, 5.1, 1.9, 1.5), (.3, 1.5, 4.6, 1.5, 1.2)], 12.5, 2.0, ('broad2', 'broad1'), trunk=.30, fork=2.7)
    F = tree(67, [(0, 0, 4.8, 2.5, 1.2), (2.4, .7, 4.4, 1.9, 1.0), (-2.2, -.9, 4.4, 2.0, 1.0), (.4, -2.3, 4.2, 1.7, .9), (-.7, 2.2, 4.3, 1.8, .9)], 11, 2.0, ('flame', 'flame', 'broad2'), trunk=.30, fork=2.2)
    M, N = bamboo(71), banana(83)
    for n, (wood, leaf) in (('palm_a', P[0]), ('palm_b', P[1]), ('palm_c', P[2]), ('tree_a', A), ('tree_b', B), ('flame', F), ('bamboo', M), ('banana', N)): add(n + '_wood', 'props', wood); add(n + '_leaf', 'leaf', leaf)
    add('bush_a', 'leaf', bush(91)); add('bush_b', 'leaf', bush(97, 24, 1.0, .8, 'broad2', 1.3)); add('tuft_a', 'leaf', tuft(101, 'tuft1')); add('tuft_b', 'leaf', tuft(103, 'tuft2')); add('reeds', 'leaf', tuft(107, 'reeds', 7, 1.35, .55, .18)); add('rice', 'leaf', rice(109), False); add('mustard', 'leaf', mustard(111), False)
    for n in ('daisy', 'marigold', 'pink'): add(n, 'leaf', tuft(113 + len(n), n, 4, .8, .55, .16), False)
    add('lily', 'leaf', lily(), False)
    add('rock_a', 'rock', boulder(113, (1.5, 1.2, 1.1))); add('rock_b', 'rock', boulder(127, (2.4, 2.0, 2.1))); add('rock_c', 'rock', boulder(131, (.8, .65, .5), 8, 2)); add('cliff_a', 'rock', cliff(137)); add('cliff_b', 'rock', cliff(149, 12.0, 7.2, 6.0))
    for n in ('cow_a', 'cow_b', 'cow_c'): add(n, 'props', animal(n, n))
    for k in range(16): add(f'eagle_{k}', 'props', animal('eagle', 'eagle', k))
    add('bank', 'rock', bank(151))
    return L
