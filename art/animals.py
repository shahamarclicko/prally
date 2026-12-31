"""Makes the animals small enough for a phone. The models in animals/ come from Sketchfab (see CREDITS.md). Each one is
simplified, laid out again on a square picture, and painted with the colours of the original. The eagle's own flying
animation is kept as a row of still models. The cows get simple joints instead: every corner knows which part of the body
it belongs to and what that part turns about, and shaders/thing.vert.glsl moves them.
Run it alone after changing something: python3 animals.py [name ...]"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage
from PIL import Image
from kit import OUT, HERE

DOTS = 512
# Name: file, triangles, which way it faces in the file (degrees clockwise from north), length in metres, where its neck
# begins and ends, where its front legs, its hind legs and its tail are (all in metres ahead of its middle).
COWS = {'cow_a': ('cow_black', 1900, None, 2.55, (.05, .53), (.14, .60), (-.96, -.46), -1.02), 'cow_b': ('cow_brown', 1800, 180, 2.50, (.23, .73), (.28, .70), (-.98, -.54), -1.00), 'cow_c': ('ox', 2000, 270, 2.60, (.42, .86), (.06, .47), (-1.13, -.68), -1.15)}
# Parts of a cow, in the order the shader knows them.
BODY, NECK, TAIL, FRONT_LEFT, FRONT_RIGHT, HIND_LEFT, HIND_RIGHT = range(7)
BEATS = 16


def only(o):
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'animals', name + '.glb'))
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.data.materials]: bpy.data.objects.remove(o)
    o = next(o for o in bpy.data.objects if o.type == 'MESH'); return o


def shine(o):
    """Replaces the material by one that simply glows with its own colours, which is what gets copied."""
    m = o.data.materials[0]; nt = m.node_tree; src = next(l.from_node for l in nt.links if l.to_socket.name == 'Base Color'); e = nt.nodes.new('ShaderNodeEmission'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(src.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])


def spread(low):
    """The eagle's layout: seen from above on the upper part of the picture and from below on the lower part, so there are only two pieces."""
    me = low.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); w = np.array(low.matrix_world); v = v.reshape(-1, 3) @ w[:3, :3].T; lo, hi = v[:, :2].min(0), v[:, :2].max(0); uv = me.uv_layers[0].data; k = .97 / (hi[0] - lo[0])
    # What faces up but lies hidden under the wings, such as the feet, goes with the lower piece.
    tree = BVHTree.FromPolygons(v.tolist(), [tuple(p.vertices) for p in me.polygons])
    for p in me.polygons:
        a = [v[i] for i in p.vertices]; up = np.cross(a[1] - a[0], a[2] - a[0])[2] > 0; mid = sum(a) / 3
        if up and tree.ray_cast(Vector(mid) + Vector((0, 0, .004 * (hi[0] - lo[0]))), Vector((0, 0, 1)))[0] is not None: up = False
        for l, q in zip(p.loop_indices, a): x = .015 + (q[0] - lo[0]) * k; y = (q[1] - lo[1]) * k; uv[l].uv = (x, 1 - .015 - ((hi[1] - lo[1]) * k - y)) if up else (x, .015 + y * (.97 - (hi[1] - lo[1]) * k) / ((hi[1] - lo[1]) * k) * .96)


def simpler(o, triangles, flat=False):
    """A copy with fewer triangles and a new layout."""
    low = o.copy(); low.data = o.data.copy(); low.name = 'low'; bpy.context.collection.objects.link(low); only(low)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5 * max(o.dimensions) + 1e-6); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
    arm = [m for m in low.modifiers if m.type == 'ARMATURE']; d = low.modifiers.new('fewer', 'DECIMATE'); d.ratio = triangles / len(low.data.polygons); d.use_collapse_triangulate = True
    if arm: bpy.ops.object.modifier_move_to_index(modifier='fewer', index=0)
    bpy.ops.object.modifier_apply(modifier='fewer')
    while len(low.data.uv_layers) > 0: low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name='new'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(80), island_margin=.010, area_weight=.6); bpy.ops.object.mode_set(mode='OBJECT')
    if flat: spread(low)
    for p in low.data.polygons: p.use_smooth = True
    return low


def paint(high, low, name, reach):
    """Copies the colours of `high` onto the new layout of `low`."""
    shine(high); m = bpy.data.materials.new('low'); m.use_nodes = True; im = bpy.data.images.new('low', DOTS * 2, DOTS * 2, alpha=True); im.generated_color = (0, 0, 0, 0); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t; low.data.materials.clear(); low.data.materials.append(m)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 8; s.view_settings.view_transform = 'Standard'
    for q in bpy.context.selected_objects: q.select_set(False)
    high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.5, margin=24, margin_type='EXTEND')
    a = np.array(im.pixels[:], np.float32).reshape(DOTS * 2, DOTS * 2, 4)[::-1]; bare = a[..., 3] < .5; a = a[..., :3]
    # The gaps between the pieces take the nearest colour, so nothing dark creeps in from a distance.
    if bare.any(): y, x = ndimage.distance_transform_edt(bare, return_distances=False, return_indices=True); a = a[y, x]
    Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).resize((DOTS, DOTS), Image.LANCZOS).save(f'{OUT}/sw_{name}.png')


def corners(o):
    """Places, normals, layout and triangles of an object as it stands now, sharing corners wherever possible."""
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); w = np.array(e.matrix_world)
    v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
    k = len(me.loops); vi = np.empty(k, int); me.loops.foreach_get('vertex_index', vi); uv = np.empty(k * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    f = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', f); e.to_mesh_clear(); return v, vi, uv, f.reshape(-1, 3)


def normals(v, tri):
    p = v[tri]; g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n = np.zeros_like(v)
    for k in range(3): np.add.at(n, tri[:, k], g)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def shared(vi, uv):
    """One number for each different pair of vertex and layout place."""
    key = np.concatenate([vi[:, None], np.round(uv * 8192).astype(int)], 1); _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); return first, back.reshape(-1)


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def joints(v, neck, front, hind, tail):
    """Which part each corner belongs to, how fully it follows it (0 to 1), and the point (y, z) that part turns about."""
    part = np.zeros(len(v), int); w = np.zeros(len(v)); root = np.zeros((len(v), 2)); y, z = v[:, 1], v[:, 2]
    n = ease((y - neck[0]) / (neck[1] - neck[0])) * ease((z - .72) / .34); at = (neck[0] + .16, 1.04); on = n > .02; part[on] = NECK; w[on] = n[on]; root[on] = at
    # The head goes down until the mouth is in the grass, however long the neck.
    head = on & (n > .9); lo, hi = .5, 1.38
    for _ in range(30):
        a = -(lo + hi) / 2; low = (at[1] + (y[head] - at[0]) * math.sin(a) + (z[head] - at[1]) * math.cos(a)).min() - .10; lo, hi = ((lo + hi) / 2, hi) if low > .05 else (lo, (lo + hi) / 2)
    w[on] *= lo / 1.7
    t = (y < tail) & (z < 1.70); top = z[t].max(); part[t] = TAIL; w[t] = ease((top - z[t]) / .55); root[t] = (y[t & (z > top - .1)].mean() if (t & (z > top - .1)).any() else tail, top)
    for (a, b), left, right, high in ((front, FRONT_LEFT, FRONT_RIGHT, .84), (hind, HIND_LEFT, HIND_RIGHT, .86)):
        leg = (y > a) & (y < b) & (z < high) & (part == 0); low = leg & (z < .36); c = np.sort(v[low, 0]); gap = np.diff(c); k = gap[len(c) // 6:-len(c) // 6].argmax() + len(c) // 6; mid = (c[k] + c[k + 1]) / 2
        for side, me in ((v[:, 0] <= mid, left), (v[:, 0] > mid, right)): q = leg & side; part[q] = me; w[q] = ease((high - z[q]) / .30); root[q] = (y[q & (z < .5)].mean(), high - .04)
    return part, w, root, lo


def cow(name):
    file, triangles, faces, long, neck, front, hind, tail = COWS[name]; high = load(file); low = simpler(high, triangles); paint(high, low, name, max(high.dimensions) * .009)
    v, vi, uv, f = corners(low); tri = vi[f]; v = v - np.append((v[:, :2].max(0) + v[:, :2].min(0)) / 2, v[:, 2].min())
    if faces is None:
        # This one stands askew: its spine is the longest way through the body between knee and shoulder.
        b = v[(v[:, 2] > v[:, 2].max() * .45) & (v[:, 2] < v[:, 2].max() * .80), :2]; b = b - b.mean(0); d = np.linalg.eigh(b.T @ b)[1][:, 1]; high_end = v[v[:, 2] > v[:, 2].max() * .9, :2].mean(0); d = d if d @ high_end > 0 else -d; faces = math.degrees(math.atan2(d[0], d[1]))
    a = math.radians(faces); c, s = math.cos(a), math.sin(a); v[:, :2] = np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c], 1); v[:, :2] -= (v[:, :2].max(0) + v[:, :2].min(0)) / 2; v *= long / np.ptp(v[:, 1])
    first, back = shared(vi, uv); t = np.stack([uv[first, 0], 1 - uv[first, 1]], 1); part, w, root, down = joints(v, neck, front, hind, tail)
    # Marks: what it turns about (y, z), then the part and how fully it follows. The game never sees them as colours.
    m = np.stack([(root[:, 0] + 1.5) / 3, root[:, 1] / 2, (part * 36 + np.round(w * 35)) / 255, np.ones(len(v))], 1)
    np.savez(f'{OUT}/animal_{name}.npz', v=v[vi[first]], n=normals(v, tri)[vi[first]], t=t, f=back[f], m=m[vi[first]]); print(name, len(first), 'corners', len(f), 'triangles', 'size', np.round(np.ptp(v, 0), 2), 'corners in each part', np.bincount(part, minlength=7).tolist(), 'head down', round(down, 2), flush=True)


def eagle():
    high = load('eagle'); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'; low = simpler(high, 1200, True); paint(high, low, 'eagle', max(high.dimensions) * .008); arm.data.pose_position = 'POSE'
    arm.animation_data_create(); act = bpy.data.actions['Fly']; arm.animation_data.action = act
    if hasattr(act, 'slots') and len(act.slots): arm.animation_data.action_slot = act.slots[0]
    all_ = []
    for k in range(BEATS):
        at = act.frame_range[0] + (act.frame_range[1] - act.frame_range[0]) * k / BEATS; bpy.context.scene.frame_set(int(at), subframe=at - int(at)); v, vi, uv, f = corners(low); all_.append(v)
    V = np.stack(all_); span = np.ptp(V[:, :, 0], 1).max(); mid = V.mean((0, 1)); V = (V - mid) * 2.2 / span; first, back = shared(vi, uv); tri = vi[f]
    np.savez(f'{OUT}/animal_eagle.npz', v=V[:, vi[first]], n=np.stack([normals(p, tri)[vi[first]] for p in V]), t=np.stack([uv[first, 0], 1 - uv[first, 1]], 1), f=back[f]); print('eagle', len(first), 'corners', len(f), 'triangles, wings from', np.round([np.ptp(p[:, 0]) for p in V], 2), 'tips at', np.round([p[np.abs(p[:, 0]) > np.abs(p[:, 0]).max() * .9, 2].mean() for p in V], 2), flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or [*COWS, 'eagle']: eagle() if n == 'eagle' else cow(n)
