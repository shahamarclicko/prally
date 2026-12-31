"""Small modelling toolbox. A Mesh is arrays of places, normals, texture numbers, marks and triangles.
Marks are four numbers from 0 to 1: how much the tint colours it, gloss, sway in the wind, and open sky (1) to shade (0)."""
import numpy as np
import math


class Mesh:
    def __init__(self):
        self.v = np.zeros((0, 3)); self.n = np.zeros((0, 3)); self.t = np.zeros((0, 2)); self.m = np.zeros((0, 4)); self.f = np.zeros((0, 3), int)

    def add(self, v, f, n=None, t=None, m=(0, 0, 0, 1)):
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int)
        if f.shape[-1] == 4: f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        if n is None: v, f, t, n = flat(v, f, t)
        t = np.zeros((len(v), 2)) if t is None else np.asarray(t, float).reshape(-1, 2)
        m = np.broadcast_to(np.asarray(m, float), (len(v), 4)).copy()
        self.f = np.concatenate([self.f, f + len(self.v)])
        self.v = np.concatenate([self.v, v]); self.n = np.concatenate([self.n, np.asarray(n, float).reshape(-1, 3)])
        self.t = np.concatenate([self.t, t]); self.m = np.concatenate([self.m, m])
        return self

    def join(self, o, at=(0, 0, 0), turn=0.0, size=1.0, tilt=0.0, roll=0.0):
        """Adds another mesh: tilted forwards, rolled right, turned clockwise from north, then moved."""
        r = rot(turn, tilt, roll)
        k = np.broadcast_to(np.asarray(size, float), 3)
        v = (o.v * k) @ r.T + np.asarray(at, float)
        n = (o.n / k) @ r.T; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        self.f = np.concatenate([self.f, o.f + len(self.v)])
        self.v = np.concatenate([self.v, v]); self.n = np.concatenate([self.n, n]); self.t = np.concatenate([self.t, o.t]); self.m = np.concatenate([self.m, o.m])
        return self

    def scaled(self, k):
        self.v = self.v * k; return self


def rot(turn, tilt=0.0, roll=0.0):
    c, s = math.cos(turn), math.sin(turn); z = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    c, s = math.cos(tilt), math.sin(tilt); x = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    c, s = math.cos(roll), math.sin(roll); y = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return z @ x @ y


def flat(v, f, t):
    """Gives every triangle its own corners and one normal, for hard edges."""
    p = v[f]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    t2 = None if t is None else np.asarray(t, float).reshape(-1, 2)[f].reshape(-1, 2)
    return p.reshape(-1, 3), np.arange(len(f) * 3).reshape(-1, 3), t2, np.repeat(n, 3, 0)


def cell(region, t, inset=0.004):
    """Fits texture numbers from 0 to 1 into a named place of the sheet."""
    u0, v0, u1, v1 = region
    t = np.asarray(t, float)
    return np.stack([u0 + (u1 - u0) * (inset + (1 - 2 * inset) * t[..., 0]), v0 + (v1 - v0) * (inset + (1 - 2 * inset) * t[..., 1])], -1)


def wave(t):
    """Runs 0 to 1 and back again, so a texture can go round more than once without a tear."""
    t = np.asarray(t, float) % 2.0; return np.where(t > 1, 2 - t, t)


def box(size, region, m=(0, 0, 0, 1), centre=(0, 0, 0), top=None, bevel=0.0):
    """A box with soft edges if asked. Sides show `region`, the top shows `top` if given."""
    sx, sy, sz = [s / 2 for s in size]; out = Mesh()
    faces = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, -1, 0)), ((0, 1, 0), (-1, 0, 0)), ((0, -1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 0)), ((0, 0, -1), (1, 0, 0))]
    h = np.array([sx, sy, sz])
    for n, a in faces:
        n = np.array(n, float); a = np.array(a, float); b = np.cross(n, a)
        c = n * h; e = a * (np.abs(a) @ h - bevel); g = b * (np.abs(b) @ h - bevel)
        q = np.array([c - e - g, c + e - g, c + e + g, c - e + g])
        r = top if (top is not None and n[2] > 0) else region
        out.add(q, [[0, 1, 2, 3]], np.repeat(n[None], 4, 0), cell(r, [[0, 1], [1, 1], [1, 0], [0, 0]]), m)
    if bevel > 0:
        for i in range(3):
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    j, k = (i + 1) % 3, (i + 2) % 3
                    n1 = np.zeros(3); n1[j] = s1; n2 = np.zeros(3); n2[k] = s2; ax = np.zeros(3); ax[i] = 1
                    L = h[i] - bevel
                    p1 = n1 * h[j] + n2 * (h[k] - bevel); p2 = n1 * (h[j] - bevel) + n2 * h[k]
                    q = np.array([p1 - ax * L, p1 + ax * L, p2 + ax * L, p2 - ax * L]); nn = np.array([n1, n1, n2, n2])
                    fc = [[0, 1, 2, 3]] if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n1 + n2) > 0 else [[3, 2, 1, 0]]
                    out.add(q, fc, nn, cell(region, [[0, .02], [1, .02], [1, .05], [0, .05]]), m)
    out.v += np.asarray(centre, float)
    return out


def tube(path, radii, sides, region, m=(0, 0, 0, 1), wraps=1.0, caps=False, along=1.0, squash=1.0):
    """A round pipe along a path. The texture runs once along it and `wraps` times round it."""
    p = np.asarray(path, float); k = len(p); radii = np.broadcast_to(np.asarray(radii, float), k)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    ref = np.array([1.0, 0, 0]) if abs(d[0][0]) < 0.8 else np.array([0, 1.0, 0])
    A = []
    for i in range(k):
        s = np.cross(d[i], ref); s /= np.linalg.norm(s); ref = np.cross(s, d[i]); A.append((s, ref))
    a = np.linspace(0, 2 * np.pi, sides + 1)
    V, N, T = [], [], []
    for i in range(k):
        s, r = A[i]; ring = np.cos(a)[:, None] * s + np.sin(a)[:, None] * r * squash
        V.append(p[i] + ring * radii[i]); N.append(ring / np.linalg.norm(ring, axis=1)[:, None])
        T.append(np.stack([wave(a / (2 * np.pi) * wraps), np.full(sides + 1, 1 - wave(i / (k - 1) * along))], 1))
    q = np.arange(k * (sides + 1)).reshape(k, sides + 1)
    F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    out = Mesh().add(np.concatenate(V), F, np.concatenate(N), cell(region, np.concatenate(T)), m)
    if caps:
        for i, sg in ((0, -1), (k - 1, 1)):
            ring = V[i][:-1]; c = p[i]; v = np.concatenate([[c], ring]); j = np.arange(sides)
            f = np.stack([np.zeros(sides, int), 1 + j, 1 + (j + 1) % sides], 1)
            if np.dot(np.cross(ring[0] - c, ring[1] - c), d[i] * sg) < 0: f = f[:, ::-1]
            tt = np.concatenate([[[0.5, 0.5]], 0.5 + 0.45 * np.stack([np.cos(a[:-1]), np.sin(a[:-1])], 1)])
            out.add(v, f, np.repeat((d[i] * sg)[None], sides + 1, 0), cell(region, tt), m)
    return out


def lathe(profile, sides, region, m=(0, 0, 0, 1), wraps=1.0, along=1.0):
    """Spins a profile of (radius, height) points round the upright axis."""
    p = np.asarray(profile, float); k = len(p)
    d = np.gradient(p, axis=0); nr = np.stack([d[:, 1], -d[:, 0]], 1); nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]
    a = np.linspace(0, 2 * np.pi, sides + 1)
    V = np.stack([p[:, 0:1] * np.cos(a), p[:, 0:1] * np.sin(a), np.repeat(p[:, 1:2], sides + 1, 1)], -1)
    N = np.stack([nr[:, 0:1] * np.cos(a), nr[:, 0:1] * np.sin(a), np.repeat(nr[:, 1:2], sides + 1, 1)], -1)
    T = np.stack([np.repeat(wave(a / (2 * np.pi) * wraps)[None], k, 0), np.repeat(1 - wave(np.linspace(0, along, k))[:, None], sides + 1, 1)], -1)
    q = np.arange(k * (sides + 1)).reshape(k, sides + 1)
    F = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
    return Mesh().add(V.reshape(-1, 3), F, N.reshape(-1, 3), cell(region, T.reshape(-1, 2)), m)


def grid(P, T, m=(0, 0, 0, 1), flip=False, N=None):
    """A smooth sheet through a grid of points."""
    P = np.asarray(P, float); h, w = P.shape[:2]
    if N is None:
        a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); N = np.cross(a, b); N /= np.maximum(np.linalg.norm(N, axis=-1), 1e-9)[..., None]
        if flip: N = -N
    q = np.arange(h * w).reshape(h, w)
    F = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
    if flip: F = F[:, ::-1]
    mm = np.asarray(m, float)
    return Mesh().add(P.reshape(-1, 3), F, N.reshape(-1, 3), np.asarray(T, float).reshape(-1, 2), mm.reshape(-1, 4) if mm.ndim == 3 else mm)


def ball(r, region, m=(0, 0, 0, 1), sides=12, rings=7, squash=(1, 1, 1)):
    a = np.linspace(-np.pi / 2, np.pi / 2, rings)
    out = lathe(np.stack([np.cos(a), np.sin(a)], 1), sides, region, m)
    out.n = out.v / np.maximum(np.linalg.norm(out.v, axis=1), 1e-9)[:, None]
    s = np.asarray(squash, float) * r; out.v = out.v * s; out.n = out.n / s; out.n /= np.linalg.norm(out.n, axis=1)[:, None]
    return out


def cards(where, facing, spin, wide, high, region, normal, m, anchor=0.5):
    """Flat pictures standing at points: `facing` is the way each looks, `anchor` where along its height it is held."""
    where = np.asarray(where, float); n = len(where)
    f = np.asarray(facing, float); f = f / np.linalg.norm(f, axis=1)[:, None]
    ref = np.where(np.abs(f[:, 2:3]) > 0.95, [[0, 1.0, 0]], [[0, 0, 1.0]])
    s = np.cross(ref, f); s /= np.linalg.norm(s, axis=1)[:, None]; u = np.cross(f, s)
    c, k = np.cos(spin)[:, None], np.sin(spin)[:, None]; a = s * c + u * k; b = np.cross(f, a)
    wide = np.broadcast_to(np.asarray(wide, float), n)[:, None]; high = np.broadcast_to(np.asarray(high, float), n)[:, None]
    lo = -anchor * high; hi = (1 - anchor) * high
    V = np.stack([where - a * wide / 2 + b * lo, where + a * wide / 2 + b * lo, where + a * wide / 2 + b * hi, where - a * wide / 2 + b * hi], 1)
    T = np.broadcast_to(cell(region, np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float), 0.0), (n, 4, 2)) if not callable(region) else region(n)
    N = np.repeat(np.asarray(normal, float)[:, None], 4, 1)
    mm = np.asarray(m, float); mm = np.repeat(mm[:, None], 4, 1).reshape(-1, 4) if mm.ndim == 2 else mm
    return Mesh().add(V.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4), N.reshape(-1, 3), T.reshape(-1, 2), mm)


def sky_seen(mesh, others=(), floor=True, rays=72, far=2.5, power=1.0, low=0.0):
    """How open each corner is to the sky, from 0 to 1, found by sending rays out. Written into the fourth mark."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    vs = [mesh.v]; fs = [mesh.f]; k = len(mesh.v)
    for o in others: vs.append(o.v); fs.append(o.f + k); k += len(o.v)
    if floor: vs.append(np.array([[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], float)); fs.append(np.array([[0, 1, 2], [0, 2, 3]]) + k)
    tree = BVHTree.FromPolygons([tuple(p) for p in np.concatenate(vs)], [tuple(int(i) for i in t) for t in np.concatenate(fs)])
    i = np.arange(rays) + 0.5; ph = np.arccos(1 - i / rays * 0.98); th = np.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); W = D[:, 2]
    key = np.round(np.concatenate([mesh.v, mesh.n], 1), 3); uniq, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    val = np.zeros(len(uniq))
    for q, row in enumerate(uniq):
        p, n = row[:3], row[3:]; n = n / max(np.linalg.norm(n), 1e-9)
        a = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.8 else [0, 1.0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
        d = D[:, 0:1] * a + D[:, 1:2] * b + D[:, 2:3] * n; o = Vector(p + n * 0.012)
        s = 0.0
        for w, r in zip(W, d):
            h = tree.ray_cast(o, Vector(r), far)
            s += w if h[0] is None else w * min(1.0, h[3] / far) * 0.55
        val[q] = s / W.sum()
    mesh.m[:, 3] *= np.clip(low + (1 - low) * val[inv] ** power, 0, 1)
    return mesh


def to_blender(mesh, name, mat):
    from kit import mesh as put
    o = put(name, mesh.v, mesh.f, mat, uvs=mesh.t[mesh.f.ravel()], smooth=True)
    o.data.normals_split_custom_set_from_vertices([tuple(n) for n in mesh.n])
    return o


def align(mesh):
    """Turns round every triangle that faces away from its own normals."""
    p = mesh.v[mesh.f]; g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); keep = np.linalg.norm(g, axis=1) > 1e-10
    back = (g * mesh.n[mesh.f].mean(1)).sum(1) < 0
    f = mesh.f.copy(); f[back] = f[back][:, ::-1]; mesh.f = f[keep]
    return mesh
