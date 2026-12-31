"""The sheet of materials for everything built beside the road: bark, bamboo, thatch, tin, straw, boards and signs.
Rough things are modelled and photographed like the ground; flat things are painted."""
import asyncio, base64, os, sys
import numpy as np
from PIL import Image
from kit import *

# Name: place on the sheet, in squares of 256 pixels (x, y, wide, high).
PLACE = {
    'bark': (0, 0, 1, 2), 'palm': (1, 0, 1, 2), 'cane': (2, 0, 1, 2), 'planks': (3, 0, 2, 2), 'tin': (5, 0, 2, 2), 'steel': (7, 0, 1, 1), 'rope': (7, 1, 1, 1),
    'thatch': (0, 2, 2, 2), 'hay': (2, 2, 2, 2), 'mat': (4, 2, 2, 1), 'mud': (4, 3, 2, 1), 'boat': (6, 2, 2, 1), 'tyre': (6, 3, 1, 1), 'tread': (7, 3, 1, 1),
    'start': (0, 4, 6, 1), 'chips': (6, 4, 1, 1), 'stripes': (7, 4, 1, 1),
    'sign1': (0, 5, 3, 1), 'sign2': (3, 5, 3, 1), 'crateside': (6, 5, 1, 1), 'minetop': (7, 5, 1, 1),
    'crate0': (0, 6, 1, 1), 'crate1': (1, 6, 1, 1), 'crate2': (2, 6, 1, 1), 'crate3': (3, 6, 1, 1), 'rocket': (4, 6, 2, 1), 'cloth': (6, 6, 1, 1), 'skin': (7, 6, 1, 1),
    'sign3': (0, 7, 3, 1), 'sign4': (3, 7, 3, 1),
    'cow_a': (0, 8, 2, 2), 'cow_b': (2, 8, 2, 2), 'cow_c': (4, 8, 2, 2), 'eagle': (6, 8, 2, 2),
    'mill': (0, 10, 2, 2), 'tube': (2, 10, 1, 1), 'paint': (3, 10, 1, 1), 'deck': (4, 10, 2, 2), 'cap': (2, 11, 1, 1), 'post': (3, 11, 1, 1),
}
WIDE, HIGH = 8, 12
REGION = {k: (x / WIDE, y / HIGH, (x + w) / WIDE, (y + h) / HIGH) for k, (x, y, w, h) in PLACE.items()}
CHIPS = ['#d9322a', '#f2b51c', '#1f8f5a', '#2468b4', '#f4efe2', '#e0672a', '#7a3a9e', '#1b1d22', '#e65a8a', '#39b3b0', '#8a5a34', '#c9ccd2', '#5a6b32', '#f7dd77', '#8f1f1f', '#4a4f58']


def chip(i, soft=0.25):
    """A patch of one flat colour."""
    x0, y0, x1, y1 = REGION['chips']; w = (x1 - x0) / 4; h = (y1 - y0) / 4; x = x0 + (i % 4) * w; y = y0 + (i // 4) * h
    return (x + w * soft, y + h * soft, x + w * (1 - soft), y + h * (1 - soft))


def ripple(n, m, beta, seed, stretch):
    """Noise pulled out long in one direction, repeating both ways."""
    k = max(n, m); z = tile_noise(k, beta, seed)
    iy = (np.arange(n) * k / n / stretch).astype(int) % k; ix = (np.arange(m) * k / m).astype(int) % k
    return z[iy][:, ix]


def panel(w, h, hx, height, colour, rough=0.85, n=700):
    m = 1.03
    gx = np.linspace(-w / 2 * m, w / 2 * m, int(n * min(1, w / h) + 2)); gy = np.linspace(-h / 2 * m, h / 2 * m, int(n * min(1, h / w) + 2)); X, Y = np.meshgrid(gx, gy)
    Z = height(X, Y); C = colour(X, Y, Z); a, b = X.shape; i = np.arange(a * b).reshape(a, b)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    mesh('panel', np.stack([X, Y, Z], -1).reshape(-1, 3), F, material('panel', rough=rough, attribute=True), C.reshape(-1, 3), smooth=True)


def straws(n, w, h, length, width, tones, seed, angle=None, layers=0.25, z0=0.0):
    r = np.random.default_rng(seed)
    x = r.uniform(-w / 2 - .2, w / 2 + .2, n); y = r.uniform(-h / 2 - .3, h / 2 + .3, n)
    a = angle(x, y, r) if angle else r.uniform(0, 6.283, n)
    L = length * r.uniform(.6, 1.3, n); W = width * r.uniform(.7, 1.3, n)
    z = z0 + layers * r.random(n); tilt = r.normal(0, .10, n)
    ux, uy = np.cos(a), np.sin(a); t = np.array([lin(q) for q in tones])[r.integers(0, len(tones), n)] * r.uniform(.65, 1.25, (n, 1))
    V = []; bend = r.normal(0, .12, n)
    for s in (-1, 0, 1):
        for g in (-1, 0, 1):
            cx = x + ux * L * s / 2 - uy * (g * W / 2 + bend * L * s * s * .3); cy = y + uy * L * s / 2 + ux * (g * W / 2 + bend * L * s * s * .3)
            V.append(np.stack([cx, cy, z + tilt * L * s / 2 + (.35 * W if g == 0 else 0)], 1))
    V = np.stack(V, 1).reshape(-1, 3); o = np.arange(n)[:, None] * 9
    F = np.concatenate([o + np.array(q) for q in ([0, 1, 4, 3], [1, 2, 5, 4], [3, 4, 7, 6], [4, 5, 8, 7])])
    mesh('straw', V, F, material('straw', rough=.7, attribute=True), np.repeat(t, 9, 0), smooth=True)


def shot(name, w, h, samples=32, px=256, clear=False):
    x, y, a, b = PLACE[name]; s = bpy.context.scene; s.render.resolution_x = a * px; s.render.resolution_y = b * px
    # Stretch the camera's view to the shape of the slot.
    s.render.pixel_aspect_x = 1; s.render.pixel_aspect_y = (h / b) / (w / a) if (h / b) >= (w / a) else 1
    if (h / b) < (w / a): s.render.pixel_aspect_x = (w / a) / (h / b)
    camera_top(w, h, z=10)
    bpy.context.scene.camera.data.sensor_fit = 'HORIZONTAL'; bpy.context.scene.camera.data.ortho_scale = w
    render(f'{OUT}/sw_{name}.png')


def rendered():
    N = tile_noise
    big = N(512, 2.2, 1); mid = N(512, 1.6, 2, low=4); fine = N(512, 0.8, 3, low=20)
    L = lambda: (sky(0.85), sun(2.8, 4))
    # Bark: long ridges.
    fresh(32); L(); rg = ripple(512, 512, 1.3, 5, 6)
    R = lambda x, y: at(rg, x + 0.06 * at(big, x, y, 2), y, 2.0)
    panel(1.0, 2.0, 0, lambda x, y: np.abs(R(x, y) - .5) * .30 + at(fine, x, y, 1) * .02, lambda x, y, z: lin(0x6a5138) * (.35 + 3.2 * np.abs(R(x, y) - .5) + .4 * at(mid, x, y, 1))[..., None]); shot('bark', 1.0, 2.0)
    # Palm trunk: rings left by old leaves.
    fresh(32); L(); ring = lambda y: (y * 7 + .15 * np.sin(y * 3)) % 1
    panel(1.0, 2.0, 0, lambda x, y: ring(y + .03 * np.sin(x * 6.28 * 2)) ** 3 * .07 + at(fine, x * 2, y * .4, 1) * .03, lambda x, y, z: lin(0x9a8468) * (.5 + .6 * at(mid, x, y * .5, 1) - .30 * (ring(y + .03 * np.sin(x * 12.56)) > .86) + .15 * ring(y))[..., None]); shot('palm', 1.0, 2.0)
    # Bamboo cane: smooth, with joints.
    fresh(32); L(); j = lambda y: np.exp(-(((y * 2.5 + .5) % 1 - .5) / .035) ** 2)
    panel(1.0, 2.0, 0, lambda x, y: j(y) * .05, lambda x, y, z: (lin(0x9c8c48) * (.75 + .35 * at(rg, x, y * .3, 1)) [..., None]) * (1 - .55 * j(y - .03))[..., None] + lin(0x5e7a2c) * (.22 * at(big, x, y, 2))[..., None], rough=.45); shot('cane', 1.0, 2.0)
    # Planks.
    fresh(32); L(); gr = ripple(1024, 1024, 1.5, 8, 10)
    b = lambda x: np.floor(x * 3 + 6).astype(int); gap = lambda x: np.clip((np.abs((x * 3) % 1 - .5) - .46) / .02, 0, 1); knot = lambda x, y: at(gr, x + b(x) * .37, y + b(x) * .61, 2)
    panel(2.0, 2.0, 0, lambda x, y: -gap(x) * .06 + knot(x, y) * .03 + (b(x) % 3) * .012, lambda x, y, z: lin(0x94714a) * ((.45 + .75 * knot(x, y)) * (.8 + .10 * (b(x) * 7 % 5)) * (1 - .75 * gap(x)))[..., None]); shot('planks', 2.0, 2.0)
    # Corrugated tin with rust.
    fresh(32); L(); w = lambda x: np.sin(x * 2 * np.pi / .19); rust = lambda x, y: np.clip(at(big, x, y, 3) * 2.6 + at(mid, x, y * .5, 2) * 1.0 - 1.85, 0, 1); lap = lambda y: ((y + 1.0) % 1.0) < .02
    panel(2.0, 2.0, 0, lambda x, y: w(x) * .030 + ((y + 1.0) % 1.0) * .02, lambda x, y, z: (lin(0xb9c0c4) * (.78 + .25 * at(mid, x, y, 2))[..., None]) * (1 - rust(x, y))[..., None] + lin(0x8a4a24) * (rust(x, y) * (.6 + .7 * at(fine, x, y, 1)))[..., None], rough=.5); shot('tin', 2.0, 2.0)
    fresh(24); L(); panel(1, 1, 0, lambda x, y: at(fine, x, y, 1) * .01, lambda x, y, z: lin(0x8d949c) * (.75 + .3 * at(gr, x, y, 1))[..., None] * (1 - .5 * np.clip(at(big, x, y, 1) * 3 - 2.1, 0, 1))[..., None], rough=.4); shot('steel', 1, 1, 24)
    # Rope.
    fresh(24); L(); tw = lambda x, y: np.sin((x * 1.2 + y) * 2 * np.pi * 5)
    panel(1, 1, 0, lambda x, y: tw(x, y) * .05, lambda x, y, z: lin(0xb39a6c) * (.7 + .25 * tw(x, y) + .2 * at(fine, x, y, 1))[..., None]); shot('rope', 1, 1, 24)
    # Thatch: straw laid down the slope in courses.
    fresh(40); L(); panel(2.0, 2.0, 0, lambda x, y: x * 0, lambda x, y, z: lin(0x4a3820) * np.ones_like(x)[..., None])
    for c in range(9): straws(1500, 2.0, .10, .62, .016, (0xb89a5e, 0xa3854a, 0xc9ae74, 0x8a6e3c, 0x9a8a5a), 100 + c, angle=lambda x, y, r: -np.pi / 2 + r.normal(0, .10, len(x)), layers=.05, z0=.05 + c * .05); bpy.context.object if False else None; [o for o in bpy.data.objects if o.name.startswith('straw')][-1].location.y = -1.05 + c * .27
    shot('thatch', 2.0, 2.0, 40)
    # Haystack straw.
    fresh(40); L(); panel(2.0, 2.0, 0, lambda x, y: x * 0, lambda x, y, z: lin(0x7a5c2c) * np.ones_like(x)[..., None])
    straws(15000, 2.0, 2.0, .42, .014, (0xd3b264, 0xc09c4e, 0xe0c680, 0xa98740, 0xb8a052), 120, angle=lambda x, y, r: -np.pi / 2 + r.normal(0, .55, len(x)), layers=.30); shot('hay', 2.0, 2.0, 40)
    # Woven mat wall.
    fresh(32); L(); u = lambda x: x / .11; chk = lambda x, y: (np.floor(u(x) + 400) + np.floor(u(y) + 400)) % 2
    wv = lambda x, y: np.where(chk(x, y) > .5, np.sin((u(x) % 1) * np.pi) * (1 - .3 * np.abs((u(y) % 1) - .5)), np.sin((u(y) % 1) * np.pi) * (1 - .3 * np.abs((u(x) % 1) - .5)))
    panel(3.0, 1.5, 0, lambda x, y: wv(x, y) * .035, lambda x, y, z: lin(0xc0a268) * (.40 + .6 * wv(x, y) + .25 * at(mid, x, y, 1.5) - .12 * chk(x, y))[..., None]); shot('mat', 3.0, 1.5)
    # Mud wall, washed at the foot.
    fresh(32); L(); panel(3.0, 1.5, 0, lambda x, y: at(big, x, y, 3) * .12 + at(mid, x, y, 2) * .03, lambda x, y, z: lin(0xb08a62) * (.65 + .5 * at(mid, x, y, 2) - .22 * np.clip(-y * 1.6 - .5, 0, 1))[..., None]); shot('mud', 3.0, 1.5)
    # Boat boards, tarred.
    fresh(32); L(); g2 = lambda y: np.clip((np.abs((y * 4) % 1 - .5) - .45) / .03, 0, 1)
    panel(3.0, 1.5, 0, lambda x, y: -g2(y) * .05 + at(gr.T, x, y, 2) * .03, lambda x, y, z: lin(0x4d3826) * (.55 + .8 * at(gr.T, x, y, 2)) [..., None] * (1 - .7 * g2(y))[..., None]); shot('boat', 3.0, 1.5)
    # The deck of the bridge: broad old boards, worn pale where the wheels go. And painted iron, a little chipped.
    fresh(32); L(); b2 = lambda y: np.floor(y * 2.5 + 9).astype(int); g3 = lambda y: np.clip((np.abs((y * 2.5) % 1 - .5) - .462) / .02, 0, 1); k2 = lambda x, y: at(gr.T, x + b2(y) * .37, y + b2(y) * .53, 2)
    panel(2.0, 2.0, 0, lambda x, y: -g3(y) * .07 + k2(x, y) * .035 + (b2(y) % 3) * .014, lambda x, y, z: lin(0x9c8260) * ((.42 + .80 * k2(x, y)) * (.82 + .09 * (b2(y) * 7 % 5)) * (1 - .8 * g3(y)))[..., None]); shot('deck', 2.0, 2.0)
    fresh(24); L(); chipd = lambda x, y: np.clip(at(mid, x, y, 1) * 5 - 3.75, 0, 1); panel(1, 1, 0, lambda x, y: -chipd(x, y) * .01, lambda x, y, z: (lin(0xe8e6e0) * (.86 + .18 * at(big, x, y, 1))[..., None]) * (1 - chipd(x, y))[..., None] + lin(0x6a4a38) * chipd(x, y)[..., None], rough=.45); shot('paint', 1, 1, 24)
    fresh(24); L(); panel(1, 1, 0, lambda x, y: at(mid, x, y, 1) * .04, lambda x, y, z: lin(0xe9e4d8) * (.75 + .3 * at(mid, x, y, 1))[..., None]); shot('cloth', 1, 1, 24)


SIGN = '''<div class="s" style="background:{bg};color:{ink}">{body}</div>'''


async def painted():
    from playwright.async_api import async_playwright
    F = os.environ.get('PRALLY_FONTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')); b64 = lambda f: base64.b64encode(open(f'{F}/{f}', 'rb').read()).decode()
    css = f'''@font-face{{font-family:K;src:url(data:font/ttf;base64,{b64("ofl_kanit_Kanit-BlackItalic.ttf")})}}@font-face{{font-family:B;src:url(data:font/ttf;base64,{b64("ofl_barlowcondensed_BarlowCondensed-ExtraBoldItalic.ttf")})}}
    *{{box-sizing:border-box}}body{{margin:0;background:#888}}.s{{width:768px;height:256px;display:flex;align-items:center;justify-content:center;gap:24px;font-family:K;position:relative;overflow:hidden}}'''
    chk = 'repeating-conic-gradient(#14161b 0 25%,#f5f1e6 0 50%) 0 0/64px 64px'
    P = {
        'start': (1536, 256, f'<div style="width:1536px;height:256px;background:#d9281e;display:flex;align-items:center;justify-content:center;position:relative;font-family:K;color:#fff;font-size:215px;letter-spacing:14px;line-height:1"><div style="position:absolute;inset:0 auto 0 0;width:256px;background:{chk}"></div><div style="position:absolute;inset:0 0 0 auto;width:256px;background:{chk}"></div><span style="text-shadow:8px 8px 0 #7a0f0a">PRALLY</span><div style="position:absolute;left:0;right:0;top:0;height:16px;background:#ffc21a"></div><div style="position:absolute;left:0;right:0;bottom:0;height:16px;background:#ffc21a"></div></div>'),
        'sign1': (768, 256, SIGN.format(bg='#ffc21a', ink='#16181d', body='<div style="position:absolute;inset:0 auto 0 -30px;width:190px;background:#16181d;transform:skewX(-14deg)"></div><span style="font-size:142px;margin-left:150px">PRALLY</span>')),
        'sign2': (768, 256, SIGN.format(bg='#0f7f78', ink='#f6efdc', body='<svg width="150" height="190" viewBox="0 0 150 190"><path d="M75 8C20 60 14 120 75 182 136 120 130 60 75 8Z" fill="#f6efdc"/><path d="M75 30V178M75 80L48 62M75 105L42 88M75 80L102 62M75 105L108 88M75 130L50 116M75 130L100 116" stroke="#0f7f78" stroke-width="7" fill="none"/></svg><div style="line-height:.86"><div style="font-size:112px">TARA</div><div style="font:800 86px B;letter-spacing:6px">HILL TEA</div></div>')),
        'sign3': (768, 256, SIGN.format(bg='#16181d', ink='#fff', body='<svg width="150" height="200" viewBox="0 0 150 200"><path d="M96 4L18 112H66L46 196 134 76H84Z" fill="#ff5fa8"/></svg><div style="line-height:.86"><div style="font-size:118px;color:#ff5fa8">BOLT</div><div style="font:800 78px B;letter-spacing:4px">BATTERIES</div></div>')),
        'sign4': (768, 256, SIGN.format(bg='#f4f1e8', ink='#c9241c', body='<div style="position:absolute;inset:0 0 auto 0;height:34px;background:#c9241c"></div><div style="position:absolute;inset:auto 0 0 0;height:34px;background:#1f4aa8"></div><div style="line-height:.9;text-align:center"><span style="font-size:128px">ZED</span> <span style="font:800 128px B;color:#1f4aa8">TYRES</span></div>')),
        'stripes': (256, 256, '<div style="width:256px;height:256px;background:repeating-linear-gradient(0deg,#d9281e 0 64px,#f5f1e6 64px 128px)"></div>'),
        'chips': (256, 256, '<div style="width:256px;height:256px;display:grid;grid-template-columns:repeat(4,64px)">' + ''.join(f'<i style="background:{c};height:64px"></i>' for c in CHIPS) + '</div>'),
        'rocket': (512, 256, '<div style="width:512px;height:256px;background:linear-gradient(90deg,#d9281e 0 22%,#f3f1ea 22% 62%,#16181d 62% 66%,#f3f1ea 66% 80%,#3a3e46 80%);position:relative"><div style="position:absolute;left:120px;top:0;width:190px;height:256px;display:flex;align-items:center;justify-content:center;font:900 64px K;color:#d9281e">P</div></div>'),
        'tyre': (256, 256, '<svg width="256" height="256"><rect width="256" height="256" fill="#1a1b1e"/><circle cx="128" cy="128" r="124" fill="#232428"/><circle cx="128" cy="128" r="112" fill="none" stroke="#34363c" stroke-width="5"/><circle cx="128" cy="128" r="92" fill="none" stroke="#2f3136" stroke-width="4"/><circle cx="128" cy="128" r="70" fill="#0c0d0f"/><circle cx="128" cy="128" r="72" fill="none" stroke="#3a3c42" stroke-width="5"/></svg>'),
        'tread': (256, 256, '<svg width="256" height="256"><rect width="256" height="256" fill="#121316"/>' + ''.join(f'<rect x="{x * 43 + (y % 2) * 16 - 10}" y="{y * 43 + 3}" width="35" height="36" rx="3" fill="#2a2c31"/>' for x in range(7) for y in range(6)) + '</svg>'),
        'minetop': (256, 256, '<svg width="256" height="256"><defs><radialGradient id="g" cx=".38" cy=".34" r=".75"><stop offset="0" stop-color="#7b838f"/><stop offset=".45" stop-color="#3d434d"/><stop offset="1" stop-color="#1a1d22"/></radialGradient></defs><rect width="256" height="256" fill="#2a2e35"/><circle cx="128" cy="128" r="126" fill="url(#g)"/><circle cx="128" cy="128" r="88" fill="none" stroke="#14161a" stroke-width="6"/><circle cx="128" cy="128" r="40" fill="#14161a"/><circle cx="128" cy="128" r="30" fill="#ff3322"/><circle cx="120" cy="119" r="10" fill="#ffb0a0"/></svg>'),
        'cap': (256, 256, '<div style="width:256px;height:256px;background:#c8321f"></div>'),
        'post': (256, 256, '<div style="width:256px;height:256px;background:linear-gradient(180deg,#d9281e 0 26%,#f6f3ea 26% 78%,#c9c2b2 100%)"></div>'),
        'skin': (256, 256, '<div style="width:256px;height:256px;background:#8a5a3c"></div>'),
    }
    hue = ['#d8301f', '#4a5160', '#1f7fe8', '#1f9e52']
    pic = ['<path d="M64 14C78 28 82 48 82 66L82 88 96 104V116L76 106H52L32 116V104L46 88 46 66C46 48 50 28 64 14Z"/><circle cx="64" cy="54" r="9" fill="{c}"/><path d="M54 112H74L64 128Z"/>',
           '<circle cx="64" cy="64" r="32"/><g stroke="#fff" stroke-width="11" stroke-linecap="round"><path d="M64 14V114M14 64H114M29 29L99 99M99 29L29 99"/></g><circle cx="64" cy="64" r="12" fill="{c}"/>',
           '<path d="M74 8L26 72H58L48 122 102 52H68Z"/>', '<path d="M50 18H78V50H110V78H78V110H50V78H18V50H50Z"/>']
    for i in range(4):
        P[f'crate{i}'] = (256, 256, f'<svg width="256" height="256"><defs><linearGradient id="e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff6de"/><stop offset="1" stop-color="#c4ae80"/></linearGradient></defs><rect width="256" height="256" rx="20" fill="url(#e)"/><rect x="20" y="20" width="216" height="216" rx="10" fill="#00000055"/><rect x="25" y="25" width="206" height="206" rx="8" fill="{hue[i]}"/><path d="M25 33a8 8 0 0 1 8-8H223a8 8 0 0 1 8 8V80C160 60 90 70 25 110Z" fill="#fff" opacity=".16"/><g transform="translate(46 46) scale(1.28)" fill="#fff" style="filter:drop-shadow(2px 3px 0 #0006)">{pic[i].replace("{c}", hue[i])}</g>' + ''.join(f'<circle cx="{x}" cy="{y}" r="5.5" fill="#7a6a48"/><circle cx="{x - 1}" cy="{y - 1}" r="3.4" fill="#e9dcb8"/>' for x in (11, 245) for y in (11, 245)) + '</svg>')
    P['crateside'] = (256, 256, '<svg width="256" height="256"><rect width="256" height="256" fill="#e2d2a8"/><rect x="18" y="18" width="220" height="220" fill="#9a7c4c"/>' + ''.join(f'<rect x="18" y="{18 + k * 55}" width="220" height="51" fill="{"#b08d58" if k % 2 else "#a68250"}"/>' for k in range(4)) + '<path d="M18 238L238 18" stroke="#d8c596" stroke-width="26"/></svg>')
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME'))
        for n, (w, h, body) in P.items():
            g = await b.new_page(viewport={'width': w, 'height': h}); await g.set_content(f'<style>{css}</style>{body}'); await g.evaluate('document.fonts.ready'); await g.wait_for_timeout(120); await g.screenshot(path=f'{OUT}/sw_{n}.png'); await g.close()
        await b.close()


def sheet_up():
    big = Image.new('RGB', (WIDE * 256, HIGH * 256)); grime = tile_noise(1024, 1.6, 90); spots = tile_noise(1024, 1.0, 91, low=8)
    for n, (x, y, w, h) in PLACE.items():
        im = Image.open(f'{OUT}/fair_mill.png' if n == 'mill' else f'{OUT}/sw_{n}.png').convert('RGB').resize((w * 256, h * 256), Image.LANCZOS)
        if n.startswith('sign') or n in ('start', 'stripes', 'crateside'):
            a = np.asarray(im, np.float32) / 255; g = grime[:a.shape[0], :min(1024, a.shape[1])]; g = np.concatenate([g, g[:, ::-1]], 1)[:, :a.shape[1]]; sp = np.concatenate([spots, spots[:, ::-1]], 1)[:a.shape[0], :a.shape[1]]
            yy = np.linspace(0, 1, a.shape[0])[:, None]; d = np.clip(g * 0.55 - 0.20 + yy * 0.16 + np.clip(sp - .62, 0, 1) * 1.2, 0, .55)[..., None]
            im = Image.fromarray(((a * (1 - d) + np.array([.52, .42, .30]) * d) * 255).astype(np.uint8))
        big.paste(im, (x * 256, y * 256))
    big.save(f'{OUT}/props.png'); print('props.png', flush=True)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('all', 'rendered'): rendered()
    if what in ('all', 'painted'): asyncio.run(painted())
    sheet_up()
