"""Makes ios/Prally/Shaders.metal from the shaders both other versions use, so all three paint from one source.
Run it after changing a shader: python3 ios/shaders.py
It needs two free tools from Khronos, glslang and spirv-cross (on a Mac: brew install glslang spirv-cross)."""
import os, pathlib, re, subprocess, sys, tempfile

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'shaders'))
import build

GLSLANG, CROSS = os.environ.get('GLSLANG', 'glslang'), os.environ.get('SPIRV_CROSS', 'spirv-cross')
# Fixed places, the same in every look. Prally.swift uses the same numbers.
TEXTURES = ['grass', 'meadow', 'dirt', 'rough', 'rock', 'props', 'cars', 'leaves', 'sprites', 'badge', 'waves', 'map', 'shade']
PASSED = ['v_place', 'v_normal', 'v_spot', 'v_mark', 'v_tint', 'v_more', 'v_ink']
LIGHT = 13


def prepare(text):
    text = text.replace('#version 300 es', '#version 310 es\n#define METAL', 1)
    text = re.sub(r'\buniform (highp )?(sampler\w+) (\w+);', lambda m: f'layout(binding = {TEXTURES.index(m[3])}) uniform {m[1] or ""}{m[2]} {m[3]};', text)
    text = re.sub(r'^(in|out) (\w+) (v_\w+);', lambda m: f'layout(location = {PASSED.index(m[3])}) {m[1]} {m[2]} {m[3]};', text, flags=re.M)
    text = text.replace('out vec4 colour;', 'layout(location = 0) out vec4 colour;')
    return text.replace('layout(std140) uniform Frame', f'layout(std140, binding = {LIGHT}) uniform Frame')


def convert(name, stage, text, folder):
    source, middle = folder / f'{name}.{stage}', folder / f'{name}.{stage}.spv'; source.write_text(prepare(text))
    done = subprocess.run([GLSLANG, '-V', '-S', stage, '-o', middle, source], capture_output=True, text=True)
    if done.returncode: sys.exit(done.stdout + done.stderr)
    entry = f'{name}_{stage}'
    # Metal counts depth from 0, not -1. The shadow picture has no colours, so its shaders must not write any.
    extra = ['--fixup-clipspace'] if stage == 'vert' else ['--msl-enable-frag-output-mask', '0'] if name.startswith('depth') else []
    out = subprocess.run([CROSS, middle, '--msl', '--msl-version', '20300', '--msl-ios', '--msl-decoration-binding', '--stage', stage, '--rename-entry-point', 'main', entry, stage, *extra], capture_output=True, text=True)
    if out.returncode: sys.exit(out.stderr)
    body = '\n'.join(l for l in out.stdout.split('\n') if not l.startswith(('#include', '#pragma', 'using namespace')))
    # Every look keeps its own copy of the shared pieces, under its own names.
    mine = set(re.findall(r'^struct (\w+)', body, re.M)) | set(re.findall(r'^\w[\w<>, ]* ((?!__)\w+)\([^;{\n]*\)\s*\n\{', body, re.M)) | set(re.findall(r'^constant [\w<>, ]+ (\w+)', body, re.M))
    for word in sorted(mine):
        if not word.startswith(entry): body = re.sub(rf'(?<![\w.]){word}\b', f'{word}_{entry}', body)
    return f'// {name}, {"where" if stage == "vert" else "what colour"}\n{body.strip()}\n\n'


def main():
    with tempfile.TemporaryDirectory() as t:
        out = ''.join(convert(name, stage, build.join(v if stage == 'vert' else f, vf if stage == 'vert' else ff, light and stage == 'frag'), pathlib.Path(t))
                      for name, v, f, vf, ff, light in build.LOOKS for stage in ('vert', 'frag'))
    (root / 'ios/Prally/Shaders.metal').write_text('''// Made by ios/shaders.py from the folder shaders. Change those files, not this one.
#pragma clang diagnostic ignored "-Wmissing-prototypes"
#include <metal_stdlib>
#include <simd/simd.h>
using namespace metal;

''' + out)
    print('ios/Prally/Shaders.metal', len(out) // 1024, 'KB')


main()
