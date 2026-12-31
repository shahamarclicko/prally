"""Ground textures that repeat without a seam: real blades, pebbles and clay, lit by the game's sun and photographed from above.
The fourth channel is height, which the game uses to let grass grow over the edge of the road instead of fading into it."""
import sys
from kit import *
from PIL import Image


def blades(n_clumps, per, size, length, width, tones, seed, spread=0.16, lean=0.9, patchy=0.0, field=None):
    """Bent grass blades in clumps. Returns vertices, faces and colours."""
    r = np.random.default_rng(seed)
    cx, cy = r.uniform(-size / 2, size / 2, (2, n_clumps))
    if field is not None:
        keep = r.random(n_clumps) < field(cx, cy); cx, cy = cx[keep], cy[keep]
    tone_noise = tile_noise(256, 2.6, seed + 5)
    clump_tone = at(tone_noise, cx, cy, size) * 1.5 - 0.25 + r.normal(0, 0.16, len(cx))
    clump_len = r.uniform(0.75, 1.25, len(cx))
    cx, cy, ids = repeat_edges(cx, cy, size, 0.8)
    tone = np.repeat(clump_tone[ids], per); clen = np.repeat(clump_len[ids], per)
    # The same clump must look the same on both sides of the seam.
    base = np.random.default_rng(seed + 1)
    pool = base.random((8, len(clump_tone) * per)).astype(np.float32)
    pick = (ids[:, None] * per + np.arange(per)).ravel()
    a, b, c, d, e, f, g, h = pool[:, pick]
    ang = a * 2 * np.pi; rad = spread * np.sqrt(b)
    x = np.repeat(cx, per) + np.cos(ang) * rad; y = np.repeat(cy, per) + np.sin(ang) * rad
    way = ang + (c - 0.5) * 2.4
    L = length * (0.55 + 0.9 * d) * clen; W = width * (0.7 + 0.7 * e)
    tilt = lean * (0.35 + 0.85 * f)
    n = len(x); seg = 4
    V = np.zeros((n, seg * 2 + 1, 3), np.float32); C = np.zeros((n, seg * 2 + 1, 3), np.float32)
    ux, uy = np.cos(way), np.sin(way); px, py = -uy, ux
    twist = (g - 0.5) * 1.2
    tones = np.array([lin(t) for t in tones])
    tn = np.clip(tone + (h - 0.5) * 0.45, 0, 0.999) * (len(tones) - 1)
    i0 = np.floor(tn).astype(int); fr = (tn - i0)[:, None]
    col = tones[i0] * (1 - fr) + tones[np.minimum(i0 + 1, len(tones) - 1)] * fr
    pos_x = x.copy(); pos_y = y.copy(); z = np.zeros(n)
    for s in range(seg + 1):
        t = s / seg
        w = W * (1 - t ** 1.7) * 0.5
        bend = tilt * (0.25 + 1.25 * t)
        if s:
            pos_x = pos_x + ux * np.sin(bend) * L / seg; pos_y = pos_y + uy * np.sin(bend) * L / seg; z = np.maximum(z + np.cos(bend) * L / seg, 0.01)
        shade = (0.50 + 0.62 * t)[None] if np.ndim(t) else 0.50 + 0.62 * t
        if s < seg:
            for k, sg in ((0, -1), (1, 1)):
                V[:, s * 2 + k, 0] = pos_x + (px * np.cos(twist * t) + ux * 0.0) * w * sg
                V[:, s * 2 + k, 1] = pos_y + py * np.cos(twist * t) * w * sg
                V[:, s * 2 + k, 2] = z + np.sin(twist * t) * w * sg
                C[:, s * 2 + k] = col * shade
        else:
            V[:, s * 2, 0] = pos_x; V[:, s * 2, 1] = pos_y; V[:, s * 2, 2] = z; C[:, s * 2] = col * shade
    F = []
    k = seg * 2 + 1
    o = np.arange(n)[:, None] * k
    for s in range(seg - 1):
        F.append(o + np.array([s * 2, s * 2 + 1, s * 2 + 3])); F.append(o + np.array([s * 2, s * 2 + 3, s * 2 + 2]))
    F.append(o + np.array([seg * 2 - 2, seg * 2 - 1, seg * 2]))
    return V.reshape(-1, 3), np.concatenate(F), C.reshape(-1, 3)


def stones(n, size, rmin, rmax, tones, seed, sink=0.35, power=2.2, height=None, field=None):
    """Lumpy pebbles pressed into the ground."""
    r = np.random.default_rng(seed)
    x, y = r.uniform(-size / 2, size / 2, (2, n))
    if field is not None:
        keep = r.random(n) < field(x, y); x, y = x[keep], y[keep]
    n = len(x)
    R = rmin + (rmax - rmin) * r.random(n) ** power
    seeds = r.random((n, 6))
    x, y, ids = repeat_edges(x, y, size, rmax * 2)
    R = R[ids]; s = seeds[ids]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    ob = bpy.context.object; me = ob.data
    bv = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', bv); bv = bv.reshape(-1, 3)
    bf = np.array([list(p.vertices) for p in me.polygons], np.int32)
    bpy.data.objects.remove(ob)
    nv = len(bv)
    dirs = np.random.default_rng(3).normal(size=(5, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    lump = 1 + 0.18 * np.sin(3 * (bv @ dirs[0])[None] + s[:, :1] * 6.3) + 0.14 * np.sin(5 * (bv @ dirs[1])[None] + s[:, 1:2] * 6.3) + 0.08 * np.sin(9 * (bv @ dirs[2])[None] + s[:, 2:3] * 6.3)
    P = bv[None] * lump[..., None]
    P[..., 0] *= 0.75 + 0.5 * s[:, 3:4]; P[..., 2] *= 0.5 + 0.35 * s[:, 4:5]
    a = s[:, 5] * 6.283; ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    X = P[..., 0] * ca - P[..., 1] * sa; Y = P[..., 0] * sa + P[..., 1] * ca
    V = np.stack([X * R[:, None] + x[:, None], Y * R[:, None] + y[:, None], P[..., 2] * R[:, None]], -1)
    z0 = 0 if height is None else height(x, y)
    V[..., 2] += (z0 + R * (0.5 - sink))[:, None] if np.ndim(z0) else z0 + (R * (0.5 - sink))[:, None]
    tones = np.array([lin(t) for t in tones])
    c = tones[(s[:, 0] * 997).astype(int) % len(tones)] * (0.8 + 0.4 * s[:, 1:2])
    F = (bf[None] + np.arange(len(x))[:, None, None] * nv).reshape(-1, 3)
    return V.reshape(-1, 3), F, np.repeat(c, nv, 0)


def sheet(size, n, height, colour):
    """A bumpy ground plane, a little bigger than the picture."""
    m = 1.12
    g = np.linspace(-size / 2 * m, size / 2 * m, n)
    X, Y = np.meshgrid(g, g)
    Z = height(X, Y); C = colour(X, Y, Z)
    i = np.arange(n * n).reshape(n, n)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return np.stack([X, Y, Z], -1).reshape(-1, 3), F, C.reshape(-1, 3)


def litter(n, size, tones, seed, length=0.12, height=None, field=None):
    """Fallen leaves and straw."""
    r = np.random.default_rng(seed)
    x, y = r.uniform(-size / 2, size / 2, (2, n))
    if field is not None:
        keep = r.random(n) < field(x, y); x, y = x[keep], y[keep]
    s = r.random((len(x), 6)); x, y, ids = repeat_edges(x, y, size, 0.4); s = s[ids]
    t = np.linspace(-1, 1, 5); k = len(t)
    L = length * (0.5 + s[:, 0]); W = L * (0.22 + 0.25 * s[:, 1])
    a = s[:, 2] * 6.283
    V = np.zeros((len(x), k * 2, 3), np.float32)
    for i, tt in enumerate(t):
        w = W * np.sqrt(max(0.02, 1 - tt * tt)) * 0.5
        for j, sg in ((0, -1), (1, 1)):
            lx = tt * L * 0.5; ly = w * sg
            V[:, i * 2 + j, 0] = x + np.cos(a) * lx - np.sin(a) * ly
            V[:, i * 2 + j, 1] = y + np.sin(a) * lx + np.cos(a) * ly
            V[:, i * 2 + j, 2] = 0.02 + 0.03 * s[:, 3] + 0.25 * L * (s[:, 4] - 0.3) * tt * tt + ly * (s[:, 5] - 0.5)
    if height is not None: V[..., 2] += height(x, y)[:, None]
    tones = np.array([lin(q) for q in tones]); c = tones[(s[:, 5] * 991).astype(int) % len(tones)] * (0.75 + 0.5 * s[:, 1:2])
    F = np.concatenate([np.arange(len(x))[:, None] * (k * 2) + np.array([i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2]) for i in range(k - 1)])
    return V.reshape(-1, 3), F, np.repeat(c, k * 2, 0)


def shoot(name, size, px, samples, zmax, target=None, contrast=1.0):
    """Renders colour and height, evens the light out so tiles do not show, and saves both."""
    s = bpy.context.scene
    s.view_layers[0].use_pass_z = True
    camera_top(size, z=20)
    render(f'{OUT}/{name}_raw.png')
    img = np.asarray(Image.open(f'{OUT}/{name}_raw.png').convert('RGB'), np.float32) / 255
    # Height from a second, very cheap render: every surface shows how high it is.
    for m in bpy.data.materials:
        t = m.node_tree; t.nodes.clear()
        g = t.nodes.new('ShaderNodeNewGeometry'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange')
        mr.inputs[1].default_value = -0.04; mr.inputs[2].default_value = zmax
        e = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial')
        t.links.new(g.outputs['Position'], sep.inputs[0]); t.links.new(sep.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
    s.cycles.samples = 8; s.cycles.use_denoising = False; s.view_settings.view_transform = 'Raw'
    render(f'{OUT}/{name}_h.png')
    h = np.asarray(Image.open(f'{OUT}/{name}_h.png').convert('RGB'), np.float32)[..., 0] / 255
    # Take out slow changes in brightness: they would show as a grid of squares from afar.
    from scipy.ndimage import gaussian_filter
    lo = np.stack([gaussian_filter(img[..., k], px / 9, mode='wrap') for k in range(3)], -1)
    mean = img.mean((0, 1)) if target is None else np.array([(target >> 16) & 255, (target >> 8) & 255, target & 255]) / 255
    flat = img - lo * 0.8 - img.mean((0, 1)) * 0.2
    out = np.clip(mean + flat * contrast, 0, 1)
    rgba = np.dstack([out, h])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(f'{OUT}/{name}.png')
    print(name, 'mean', (out.mean((0, 1)) * 255).round(), 'height', h.min().round(2), h.mean().round(2), h.max().round(2), flush=True)


def grass(px, samples):
    S = 12.0
    fresh(samples, (px, px)); sky(0.75); sun(3.4, 4)
    bump = tile_noise(512, 2.4, 11)
    V, F, C = sheet(S, 400, lambda x, y: at(bump, x, y, S) * 0.10, lambda x, y, z: lin(0x4a3b22) * (0.6 + 0.8 * at(bump, x * 3, y * 3, S))[..., None])
    mesh('soil', V, F, material('soil', rough=1, attribute=True), C, smooth=True)
    green = (0x4c6424, 0x5f7a2c, 0x718c34, 0x86993f, 0xa39c50, 0xb8a563)
    leaf = material('leaf', rough=0.55, spec=0.35, attribute=True, translucent=0.22)
    V, F, C = blades(9500, 13, S, 0.42, 0.046, green, 21, spread=0.17)
    mesh('blades', V, F, leaf, C)
    V, F, C = blades(2600, 9, S, 0.62, 0.036, (0x7a8a3c, 0x9a9a52, 0xc0ae72, 0x6d8434), 22, spread=0.10, lean=0.7)
    mesh('tall', V, F, leaf, C)
    # Small broad-leaved weeds break up the blades.
    V, F, C = blades(700, 9, S, 0.17, 0.11, (0x4f7a2c, 0x6b9138, 0x3f6626), 23, spread=0.07, lean=1.25)
    mesh('weeds', V, F, leaf, C)
    shoot('grass', S, px, samples, 0.55, target=0x67783a)


def meadow(px, samples):
    """Drier, thinner grass with earth showing through, for worn places and to break up the green."""
    S = 12.0
    fresh(samples, (px, px)); sky(0.75); sun(3.4, 4)
    bump = tile_noise(512, 2.2, 31); patch = tile_noise(256, 2.6, 32)
    V, F, C = sheet(S, 500, lambda x, y: at(bump, x, y, S) * 0.12, lambda x, y, z: (lin(0x8a6d45) * (0.55 + 0.75 * at(bump, x * 4, y * 4, S))[..., None]))
    mesh('soil', V, F, material('soil', rough=1, attribute=True), C, smooth=True)
    dry = (0x7d7a38, 0x98904a, 0xb3a45f, 0xc7b57a, 0x8c8a44, 0x6d7a34)
    leaf = material('leaf', rough=0.6, spec=0.3, attribute=True, translucent=0.2)
    thin = lambda x, y: np.clip(at(patch, x, y, S) * 2.2 - 0.35, 0.10, 1)
    V, F, C = blades(8200, 11, S, 0.36, 0.040, dry, 33, spread=0.15, field=thin)
    mesh('blades', V, F, leaf, C)
    V, F, C = stones(1500, S, 0.02, 0.10, (0x9c8b74, 0x85776a, 0xb3a18a), 34)
    mesh('stones', V, F, material('stone', rough=0.9, attribute=True), C, smooth=True)
    V, F, C = litter(1800, S, (0xb08d4f, 0x8f6a35, 0xc9ab6b), 35)
    mesh('litter', V, F, material('lit', rough=0.8, attribute=True), C)
    shoot('meadow', S, px, samples, 0.5, target=0x857b47)


def dirt(px, samples):
    """The racing surface: clay packed hard by tyres."""
    S = 10.0
    fresh(samples, (px, px)); sky(0.7); sun(3.6, 3)
    a = tile_noise(1024, 1.9, 41, low=2); b = tile_noise(1024, 1.0, 42, low=30, high=300); c = tile_noise(512, 2.4, 43)
    H = lambda x, y: (at(a, x, y, S) - 0.5) * 0.10 + (at(b, x, y, S) - 0.5) * 0.030
    base, dark, pale = lin(0xb48a60), lin(0x8d6543), lin(0xcdaa7e)

    def col(x, y, z):
        t = np.clip(at(c, x, y, S) * 1.4 - 0.2, 0, 1)[..., None]; q = at(b, x, y, S)[..., None]
        return (dark * (1 - t) + base * t) * (0.72 + 0.5 * q) + pale * 0.10 * at(a, x * 2, y * 2, S)[..., None]
    V, F, C = sheet(S, 1300, H, col)
    mesh('clay', V, F, material('clay', rough=0.92, spec=0.2, attribute=True), C, smooth=True)
    V, F, C = stones(8000, S, 0.010, 0.045, (0xa58763, 0x96795c, 0xb99c78, 0x86694f, 0xb09070), 44, sink=0.55, power=3.0, height=H)
    mesh('grit', V, F, material('grit', rough=0.85, attribute=True), C, smooth=True)
    V, F, C = stones(110, S, 0.04, 0.10, (0xa18a70, 0x8c7662, 0xb39d82), 45, sink=0.68, power=2.4, height=H)
    mesh('stones', V, F, material('stone', rough=0.8, attribute=True), C, smooth=True)
    shoot('dirt', S, px, samples, 0.14, target=0xae855c)


def rough(px, samples):
    """Loose soil, gravel and dead leaves: verges, ditches, under trees."""
    S = 10.0
    fresh(samples, (px, px)); sky(0.75); sun(3.4, 3)
    a = tile_noise(1024, 1.7, 51, low=2); b = tile_noise(1024, 0.9, 52, low=24, high=300); c = tile_noise(512, 2.2, 53)
    H = lambda x, y: (at(a, x, y, S) - 0.5) * 0.30 + (at(b, x, y, S) - 0.5) * 0.07
    dark, mid = lin(0x4f3825), lin(0x80603f)
    V, F, C = sheet(S, 1100, H, lambda x, y, z: (dark + (mid - dark) * np.clip(at(c, x, y, S) * 1.3 - 0.1, 0, 1)[..., None]) * (0.65 + 0.7 * at(b, x, y, S))[..., None])
    mesh('soil', V, F, material('soil', rough=0.95, attribute=True), C, smooth=True)
    V, F, C = stones(7000, S, 0.014, 0.062, (0x7d6548, 0x6b5744, 0x94795a, 0x59483a, 0x9c8465), 54, sink=0.45, power=2.8, height=H)
    mesh('gravel', V, F, material('gravel', rough=0.85, attribute=True), C, smooth=True)
    V, F, C = stones(70, S, 0.06, 0.15, (0x85765f, 0x72665a, 0x958570), 55, sink=0.55, power=1.8, height=H)
    mesh('stones', V, F, material('stone', rough=0.8, attribute=True), C, smooth=True)
    V, F, C = litter(3600, S, (0x9a7440, 0x7a5527, 0xb8924f, 0x5f4422, 0x8d8a3c), 56, height=H)
    mesh('litter', V, F, material('lit', rough=0.7, attribute=True), C)
    grn = tile_noise(256, 2.0, 57)
    V, F, C = blades(2300, 9, S, 0.30, 0.036, (0x55702a, 0x75882f, 0x9a9448), 58, spread=0.11, field=lambda x, y: np.clip(at(grn, x, y, S) * 3 - 1.5, 0, 1))
    V[:, 2] += H(V[:, 0], V[:, 1])
    mesh('blades', V, F, material('leaf', rough=0.6, attribute=True, translucent=0.2), C)
    shoot('rough', S, px, samples, 0.42, target=0x775a3c)


def rock(px, samples):
    """Weathered stone for cliffs and boulders."""
    S = 6.0
    fresh(samples, (px, px)); sky(0.8); sun(2.8, 4)
    a = tile_noise(1024, 2.4, 61, low=1); b = tile_noise(1024, 2.0, 62, low=5, high=200); c = tile_noise(512, 2.4, 63); e = tile_noise(1024, 1.0, 65, low=40, high=400)
    # Cracks: the borders between random cells.
    r = np.random.default_rng(64); pts = r.uniform(-S / 2, S / 2, (46, 2)); allp = np.concatenate([pts + np.array([i, j]) * S for i in (-1, 0, 1) for j in (-1, 0, 1)])
    from scipy.spatial import cKDTree
    tree = cKDTree(allp)

    def H(x, y):
        w = np.stack([x + (at(a, x, y, S) - 0.5) * 1.3, y + (at(a, x + 2.1, y + 1.3, S) - 0.5) * 1.3], -1)
        d, i = tree.query(w, k=2)
        edge = np.clip((d[..., 1] - d[..., 0]) / 0.16, 0, 1)
        step = ((i[..., 0] % len(pts)) * 0.377 % 1.0)
        return step * 0.30 + (edge ** 0.5 - 1) * 0.20 + (at(a, x, y, S) - 0.5) * 0.5 + np.abs(at(b, x, y, S) - 0.5) * -0.34 + (at(e, x, y, S) - 0.5) * 0.022
    d1, d2, d3 = lin(0x968a78), lin(0x6f675c), lin(0xb7a98f)

    def col(x, y, z):
        t = at(c, x, y, S)[..., None]; q = at(b, x + 1.1, y, S)[..., None]; g = at(e, x, y, S)[..., None]
        k = (d2 + (d1 - d2) * np.clip(t * 1.5 - 0.2, 0, 1)) * (0.62 + 0.5 * q + 0.28 * g)
        moss = np.clip(at(c, x + 3, y + 2, S) * 4 - 2.7, 0, 1)[..., None] * 0.55
        return k * (1 - moss) + lin(0x69703a) * moss + d3 * 0.08
    V, F, C = sheet(S, 1300, H, col)
    mesh('stone', V, F, material('stone', rough=0.9, spec=0.25, attribute=True), C, smooth=True)
    shoot('rock', S, px, samples, 0.6, target=0x8f8372)


if __name__ == '__main__':
    px = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    samples = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    for n in sys.argv[1].split(','): globals()[n](px, samples)
