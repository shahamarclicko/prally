"""Joins the shader pieces into assets/looks.txt: for each look a name, a vertex part and a fragment part.
The order is the one in game/stage.blood."""
import pathlib, re

here = pathlib.Path(__file__).resolve().parent
read = lambda n: (here / f'{n}.glsl').read_text()
LOOKS = [
    ('depth', 'thing.vert', 'depth.frag', 'SHADOW LIVES', '', False), ('depthleaf', 'thing.vert', 'depth.frag', 'SHADOW SWAYS', 'CUT', False), ('ground', 'ground.vert', 'ground.frag', '', '', True),
    ('props', 'thing.vert', 'props.frag', 'SWAYS LIVES', '', True), ('rock', 'thing.vert', 'rock.frag', '', '', True), ('car', 'thing.vert', 'car.frag', '', '', True), ('leaf', 'thing.vert', 'leaf.frag', 'SWAYS', '', True),
    ('water', 'ground.vert', 'water.frag', '', '', True), ('sprite', 'loose.vert', 'sprite.frag', '', '', False), ('glass', 'loose.vert', 'glass.frag', 'GLASS', '', False),
]


def join(body, flags, light):
    head, rest = read('common').split('\n', 1)
    return head + '\n' + ''.join(f'#define {f}\n' for f in flags.split()) + rest + (read('light') if light else '') + read(body)


def check(name, text):
    """Some phones draw nonsense when the edges of a smoothstep are the wrong way round."""
    for m in re.finditer(r'smoothstep\((-?[\d.]+), (-?[\d.]+),', text):
        if float(m[1]) >= float(m[2]): raise SystemExit(f'shaders/{name}.glsl: write {m[0]} ..) the other way round')


def main():
    for f in sorted(here.glob('*.glsl')): check(f.stem, f.read_text())
    out = ''
    for name, v, f, vf, ff, light in LOOKS: out += f'=== {name} vert\n{join(v, vf, False)}=== {name} frag\n{join(f, ff, light)}'
    (here.parent / 'assets').mkdir(exist_ok=True); (here.parent / 'assets/looks.txt').write_text(out); print('assets/looks.txt', len(out) // 1024, 'KB')


if __name__ == '__main__': main()
