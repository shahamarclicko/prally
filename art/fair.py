"""Makes the tall moving things small enough for a phone: a Ferris wheel, windmills, wind pumps and a dancing tube man.
The models in fair/ come from Sketchfab (see CREDITS.md). What turns becomes a part of its own, with its axle along x and
through the origin, so the game only has to spin it. Run it alone after changing something: python3 fair.py [name ...]"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from kit import OUT, HERE
from shape import Mesh, sky_seen, align
import animals

WHITE, RED, GREY, YELLOW, DARK = 4, 0, 11, 1, 7


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'fair', name + '.glb')); bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]


def pieces(o):
    """An object as it stands: places, triangles, and for each triangle corner its place in the original picture."""
    v, vi, uv, f = animals.corners(o); return v, vi[f], uv[f]


def fewer(o, triangles):
    """The same object with fewer triangles, keeping its picture layout."""
    low = o.copy(); low.data = o.data.copy(); bpy.context.collection.objects.link(low); animals.only(low); n = sum(len(p.vertices) - 2 for p in low.data.polygons)
    if n > triangles: d = low.modifiers.new('fewer', 'DECIMATE'); d.ratio = triangles / n; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='fewer')
    return low


def colours(name):
    im = next(i for i in bpy.data.images if i.name == name); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., :3]; return lambda uv: a[np.clip((uv[..., 1] % 1) * h, 0, h - 1).astype(int), np.clip((uv[..., 0] % 1) * w, 0, w - 1).astype(int)]


def hard(v, tri, region, marks=(0, 0, 0, 1)):
    """Triangles with one colour each. `region` is one place on the sheet, or one for each triangle."""
    m = Mesh(); R = [region] * len(tri) if isinstance(region, tuple) else region; t = np.repeat(np.array([[(r[0] + r[2]) / 2, (r[1] + r[3]) / 2] for r in R]), 3, 0); k = np.asarray(marks, float); k = np.repeat(k, 3, 0) if k.ndim == 2 else k
    p = v[tri]; g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); good = np.linalg.norm(g, axis=1) > 1e-9; n = g / np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]; keep = np.repeat(good, 3)
    return m.add(p.reshape(-1, 3)[keep], np.arange(keep.sum()).reshape(-1, 3), np.repeat(n, 3, 0)[keep], t[keep], k[keep] if k.ndim == 2 else k)


def save(name, m):
    np.savez(f'{OUT}/fair_{name}.npz', v=m.v, n=m.n, t=m.t, m=m.m, f=m.f); print(name, len(m.f), 'triangles, from', m.v.min(0).round(2), 'to', m.v.max(0).round(2), flush=True)


def wheel():
    """Legs and drum, the turning wheel, and one cabin that hangs from it twelve times."""
    from swatches import chip
    k = .312; hub = np.array([.3, 0, 44.4]); foot = 24.7; M = load('wheel'); paint = {m.name: colours(next(n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links))) for m in bpy.data.materials if m.name in ('lambert1', 'UnUsed')}
    chips = {'red': (.62, .01, .01), 'yellow': (.55, .5, .0), 'blue': (.0, .14, .35), 'white': (.62, .64, .66), 'grey': (.2, .2, .2)}; names = list(chips); C = np.array([chips[n] for n in names]) ** (1 / 2.2)

    def paints(o, v, tri, uv, tinted):
        c = paint[o.data.materials[0].name](uv.mean(1)); near = np.linalg.norm(c[:, None] - C[None], axis=2).argmin(1); reg = []; marks = []
        for q in near:
            n = names[q]
            if n in ('red', 'yellow', 'blue') and tinted: reg.append(chip(WHITE)); marks.append((1, .5, 0, 1))
            else: reg.append(chip({'red': RED, 'yellow': YELLOW, 'blue': 3, 'white': WHITE, 'grey': 15}[n])); marks.append((0, .4, 0, 1))
        return hard(v, tri, reg, np.array(marks))
    frame, rotor, cabin = Mesh(), Mesh(), None
    for o in M:
        n = o.name
        if n.startswith('pCube151'): continue
        if n.startswith('Seat'):
            if cabin is not None or not n.startswith('Seat13'): continue
            v, tri, uv = pieces(fewer(o, 150)); c = paints(o, v, tri, uv, True); top = c.v[:, 2].max(); c.v = (c.v - [hub[0], (c.v[:, 1].max() + c.v[:, 1].min()) / 2, top]) * k; cabin = c; continue
        v, tri, uv = pieces(o); q = paints(o, v, tri, uv, False)
        if n.startswith('pCylinder97'): q.v = (q.v - [hub[0], 0, foot]) * k; frame.join(q)
        else: q.v = (q.v - hub) * k; rotor.join(q)
    save('wheel_frame', sky_seen(align(frame), rays=36, far=2, low=.35)); save('wheel_rotor', rotor); save('wheel_cabin', sky_seen(align(cabin), floor=False, rays=30, far=1, low=.4)); print('hub at', round((hub[2] - foot) * k, 3))


def mill():
    k = 8.4 / 1664; M = {o.name: o for o in load('windmill')}; hub = np.array([3., -540., 1323.]); turn = lambda v: np.stack([-v[:, 1], v[:, 0], v[:, 2]], 1); R = (0., 0., 1., 1.)
    im = next(i for i in bpy.data.images if i.name == 'Image_0'); im.filepath_raw = f'{OUT}/fair_mill.png'; im.file_format = 'PNG'; im.save()
    for name, part, many in (('Cylinder011_Windmill_0', 'mill_tower', 760), ('Object_7', 'mill_sails', 760)):
        v, vi, uv, f = animals.corners(fewer(M[name], many)); tri = vi[f]; v = turn(v - (hub if part == 'mill_sails' else [0, 0, v[:, 2].min()])) * k; n = animals.normals(v, tri); p = v[tri]; g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); g /= np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]
        # Edges stay hard where faces meet at an angle, and round things stay round.
        nn = n[tri]; sharp = (nn * g[:, None]).sum(2) < .80; nn = np.where(sharp[..., None], g[:, None], nn); m = Mesh().add(p.reshape(-1, 3), np.arange(len(tri) * 3).reshape(-1, 3), nn.reshape(-1, 3), np.stack([uv[f][..., 0], 1 - uv[f][..., 1]], -1).reshape(-1, 2) % 1.0, (0, .05, 0, 1)); save(part, sky_seen(m, floor=part == 'mill_tower', rays=36, far=2, low=.4) if part == 'mill_tower' else m)
    print('hub at', (turn(hub[None])[0] * k).round(3))


def pump():
    """Tower, head with its tail, and the fan. Painted like new ones are: bare metal, white blades with red tips, a red tail."""
    from swatches import chip, REGION
    k = .0092; big = 1.25; hub = np.array([0., -83., 861.]); turn = lambda v: np.stack([-v[:, 1], v[:, 0], v[:, 2]], 1); fan, head, tower = Mesh(), Mesh(), Mesh(); steel = REGION['steel']
    for o in load('pump'):
        v, tri, uv = pieces(o); lo, hi = v.min(0), v.max(0); t = len(tri)
        if o.name.startswith('leiter'): continue
        spins = hi[1] < -60 and np.ptp(v[:, 0]) > 20 and abs((lo[2] + hi[2]) / 2 - hub[2]) < 60 and np.ptp(v[:, 2]) > 20
        if spins:
            v, tri, uv = pieces(fewer(o, 420 if 'schaufeln_low' in o.name or t > 1500 else 90)); r = np.hypot(v[tri].mean(1)[:, 0] - hub[0], v[tri].mean(1)[:, 2] - hub[2]); blade = np.ptp(v[:, 0]) > 250; q = hard(turn(v - hub) * k * big, tri, [chip(RED) if blade and x > 150 else chip(WHITE) if blade else chip(GREY) for x in r], (0, .4, 0, 1)); fan.join(q); fan.join(Mesh().add(q.v, q.f[:, ::-1], -q.n, q.t, q.m)) if blade else None
        else:
            v, tri, uv = pieces(fewer(o, max(24, min(t, int(t * .35)))))
            if lo[2] > 745: far = v[tri].mean(1)[:, 1] > 110; head.join(hard(turn(v - hub) * k * big, tri, [chip(RED) if b else chip(GREY) for b in far], (0, .4, 0, 1)))
            else: tower.join(hard(turn(v) * k, tri, chip(GREY), (0, .3, 0, 1)))
    save('pump_tower', tower); save('pump_head', head); save('pump_fan', fan); print('hub at', (turn(hub[None])[0] * k).round(3))


def tube():
    """The tube man as a straight tube of even rings, so it bends well. The game makes it dance."""
    M = load('tube'); high = max(M, key=lambda o: len(o.data.polygons)); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    v, vi, uv, f = animals.corners(high); tri = vi[f]; tree = BVHTree.FromPolygons(v.tolist(), tri.tolist()); base, front = 6.53, .28; k = 5.7 / 2.79
    # In the file it lies on its back: y runs up its body, z out of its chest.
    def ring(c, u, w, sides, limit):
        out = []
        for a in np.arange(sides) * 2 * math.pi / sides:
            d = u * math.cos(a) + w * math.sin(a); h = tree.ray_cast(Vector(c), Vector(d), 1.0); out.append(h[3] if h[0] is not None else limit)
        r = np.array(out); return np.minimum(r, np.median(r) * 1.12)
    P, T, F, H, A = [], [], [], [], []; X, Y, Z = np.eye(3)

    def pipe(centres, axis_u, axis_w, sides, box, height, along, limit):
        start = len(P); n = len(centres)
        for i, c in enumerate(centres):
            u, w = (axis_u[i], axis_w[i]) if isinstance(axis_u, list) else (axis_u, axis_w); r = ring(c, u, w, sides, limit)
            for s in range(sides + 1): a = s * 2 * math.pi / sides; P.append(c + (u * math.cos(a) + w * math.sin(a)) * r[s % sides]); T.append((box[0] + (box[2] - box[0]) * s / sides, box[1] + (box[3] - box[1]) * i / (n - 1))); H.append(height[i]); A.append(along[i])
        for i in range(n - 1):
            for s in range(sides): a = start + i * (sides + 1) + s; F.append((a, a + 1, a + sides + 2)); F.append((a, a + sides + 2, a + sides + 1))
    hs = np.concatenate([[.02, .11, .135], np.linspace(.17, 2.52, 17), [2.60]]); mids = []
    for h in hs:
        s = v[np.abs(v[:, 1] - base - h) < .035]; s = s[np.abs(s[:, 0]) < .42]; mids.append(np.array([np.median([s[:, 0].min(), s[:, 0].max()]) if h < 1.5 or h > 2.2 else 0.0, base + h, (s[:, 2].min() + s[:, 2].max()) / 2]))
    for q in range(3, len(mids) - 1): mids[q][0] = np.clip(mids[q][0], -.12, .12)
    pipe(mids, -Z, X, 12, (.02, .98, .78, .02), hs, [0] * len(hs), .33)
    for side, joints in ((-1, [(-.20, 8.33), (-.36, 8.42), (-.52, 8.50), (-.68, 8.58), (-.82, 8.68), (-.93, 8.78)]), (1, [(.20, 8.33), (.36, 8.43), (.52, 8.53), (.68, 8.62), (.82, 8.72), (.92, 8.80)])):
        J = np.array([[x, y, front] for x, y in joints])
        for q in J:
            s = v[(np.abs(v[:, 0] - q[0]) < .03) & (np.abs(v[:, 1] - q[1]) < .22)]
            if len(s): q[1] = (s[:, 1].min() + s[:, 1].max()) / 2; q[2] = (s[:, 2].min() + s[:, 2].max()) / 2
        d = np.gradient(J, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; w = [np.cross(q, Z) / np.linalg.norm(np.cross(q, Z)) for q in d]; pipe(list(J), [Z] * len(J), w, 6, (.81, .02, .89, .98) if side < 0 else (.91, .02, .99, .98), [2.0] * len(J), [side * (i + 1) / len(J) for i in range(len(J))], .09)
    P, T, F = np.array(P), np.array(T), np.array(F); me = bpy.data.meshes.new('low'); me.from_pydata(P.tolist(), [], F.tolist()); l = me.uv_layers.new(name='new'); [setattr(l.data[i], 'uv', T[e.vertex_index]) for i, e in enumerate(me.loops)]; low = bpy.data.objects.new('low', me); bpy.context.collection.objects.link(low)
    animals.paint(high, low, 'tube', .05); im = np.asarray(Image.open(f'{OUT}/sw_tube.png').convert('RGB'), np.float32) / 255; g = im.max(2); g = np.where(g > .45, .80 + .20 * np.clip(g / .95, 0, 1), g * .5); Image.fromarray((np.repeat(g[..., None], 3, 2) * 255).astype(np.uint8)).save(f'{OUT}/sw_tube.png')
    # Stand it up, straighten its back, and give each corner its height along the body or its place along an arm.
    H, A = np.array(H), np.array(A); q = np.zeros_like(P); mid = np.array(mids); body = A == 0
    q[body] = np.stack([P[body, 0] - np.interp(H[body], hs, mid[:, 0]), P[body, 2] - np.interp(H[body], hs, mid[:, 2]), H[body]], 1); q[~body] = np.stack([P[~body, 0], P[~body, 2] - front, P[~body, 1] - base], 1); q *= k
    m = Mesh(); n = animals.normals(q, F)
    for a in range(0, body.sum(), 13): n[a] = n[a + 12] = (n[a] + n[a + 12]) / 2
    if (n[body][:, :2] * q[body][:, :2]).sum() < 0: F = F[:, ::-1]; n = -n
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; m.add(q, F, n, np.stack([T[:, 0], 1 - T[:, 1]], 1), np.stack([np.where(H * k < .30, 0, 1), np.full(len(q), .35), np.where(body, .5, .5 + A * .5), np.ones(len(q))], 1))
    # A few strands of hair, cut out of the original.
    c = v[tri].mean(1); hair = (c[:, 1] - base > 2.555); me = bpy.data.meshes.new('hair'); used, back = np.unique(tri[hair], return_inverse=True); me.from_pydata(v[used].tolist(), [], back.reshape(-1, 3).tolist()); o = bpy.data.objects.new('hair', me); bpy.context.collection.objects.link(o); animals.only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-4); bpy.ops.object.mode_set(mode='OBJECT'); d = o.modifiers.new('fewer', 'DECIMATE'); d.ratio = 110 / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='fewer')
    hv = np.array([p.co[:] for p in o.data.vertices]); hf = np.array([(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in o.data.polygons for i in range(1, len(p.vertices) - 1)]); hv = np.stack([hv[:, 0] - mid[-2][0], hv[:, 2] - mid[-2][2], hv[:, 1] - base], 1) * k; hn = animals.normals(hv, hf); hn = -hn if (hn * (hv - hv.mean(0))).sum() < 0 else hn; m.add(hv, hf, hn, np.tile([[.40, .985]], (len(hv), 1)), (0, .1, .5, 1)); m = align(m); save('tube', m)


if __name__ == '__main__':
    for n in sys.argv[1:] or ['wheel', 'mill', 'pump', 'tube']: globals()[n]()
