"""Shared tools for making Prally's art with Blender's Python module (pip install bpy).
Everything in assets/ is made by the scripts in this folder; nothing comes from anywhere else."""
import math, os, sys, time
import numpy as np
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('PRALLY_ART', os.path.join(HERE, 'out'))
os.makedirs(OUT, exist_ok=True)

# The sun of the game: from the north-west, a little past midday. Light travels along SUN.
SUN_FROM = np.array([-0.55, 0.45, 0.80]); SUN_FROM = SUN_FROM / np.linalg.norm(SUN_FROM)


def fresh(samples=48, size=(1024, 1024), film_clear=False, seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 3
    s.cycles.transparent_max_bounces = 16
    s.cycles.seed = seed
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = 100
    s.render.film_transparent = film_clear
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if film_clear else 'RGB'
    s.render.image_settings.color_depth = '16'
    s.render.use_persistent_data = False
    return s


def sky(strength=0.9, colour=(0.62, 0.76, 1.0)):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    w.use_nodes = True
    n = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    n.inputs[0].default_value = (*colour, 1); n.inputs[1].default_value = strength
    out = next((x for x in w.node_tree.nodes if x.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(n.outputs[0], out.inputs[0])


def sun(strength=3.0, angle=3.0, frm=SUN_FROM, colour=(1.0, 0.93, 0.80)):
    from mathutils import Vector
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = strength; d.angle = math.radians(angle); d.color = colour
    o = bpy.data.objects.new('sun', d); bpy.context.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(tuple(float(v) for v in frm)).to_track_quat('Z', 'Y')
    return o


def camera_top(width, height=None, x=0, y=0, z=30):
    d = bpy.data.cameras.new('c'); d.type = 'ORTHO'
    s = bpy.context.scene
    d.ortho_scale = max(width, height or width)
    d.clip_end = 200
    o = bpy.data.objects.new('c', d); bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    s.camera = o
    return o


def camera_at(eye, look, fov=35, ortho=None):
    from mathutils import Vector
    d = bpy.data.cameras.new('c'); d.angle = math.radians(fov); d.clip_end = 500
    if ortho: d.type = 'ORTHO'; d.ortho_scale = ortho
    o = bpy.data.objects.new('c', d); bpy.context.collection.objects.link(o)
    o.location = eye
    v = Vector(eye) - Vector(look)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = v.to_track_quat('Z', 'Y')
    bpy.context.scene.camera = o
    return o


def mesh(name, verts, faces, material=None, colours=None, smooth=False, uvs=None):
    """verts N x 3, faces M x 3 or M x 4, colours N x 3 (linear)."""
    verts = np.asarray(verts, np.float32); faces = np.asarray(faces, np.int32)
    m = bpy.data.meshes.new(name)
    k = faces.shape[1]
    m.vertices.add(len(verts)); m.vertices.foreach_set('co', verts.ravel())
    m.loops.add(faces.size); m.loops.foreach_set('vertex_index', faces.ravel())
    m.polygons.add(len(faces))
    m.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype=np.int32))
    if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    if colours is not None:
        a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        c = np.ones((len(verts), 4), np.float32); c[:, :3] = colours
        a.data.foreach_set('color', c.ravel())
    if uvs is not None:
        l = m.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.asarray(uvs, np.float32).ravel())
    m.update(calc_edges=True)
    if material: m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    return o


def material(name, colour=(0.5, 0.5, 0.5), rough=0.8, spec=0.3, attribute=False, translucent=0.0, image=None, bump=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; b = t.nodes.get('Principled BSDF')
    if b is None:
        b = t.nodes.new('ShaderNodeBsdfPrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0])
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    src = None
    if attribute:
        a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; src = a.outputs['Color']
        t.links.new(src, b.inputs['Base Color'])
    if translucent > 0:
        tr = t.nodes.new('ShaderNodeBsdfTranslucent'); mix = t.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = translucent
        if src: t.links.new(src, tr.inputs[0])
        else: tr.inputs[0].default_value = (*colour, 1)
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        t.links.new(b.outputs[0], mix.inputs[1]); t.links.new(tr.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs[0])
    return m


def render(path):
    t = time.time()
    s = bpy.context.scene
    s.render.filepath = path
    so = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(so, 1); os.close(so); os.close(null)
    print(f'{os.path.basename(path)}: {time.time() - t:.0f} s', flush=True)


def lin(hexa):
    """0xRRGGBB to linear light."""
    c = np.array([(hexa >> 16) & 255, (hexa >> 8) & 255, hexa & 255]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def tile_noise(n, beta=2.0, seed=0, low=1, high=None):
    """A square of smooth random hills that repeats without a seam, from 0 to 1. Bigger beta is smoother."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    k = np.hypot(*np.meshgrid(f, f)); k[0, 0] = 1
    a = k ** (-beta / 2 * 1.0 - 0.0)
    a[k < low] = 0
    if high: a[k > high] = 0
    a[0, 0] = 0
    z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * a).real
    z -= z.min(); z /= z.max()
    return z.astype(np.float32)


def at(img, x, y, size):
    """Smooth lookup in a repeating square image; x and y in metres, the square is `size` metres."""
    n = img.shape[0]
    u = (np.asarray(x) / size % 1.0) * n; v = (np.asarray(y) / size % 1.0) * n
    i = np.floor(u).astype(int); j = np.floor(v).astype(int); fu = u - i; fv = v - j
    i0 = i % n; i1 = (i + 1) % n; j0 = j % n; j1 = (j + 1) % n
    return (img[j0, i0] * (1 - fu) + img[j0, i1] * fu) * (1 - fv) + (img[j1, i0] * (1 - fu) + img[j1, i1] * fu) * fv


def repeat_edges(x, y, size, margin):
    """Copies things near one edge of a square tile to the other side, so the picture repeats without a seam."""
    xs, ys, ids = [], [], []
    n = np.arange(len(x))
    for dx in (-size, 0, size):
        for dy in (-size, 0, size):
            X = x + dx; Y = y + dy
            k = (X > -size / 2 - margin) & (X < size / 2 + margin) & (Y > -size / 2 - margin) & (Y < size / 2 + margin)
            xs.append(X[k]); ys.append(Y[k]); ids.append(n[k])
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ids)
