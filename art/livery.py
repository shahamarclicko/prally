"""Paints the four liveries as flat drawings that wrap round the car: see STRIP, SIDE_L and SIDE_R in car.py."""
import asyncio, base64, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from kit import OUT, tile_noise
import car

PX = 1024
FONTS = os.environ.get('PRALLY_FONTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts'))
line, _ = car.spine()
row = lambda r: float(np.interp(r, np.arange(len(line)), line)) * PX   # a line of car.S to a height on the strip
X = lambda f: 204.8 * (1 + f)                                          # -1 to 1 across the strip

DRIVERS = [
    dict(name='YOU', no='7', main='#ffbf12', deep='#e79a00', dark='#16181d', accent='#16181d', ink='#16181d', rim='#e9ebee', art='stripes'),
    dict(name='TARA', no='22', main='#0fa89c', deep='#067f7a', dark='#0f2a30', accent='#f3ead6', ink='#0f2a30', rim='#d9b05a', art='band'),
    dict(name='BOLT', no='13', main='#7a2fc4', deep='#5a1c9c', dark='#1b1029', accent='#ff5fa8', ink='#2a0f45', rim='#f1f1f4', art='bolt'),
    dict(name='ZED', no='4', main='#f2f3f5', deep='#d5d9de', dark='#1c2333', accent='#d9241f', ink='#1c2333', rim='#c7323a', art='slash'),
]


def poly(pts, fill, extra=''): return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" {extra}/>'
def both(pts, fill, extra=''): return poly([(X(f), row(r)) for f, r in pts], fill, extra) + poly([(X(-f), row(r)) for f, r in pts], fill, extra)
def seam(pts, w=2.2, c='#000', o=.55): d = lambda s: 'M' + ' L'.join(f'{X(s * f):.1f} {row(r):.1f}' for f, r in pts); return ''.join(f'<path d="{d(s)}" fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width="{w}" stroke-linejoin="round"/>' for s in (1, -1))


def art_strip(d):
    m, a, k = d['main'], d['accent'], d['dark']
    y0, y1 = 0, PX
    if d['art'] == 'stripes':
        return ''.join(f'<rect x="{X(s * .205) - 26}" y="{y0}" width="52" height="{y1}" fill="{a}"/><rect x="{X(s * .205) + s * 31 - 2}" y="{y0}" width="4" height="{y1}" fill="{a}"/>' for s in (1, -1))
    if d['art'] == 'band':
        o = f'<rect x="{X(-1)}" y="{row(3.55)}" width="410" height="{row(4.75) - row(3.55)}" fill="{a}"/><rect x="{X(-1)}" y="{row(4.9)}" width="410" height="9" fill="#ff8a2a"/>'
        o += f'<rect x="{X(-1)}" y="{row(10.2)}" width="410" height="{row(11.0) - row(10.2)}" fill="{a}"/><rect x="{X(-1)}" y="{row(10.0)}" width="410" height="8" fill="#ff8a2a"/>'
        return o + f'<rect x="{X(0) - 20}" y="0" width="40" height="1024" fill="{a}"/>'
    if d['art'] == 'bolt':
        z = lambda s, t, k: [(X(s + .30), row(t)), (X(s - .10), row(t + 1.35 * k)), (X(s + .16), row(t + 1.35 * k)), (X(s - .32), row(t + 3.1 * k)), (X(s + .02), row(t + 1.75 * k)), (X(s - .24), row(t + 1.75 * k))]
        return poly(z(.05, 3.5, 1.05), a) + poly(z(.02, 3.75, .8), '#ffd1e6') + poly([(X(-1), row(9.9)), (X(1), row(8.7)), (X(1), row(9.15)), (X(-1), row(10.35))], a) + f'<rect x="0" y="{row(12.2)}" width="410" height="14" fill="{a}"/>'
    o = ''
    for t, w in ((3.4, .55), (4.35, .28), (4.85, .12)): o += poly([(X(-1), row(t + .9)), (X(1), row(t - .1)), (X(1), row(t - .1 + w)), (X(-1), row(t + .9 + w))], a if w != .28 else '#1f4aa8')
    for t, w in ((9.95, .5), (10.7, .2)): o += poly([(X(-1), row(t + .35)), (X(1), row(t - .35)), (X(1), row(t - .35 + w)), (X(-1), row(t + .35 + w))], a if w > .3 else '#1f4aa8')
    return o


def strip(d):
    m, k, a = d['main'], d['dark'], d['accent']
    o = f'<rect x="0" y="0" width="409.6" height="1024" fill="url(#body)"/>' + art_strip(d)
    # Nose: lower intake, grille, headlamps.
    o += poly([(X(-.72), row(.35)), (X(.72), row(.35)), (X(.80), row(1.15)), (X(-.80), row(1.15))], '#0c0d10')
    o += poly([(X(-.50), row(1.45)), (X(.50), row(1.45)), (X(.56), row(2.75)), (X(-.56), row(2.75))], '#0c0d10') + f'<rect x="{X(-.5)}" y="{row(1.5)}" width="205" height="{row(2.7) - row(1.5)}" fill="url(#mesh)"/>'
    o += both([(.60, 2.15), (.97, 2.45), (.97, 3.85), (.70, 3.55)], '#0d0f13') + both([(.64, 2.40), (.93, 2.62), (.93, 3.66), (.73, 3.40)], 'url(#lens)')
    o += ''.join(f'<circle cx="{X(s * .80)}" cy="{row(3.0)}" r="12" fill="#ffffff"/>' for s in (1, -1))
    # Bonnet.
    o += seam([(.60, 3.25), (.63, 4.2), (.66, 5.6), (.68, 6.75), (.0, 6.92)]) + seam([(0, 3.2), (.60, 3.25)])
    o += both([(.28, 5.05), (.50, 4.95), (.50, 5.45), (.28, 5.55)], '#08090b') + both([(.28, 5.15), (.50, 5.05), (.50, 5.12), (.28, 5.22)], '#4a4d55') + both([(.28, 5.33), (.50, 5.23), (.50, 5.30), (.28, 5.40)], '#4a4d55')
    o += ''.join(f'<circle cx="{X(s * .52)}" cy="{row(3.62)}" r="5" fill="#c9ccd2" stroke="#000" stroke-width="1.5"/>' for s in (1, -1))
    # Glass: windscreen, front quarters, side windows, back window.
    glass = 'url(#glass)'
    o += poly([(X(-.625), row(7.04)), (X(.625), row(7.04)), (X(.60), row(7.97)), (X(-.60), row(7.97))], '#07090c') + poly([(X(-.60), row(7.08)), (X(.60), row(7.08)), (X(.575), row(7.94)), (X(-.575), row(7.94))], glass)
    o += poly([(X(-.585), row(7.80)), (X(.585), row(7.80)), (X(.575), row(7.95)), (X(-.575), row(7.95))], k) + f'<text x="{X(0)}" y="{row(7.925)}" class="k" font-size="19" fill="{m if d["name"] != "ZED" else "#fff"}" letter-spacing="3">PRALLY</text>'
    o += f'<path d="M{X(-.45)} {row(7.09)} L{X(-.08)} {row(7.30)} M{X(.05)} {row(7.09)} L{X(.42)} {row(7.30)}" stroke="#000" stroke-width="3.5"/>'
    o += both([(.70, 7.30), (.965, 7.16), (.965, 8.02), (.70, 8.02)], glass)
    o += both([(.70, 8.10), (.965, 8.10), (.965, 9.42), (.70, 9.42)], glass) + both([(.70, 9.55), (.965, 9.55), (.965, 10.62), (.70, 10.40)], glass)
    o += poly([(X(-.60), row(11.10)), (X(.60), row(11.10)), (X(.62), row(11.92)), (X(-.62), row(11.92))], '#07090c') + poly([(X(-.57), row(11.14)), (X(.57), row(11.14)), (X(.59), row(11.88)), (X(-.59), row(11.88))], glass)
    # Roof number.
    o += f'<ellipse cx="{X(0)}" cy="{row(9.62)}" rx="68" ry="62" fill="#fff" stroke="{d["ink"]}" stroke-width="5"/><text x="{X(0) - (4 if len(d["no"]) > 1 else 3)}" y="{row(9.62) + 32}" class="k" font-size="{92 if len(d["no"]) == 1 else 78}" fill="{d["ink"]}">{d["no"]}</text>'
    o += seam([(.63, 8.0), (.63, 11.0)], 2, o=.4)
    # Tail: hatch line, lamps, plate, bumper.
    o += seam([(.66, 12.05), (.66, 13.55), (0, 13.6)]) + both([(.67, 12.25), (1.0, 12.35), (1.0, 13.45), (.72, 13.45)], '#2a0505') + both([(.70, 12.42), (.97, 12.50), (.97, 13.0), (.72, 13.0)], '#ff2a1c') + both([(.72, 13.08), (.97, 13.08), (.97, 13.32), (.74, 13.32)], '#ffb84a')
    o += f'<rect x="{X(-.40)}" y="{row(12.40)}" width="{X(.40) - X(-.40)}" height="{row(13.52) - row(12.40)}" rx="9" fill="#1b1d23"/>'
    o += f'<rect x="{X(-.24)}" y="{row(12.62)}" width="98" height="{row(13.3) - row(12.62)}" rx="4" fill="#f4f4ee" stroke="#111" stroke-width="2"/><text x="{X(0)}" y="{row(13.17)}" class="k" font-size="25" fill="#111">{d["name"]}</text>'
    o += poly([(X(-1), row(14.6)), (X(1), row(14.6)), (X(1), 1024), (X(-1), 1024)], '#131419')
    return o


def side(d, left):
    x0 = (car.SIDE_L if left else car.SIDE_R)[0] * PX; w = 163.84
    # q: 0 at the belt, 1 at the sill. p: 0 at the nose, 1 at the tail.
    P = lambda q, p: (x0 + w * ((1 - q) if left else q), p * PX)
    pl = lambda pts, fill, e='': poly([P(q, p) for q, p in pts], fill, e)
    o = f'<rect x="{x0}" y="0" width="{w}" height="1024" fill="{d["main"]}"/>'
    a = d['accent']
    if d['art'] == 'stripes': o += pl([(.44, 0), (.44, 1), (.62, 1), (.62, 0)], a) + pl([(.66, 0), (.66, 1), (.69, 1), (.69, 0)], a)
    if d['art'] == 'band': o += pl([(.50, 0), (.50, 1), (.72, 1), (.72, 0)], a) + pl([(.44, 0), (.44, 1), (.48, 1), (.48, 0)], '#ff8a2a')
    if d['art'] == 'bolt': o += pl([(.15, .30), (.70, .46), (.48, .46), (.95, .72), (.42, .52), (.60, .52)], a)
    if d['art'] == 'slash': o += pl([(0, .28), (1, .16), (1, .24), (0, .38)], a) + pl([(0, .41), (1, .27), (1, .30), (0, .45)], '#1f4aa8') + pl([(0, .72), (1, .60), (1, .70), (0, .84)], a)
    o += pl([(.90, 0), (.90, 1), (1, 1), (1, 0)], '#131419')
    ln = lambda pts, sw=2.6: '<path d="M' + ' L'.join('%.1f %.1f' % P(q, p) for q, p in pts) + f'" fill="none" stroke="#000" stroke-opacity=".6" stroke-width="{sw}"/>'
    o += ln([(0, .385), (.35, .375), (.88, .390), (.88, .610), (.55, .625), (0, .610)]) + ln([(0, .615), (.5, .632), (.70, .60)])
    o += pl([(.20, .565), (.20, .595), (.26, .595), (.26, .565)], '#0d0e11')
    cx, cy = P(.47, .487); r = 62
    o += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="{d["ink"]}" stroke-width="5"/><g transform="translate({cx} {cy}) rotate({90 if left else -90})"><text x="-3" y="29" class="k" font-size="{84 if len(d["no"]) == 1 else 70}" fill="{d["ink"]}">{d["no"]}</text></g>'
    cx, cy = P(.80, .80); o += f'<g transform="translate({cx} {cy}) rotate({90 if left else -90})"><text y="8" class="k" font-size="26" fill="{d["ink"] if d["art"] != "stripes" else "#16181d"}">PRALLY</text></g>'
    return o


def rest(d):
    R = lambda c: (c[0] * PX, c[1] * PX, (c[2] - c[0]) * PX, (c[3] - c[1]) * PX)
    x, y, w, h = R(car.WING); o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{d["accent"] if d["art"] != "stripes" else d["main"]}"/><text x="{x + w / 2}" y="{y + h * .62}" class="k" font-size="58" letter-spacing="5" fill="{d["ink"] if d["art"] in ("band", "stripes") else "#fff"}">PRALLY</text>'
    for c, f in ((car.BLACK, '#1b1d22'), (car.CHROME, '#b9bfc8'), (car.BODY, d['main']), (car.ACCENT, d['accent'])):
        x, y, w, h = R(c); o += f'<rect x="{x - 8}" y="{y - 6}" width="{w + 16}" height="{h + 12}" fill="{f}"/>'
    x, y, w, h = R(car.LAMP); o += f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" fill="#16181d"/><ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w * .46}" ry="{h * .46}" fill="url(#lens)"/><ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w * .22}" ry="{h * .22}" fill="#fff"/>'
    x, y, w, h = R(car.WHEEL); c = (x + w / 2, y + h / 2); r = w / 2
    o += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#17181b"/><circle cx="{c[0]}" cy="{c[1]}" r="{r * .98}" fill="#1c1d20"/><circle cx="{c[0]}" cy="{c[1]}" r="{r * .80}" fill="none" stroke="#e8e6df" stroke-opacity=".75" stroke-width="5" stroke-dasharray="70 34"/>'
    o += f'<circle cx="{c[0]}" cy="{c[1]}" r="{r * .62}" fill="#0c0d0f"/><circle cx="{c[0]}" cy="{c[1]}" r="{r * .585}" fill="none" stroke="{d["rim"]}" stroke-width="9"/><circle cx="{c[0]}" cy="{c[1]}" r="{r * .40}" fill="#4b4e55"/>'
    for i in range(8): o += f'<g transform="translate({c[0]} {c[1]}) rotate({i * 45})"><polygon points="-9,-14 9,-14 13,{-r * .56:.0f} -13,{-r * .56:.0f}" fill="{d["rim"]}"/></g>'
    o += f'<circle cx="{c[0]}" cy="{c[1]}" r="21" fill="{d["rim"]}"/><circle cx="{c[0]}" cy="{c[1]}" r="11" fill="#222"/>'
    x, y, w, h = R(car.TREAD); o += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#141517"/>'
    for i in range(12):
        for j in range(4): o += f'<rect x="{x + i * w / 12 + (j % 2) * 6 + 2}" y="{y + 3 + j * h / 4}" width="{w / 12 - 7}" height="{h / 4 - 6}" fill="#2a2b2f"/>'
    return o


def svg(d):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{PX}" height="{PX}" viewBox="0 0 {PX} {PX}"><defs>
<linearGradient id="body" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{d["deep"]}"/><stop offset=".16" stop-color="{d["main"]}"/><stop offset=".84" stop-color="{d["main"]}"/><stop offset="1" stop-color="{d["deep"]}"/></linearGradient>
<linearGradient id="glass" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#2b4353"/><stop offset=".5" stop-color="#101a22"/><stop offset="1" stop-color="#1d303d"/></linearGradient>
<radialGradient id="lens"><stop offset="0" stop-color="#fffdf2"/><stop offset=".55" stop-color="#dfe6ea"/><stop offset="1" stop-color="#7d8a94"/></radialGradient>
<pattern id="mesh" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M0 0L12 12M12 0L0 12" stroke="#3a3e46" stroke-width="2.4"/></pattern></defs>
<style>@font-face{{font-family:K;src:url(data:font/ttf;base64,{base64.b64encode(open(f"{FONTS}/ofl_kanit_Kanit-BlackItalic.ttf", "rb").read()).decode()})}}.k{{font-family:K;text-anchor:middle}}</style>
<rect width="{PX}" height="{PX}" fill="#202226"/>{strip(d)}{side(d, True)}{side(d, False)}{rest(d)}</svg>'''


async def draw():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME')); g = await b.new_page(viewport={'width': PX, 'height': PX})
        for i, d in enumerate(DRIVERS):
            await g.set_content('<body style="margin:0">' + svg(d)); await g.evaluate('document.fonts.ready'); await g.wait_for_timeout(250); await g.screenshot(path=f'{OUT}/livery_{i}.png')
        await b.close()


def finish():
    """Adds road dirt, and a gloss mask in the fourth channel."""
    big = np.zeros((2048, 2048, 4), np.uint8)
    n1 = tile_noise(1024, 1.4, 71, low=3); n2 = tile_noise(1024, 0.6, 72, low=20, high=400)
    for i in range(4):
        im = np.asarray(Image.open(f'{OUT}/livery_{i}.png').convert('RGB'), np.float32) / 255
        lum = im.mean(-1); yy, xx = np.mgrid[0:PX, 0:PX] / PX
        gloss = np.full((PX, PX), 0.86, np.float32); gloss[lum < 0.13] = 0.35
        glassy = (np.abs(im[..., 2] - im[..., 0]) > 0.03) & (lum < 0.30) & (xx < 0.40); gloss[glassy] = 1.0
        gloss[(xx > 0.72) & (yy > 0.17) & (lum < 0.2)] = 0.06
        dirt = np.zeros((PX, PX), np.float32)
        L = (xx >= .40) & (xx < .56); R = (xx >= .56) & (xx < .72)
        q = np.where(L, 1 - (xx - .40) / .16, np.where(R, (xx - .56) / .16, 0))
        dirt += np.where(L | R, np.clip((q - 0.42) / 0.5, 0, 1) ** 1.3, 0) * 0.85
        st = xx < .40; tail = np.clip((yy - line[12]) / (1 - line[12]), 0, 1); nose = np.clip((line[2] - yy) / line[2], 0, 1)
        dirt += np.where(st, tail * 0.55 + nose * 0.5 + np.clip((np.abs(xx / .2 - 1) - .80) / .2, 0, 1) * 0.16, 0)
        dirt = np.clip(dirt * (0.35 + 1.1 * n1) * (0.6 + 0.8 * n2) + np.where(st, np.clip(n2 - 0.70, 0, 1) * 0.6, 0), 0, 0.9)
        mud = np.array([0x9a, 0x74, 0x4e]) / 255
        out = im * (1 - dirt[..., None]) + mud * dirt[..., None]
        gloss = gloss * (1 - dirt * 0.9)
        big[(i // 2) * PX:(i // 2 + 1) * PX, (i % 2) * PX:(i % 2 + 1) * PX] = (np.dstack([out, gloss]) * 255 + .5).astype(np.uint8)
    Image.fromarray(big, 'RGBA').save(f'{OUT}/cars.png'); print('cars.png', flush=True)


if __name__ == '__main__':
    asyncio.run(draw()); finish()
