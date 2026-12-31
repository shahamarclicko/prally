#!/bin/sh
# Builds the browser version: web/dist/prally.html, one file that runs anywhere.
set -eu
cd "$(dirname "$0")/.."
mkdir -p web/dist
python3 shaders/build.py
"${BLOOD:-blood}" build prallyhost.main --emit cdylib --target wasm32-unknown-unknown -o web/dist/prally.wasm
python3 - <<'PY'
import base64, json, pathlib
root = pathlib.Path('.')
parts = {'prally.wasm': root / 'web/dist/prally.wasm', **{p.name: p for p in sorted((root / 'assets').iterdir()) if p.name != 'music.bin'}, **{p.name: p for p in sorted((root / 'web/music').glob('*.mp3'))}}
packed = 'const PARTS = ' + json.dumps({n: base64.b64encode(p.read_bytes()).decode() for n, p in parts.items()}) + '\n'
packed += """window.PRALLY = async name => {
  const s = atob(PARTS[name]), out = new Uint8Array(s.length)
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i)
  delete PARTS[name]
  return out
}"""
page = (root / 'web/index.html').read_text().replace('/*PARTS*/', packed)
(root / 'web/dist/prally.html').write_text(page)
print('web/dist/prally.html', len(page) // 1024, 'KB')
PY
