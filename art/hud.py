"""The sheet for everything on the glass: the name, icons, button faces, and two typefaces stored as distances to their edges,
which stay sharp at any size. Also writes game/type.blood, the measurements of every letter."""
import asyncio, base64, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt
from kit import OUT, HERE

F = os.environ.get('PRALLY_FONTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts'))
W, H = 2048, 1024
BIG, SMALL = f'{F}/ofl_kanit_Kanit-BlackItalic.ttf', f'{F}/ofl_barlowcondensed_BarlowCondensed-ExtraBoldItalic.ttf'
CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!:./+-?,\'%'
# Name: place in pixels (x, y, wide, high).
ART = {'name': (0, 0, 1024, 420), 'plate': (0, 424, 224, 224), 'plate_on': (228, 424, 224, 224), 'pill': (456, 424, 336, 112), 'shield': (456, 540, 108, 108)}
ICONS = ['left', 'right', 'brake', 'rocket', 'mine', 'turbo', 'pause', 'armour', 'camera', 'cup', 'clock', 'again', 'music', 'sound']
for i, n in enumerate(ICONS): ART[n] = (i % 7 * 132 + 2, 656 + i // 7 * 132 + 2, 128, 128)

ICON = {
    'left': '<path d="M78 22L30 64 78 106V80H102V48H78Z"/>', 'right': '<path d="M50 22L98 64 50 106V80H26V48H50Z"/>',
    'brake': '<path d="M64 88L24 42H46V20H82V42H104Z"/><rect x="24" y="96" width="80" height="13" rx="3"/>',
    'rocket': '<path fill-rule="evenodd" d="M64 6C81 22 86 44 86 64V80L102 98V114L80 104H48L26 114V98L42 80V64C42 44 47 22 64 6ZM64 42a11 11 0 1 0 .01 0Z"/><path d="M53 108H75L64 126Z"/>',
    'mine': '<path fill-rule="evenodd" d="M64 32a32 32 0 1 1-.01 0ZM64 51a13 13 0 1 0 .01 0Z"/><g stroke="#fff" stroke-width="12" stroke-linecap="round"><path d="M64 10V28M64 100V118M10 64H28M100 64H118M26 26L38 38M90 90L102 102M102 26L90 38M38 90L26 102"/></g>',
    'turbo': '<path d="M78 4L22 74H58L46 124 108 48H70Z"/>', 'pause': '<rect x="34" y="26" width="22" height="76" rx="5"/><rect x="72" y="26" width="22" height="76" rx="5"/>',
    'armour': '<path fill-rule="evenodd" d="M64 8L110 24V62C110 92 88 112 64 122 40 112 18 92 18 62V24ZM56 40V56H40V72H56V88H72V72H88V56H72V40Z"/>',
    'camera': '<path fill-rule="evenodd" d="M12 38H40L50 24H78L88 38H116V104H12ZM64 48a22 22 0 1 0 .01 0ZM64 59a11 11 0 1 1-.01 0Z"/>',
    'cup': '<path fill-rule="evenodd" d="M34 14H94V24H116C116 50 104 64 88 66 84 76 78 82 71 84V98H90V114H38V98H57V84C50 82 44 76 40 66 24 64 12 50 12 24H34ZM34 36H25C27 46 30 51 35 53ZM94 36V53C98 51 101 46 103 36Z"/>',
    'clock': '<path fill-rule="evenodd" d="M52 4H76V16H70V24A48 48 0 1 1 58 24V16H52ZM64 40a32 32 0 1 0 .01 0Z"/><path d="M59 46H69V72H59Z"/>',
    'again': '<path d="M64 18A46 46 0 1 0 110 64H92A28 28 0 1 1 64 36V52L98 27 64 2Z"/>',
    'music': '<path d="M44 26L108 12V86A19 15 0 1 1 95 72V42L57 50V102A19 15 0 1 1 44 88Z"/>',
    'sound': '<path d="M12 46H36L66 20V108L36 82H12Z"/><path d="M80 45A27 27 0 0 1 80 83M93 29A48 48 0 0 1 93 99" fill="none" stroke="#fff" stroke-width="11" stroke-linecap="round"/>',
}


async def paint():
    from playwright.async_api import async_playwright
    k = base64.b64encode(open(BIG, 'rb').read()).decode(); at = lambda n: 'position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx' % ART[n]
    word = lambda fill, extra='', dx=0, dy=0: f'<text x="{506 + dx}" y="{276 + dy}" font-size="236" letter-spacing="-2" text-anchor="middle" fill="{fill}" {extra}>PRALLY</text>'
    deep = ''.join(word('#7a1a10' if i > 8 else '#a62a16', dx=0, dy=i) for i in range(17, 0, -1))
    blobs = np.random.default_rng(5); mud = ''
    for _ in range(90):
        a, q = blobs.uniform(0, 6.28), blobs.uniform(.80, 1.12); mud += f'<circle cx="{512 + np.cos(a) * 455 * q:.0f}" cy="{222 + np.sin(a) * 150 * q:.0f}" r="{blobs.uniform(2, 13) * (1.35 - q * .6):.1f}"/>'
    name = f'''<svg style="{at('name')}" viewBox="0 0 1024 420"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3b8"/><stop offset=".34" stop-color="#ffc91f"/><stop offset=".60" stop-color="#ff9a12"/><stop offset="1" stop-color="#f05a14"/></linearGradient>
    <linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="c"><rect x="0" y="60" width="1024" height="128"/></clipPath>
    <filter id="r" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".022" numOctaves="4" seed="8"/><feDisplacementMap in="SourceGraphic" scale="46" xChannelSelector="R" yChannelSelector="G"/></filter></defs>
    <g filter="url(#r)" fill="#3a2114"><path d="M58 250C40 170 130 96 260 84 420 60 620 62 780 82 930 92 1000 160 972 240 990 330 860 372 700 366 520 384 330 380 220 366 110 372 40 330 58 250Z"/>{mud}</g><g filter="url(#r)" fill="#5a3520" transform="translate(0 -9)" opacity=".85"><path d="M86 240C76 170 160 112 280 100 440 78 610 78 770 100 900 108 960 160 940 232 950 304 840 344 690 340 520 356 350 352 240 338 140 342 76 304 86 240Z"/></g>
    <g style="font-family:K" transform="skewY(-3) translate(0 24)">{word('#1a0c06', 'stroke="#1a0c06" stroke-width="40" stroke-linejoin="round"', dy=12)}{word('#fff6e0', 'stroke="#fff6e0" stroke-width="18" stroke-linejoin="round"', dy=0)}{word('#2a120a', 'stroke="#2a120a" stroke-width="10" stroke-linejoin="round"', dy=10)}{deep}{word('url(#g)')}<g clip-path="url(#c)">{word('url(#h)', 'opacity=".55"')}</g></g></svg>'''
    plate = lambda n, on: f'''<svg style="{at(n)}" viewBox="0 0 224 224"><defs><radialGradient id="p{on}" cx=".5" cy=".36" r=".70"><stop offset="0" stop-color="{'#5b6474' if not on else '#ffe9a8'}" stop-opacity="{.62 if not on else .95}"/><stop offset=".72" stop-color="{'#161b24' if not on else '#ffbf1f'}" stop-opacity="{.60 if not on else .95}"/><stop offset="1" stop-color="{'#0a0d12' if not on else '#d98a00'}" stop-opacity="{.72 if not on else 1}"/></radialGradient><linearGradient id="e{on}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="{.75 if not on else 1}"/><stop offset=".5" stop-color="#fff" stop-opacity="{.16 if not on else .6}"/><stop offset="1" stop-color="#fff" stop-opacity="{.32 if not on else .8}"/></linearGradient></defs>
    <circle cx="112" cy="115" r="103" fill="#000" opacity=".22"/><circle cx="112" cy="112" r="100" fill="url(#p{on})"/><circle cx="112" cy="112" r="97" fill="none" stroke="url(#e{on})" stroke-width="5"/><path d="M34 86C44 46 76 26 112 26S180 46 190 86C160 66 140 60 112 60S64 66 34 86Z" fill="#fff" opacity="{.10 if not on else .30}"/></svg>'''
    pill = f'''<svg style="{at('pill')}" viewBox="0 0 336 112"><defs><linearGradient id="q" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd34a"/><stop offset=".5" stop-color="#ffb414"/><stop offset="1" stop-color="#f08a00"/></linearGradient></defs><path d="M26 8H328L310 104H8Z" fill="#000" opacity=".35" transform="translate(0 6)"/><path d="M26 6H328L310 98H8Z" fill="url(#q)" stroke="#fff3cf" stroke-width="4"/><path d="M30 12H320L313 46H24Z" fill="#fff" opacity=".28"/></svg>'''
    icons = ''.join(f'<svg style="{at(n)}" viewBox="0 0 128 128" fill="#fff">{ICON[n]}</svg>' for n in ICONS)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME')); g = await b.new_page(viewport={'width': 1024, 'height': 1024})
        await g.set_content(f'<style>@font-face{{font-family:K;src:url(data:font/ttf;base64,{k})}}body{{margin:0;background:transparent}}</style>{name}{plate("plate", 0)}{plate("plate_on", 1)}{pill}{icons}')
        await g.evaluate('document.fonts.load("20px K")'); await g.wait_for_timeout(400); await g.screenshot(path=f'{OUT}/hud_art.png', omit_background=True); await b.close()


def letters(path, em, spread, x0, y0, wide):
    """Draws every letter eight times too big and keeps the distance to its edge."""
    k = 8; f = ImageFont.truetype(path, em * k); out = {}; cells = []; x, y, row = x0, y0, 0
    cap = f.getbbox('H'); base = cap[3]; tall = cap[3] - cap[1]
    for ch in CHARS:
        l, t, r, b = f.getbbox(ch); w, h = (r - l) // k + 2 * spread + 2, (b - t) // k + 2 * spread + 2
        im = Image.new('L', (w * k, h * k)); ImageDraw.Draw(im).text((spread * k - l + k, spread * k - t + k), ch, 255, font=f); a = np.asarray(im) > 127
        d = (edt(a) - edt(~a)) / k; d = d.reshape(h, k, w, k).mean((1, 3)); v = np.clip(.5 + d / (2 * spread), 0, 1)
        if x + w > x0 + wide: x = x0; y += row + 1; row = 0
        cells.append((x, y, v)); row = max(row, h)
        # In heights of a capital: where the picture starts from the pen, its size, and how far the pen moves.
        q = tall / k; out[ch] = (x / W, y / H, (x + w) / W, (y + h) / H, (l / k - spread - 1) / q, ((base - t) / k + spread + 1) / q, w / q, h / q, f.getlength(ch) / k / q); x += w + 1
    return out, cells, y + row


def main():
    asyncio.run(paint()); sheet = np.zeros((H, W, 4)); sheet[:, :1024] = np.asarray(Image.open(f'{OUT}/hud_art.png').convert('RGBA'), float) / 255
    A, ca, end = letters(BIG, 104, 9, 1026, 2, 1020); B, cb, end2 = letters(SMALL, 76, 7, 1026, end + 4, 1020); print('letters end at', end, end2); assert end2 < H
    for x, y, v in ca + cb: sheet[y:y + v.shape[0], x:x + v.shape[1]] = np.dstack([np.ones(v.shape + (3,)), v])
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{OUT}/badge.png')
    s = '/// Made by art/hud.py. Do not edit.\nnamespace prally\n\n/// Pictures on the badge sheet: left, top, right, bottom, and width over height.\n'
    for n, (x, y, w, h) in ART.items(): s += f'pub const P_{n.upper()}: [f32; 5] = [{x / W:.6f}, {y / H:.6f}, {(x + w) / W:.6f}, {(y + h) / H:.6f}, {w / h:.4f}]\n'
    s += '\n/// Letters, in the order of `letter_at`: place on the sheet, then in heights of a capital: left, top, wide, high, and how far to the next.\n'
    for n, L in (('BIG', A), ('SMALL', B)): s += f'pub const {n}: [[f32; 9]; {len(CHARS)}] = [\n' + ''.join('    [' + ', '.join(f'{v:.5f}' for v in L[c]) + '],\n' for c in CHARS) + ']\n\n'
    s += '/// Which letter a byte stands for, or none.\npub fn letter_at(ch: u8) -> Option<u64> {\n    if ch >= \'A\' && ch <= \'Z\' { return .Some((ch - \'A\').to_u64()) }\n    if ch >= \'0\' && ch <= \'9\' { return .Some(26 + (ch - \'0\').to_u64()) }\n    match ch {\n'
    for i, c in enumerate(CHARS[36:]): s += f"        '{chr(92) + c if c == chr(39) else c}' => .Some({36 + i})\n"
    s += '        _ => .None\n    }\n}\n'
    open(os.path.join(HERE, '..', 'game', 'type.blood'), 'w').write(s); print('badge.png, game/type.blood')


main()
