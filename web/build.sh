#!/bin/sh
# Builds the browser version twice: web/dist/prally.html, one file that runs anywhere, and web/dist/site, the same game as
# separate files for a web server. There the page shows how far it has loaded, and browsers keep what has not changed.
set -eu
cd "$(dirname "$0")/.."
mkdir -p web/dist
python3 shaders/build.py
"${BLOOD:-blood}" build prallyhost.main --emit cdylib --target wasm32-unknown-unknown -o web/dist/prally.wasm
python3 - <<'PY'
import base64, hashlib, json, pathlib, shutil
root = pathlib.Path('.')
parts = {'prally.wasm': root / 'web/dist/prally.wasm', **{p.name: p for p in sorted((root / 'assets').iterdir()) if p.name != 'music.bin'}, **{p.name: p for p in sorted((root / 'web/music').glob('*.mp3'))}}
page = (root / 'web/index.html').read_text()

packed = 'const PARTS = ' + json.dumps({n: base64.b64encode(p.read_bytes()).decode() for n, p in parts.items()}) + '\n'
packed += """window.PRALLY = async name => {
  const s = atob(PARTS[name]), out = new Uint8Array(s.length)
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i)
  delete PARTS[name]
  return out
}"""
one = page.replace('<!--SITE-->\n', '').replace('/*PARTS*/', packed)
(root / 'web/dist/prally.html').write_text(one)
print('web/dist/prally.html', len(one) // 1024, 'KB')

site, extra = root / 'web/dist/site', root / 'web/site'
shutil.rmtree(site, ignore_errors=True)
site.mkdir()
# The mark after each name changes with its contents, so nobody mixes old and new files.
marks = {n: hashlib.sha256(p.read_bytes()).hexdigest()[:8] for n, p in parts.items()}
loose = 'const MARKS = ' + json.dumps(marks) + """
window.PRALLY = async name => {
  const r = await fetch(name + '?' + MARKS[name])
  if (!r.ok) throw new Error('missing ' + name)
  return new Uint8Array(await r.arrayBuffer())
}"""
(site / 'index.html').write_text(page.replace('<!--SITE-->\n', (extra / 'head.html').read_text()).replace('/*PARTS*/', loose))
for name, p in {**parts, 'app.webmanifest': extra / 'app.webmanifest', 'cover.jpg': extra / 'cover.jpg', 'icon.png': root / 'ios/Prally/Assets.xcassets/AppIcon.appiconset/icon.png'}.items(): shutil.copyfile(p, site / name)
print('web/dist/site', sum(p.stat().st_size for p in site.iterdir()) // 1024, 'KB in', len(list(site.iterdir())), 'files')
PY
