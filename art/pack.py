"""Writes the models to assets/models.bin and their table to game/models.blood."""
import os, sys
import numpy as np
from kit import OUT, HERE
import props

LOOK = {'props': 3, 'rock': 4, 'car': 5, 'leaf': 6, 'water': 7}


def main():
    V, F, table = [], [], []; base = 0; first = 0
    for name, look, shade, m in props.everything():
        q = np.zeros(len(m.v), np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('t', '<u2', 2), ('m', 'u1', 4)]))
        q['p'] = m.v; q['n'][:, :3] = np.round(np.clip(m.n, -1, 1) * 127); q['t'] = np.round(np.clip(m.t, 0, 1) * 65535); q['m'] = np.round(np.clip(m.m, 0, 1) * 255)
        V.append(q); F.append((m.f + base).astype('<u4').ravel()); r = float(np.linalg.norm(m.v[:, :2], axis=1).max()); h = float(m.v[:, 2].max())
        table.append((name, first, m.f.size, LOOK[look], shade, r, h)); base += len(m.v); first += m.f.size
        print(f'{name:14s} {len(m.v):6d} corners {len(m.f):6d} triangles  {r:5.1f} wide {h:5.1f} high', flush=True)
    v = np.concatenate(V); f = np.concatenate(F)
    out = os.path.join(HERE, '..', 'assets', 'models.bin')
    with open(out, 'wb') as o: o.write(np.array([len(v), len(f)], '<u4').tobytes()); o.write(v.tobytes()); o.write(f.tobytes())
    b = '/// Made by art/pack.py from the models in art/props.py. Do not edit.\nnamespace prally\n\n' + f'pub const MESH_COUNT: u64 = {len(table)}\n\n/// First index, how many, how to paint it, and whether it casts a shadow.\npub const MESHES: [(u32, u32, u32, bool); {len(table)}] = [\n'
    b += ''.join(f'    ({a}, {c}, {k}, {"true" if s else "false"}),\n' for _, a, c, k, s, _, _ in table) + ']\n\n'
    b += f'/// How far each reaches from its middle and how high it is, in metres.\npub const MESH_SIZE: [(f32, f32); {len(table)}] = [\n' + ''.join(f'    ({r:.2f}, {h:.2f}),\n' for *_, r, h in table) + ']\n\n' + ''.join(f'pub const M_{n.upper()}: u64 = {i}\n' for i, (n, *_) in enumerate(table))
    open(os.path.join(HERE, '..', 'game', 'models.blood'), 'w').write(b)
    print('models.bin', os.path.getsize(out) // 1024, 'KB', len(v), 'corners', len(f) // 3, 'triangles')


main()
