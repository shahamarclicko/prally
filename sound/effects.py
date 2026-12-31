"""Every sound in the game except the two tunes. Most are real recordings from recordings/ (CREDITS.md says whose), cut,
cleaned, layered and levelled here. A few signals are plain arithmetic. `python3 effects.py [name ...]` makes them."""
import sys
import numpy as np
from kit import *
import engine

ALL = {}
def sound(f): ALL[f.__name__] = f; return f


def folded(x, dur, over_=.5):
    """A loop of `dur` seconds: what comes after its end is faded over its beginning."""
    n, k = secs(dur), min(secs(over_), len(x) - secs(dur)); w = np.linspace(0, 1, k); y = x[:n].copy(); y[:k] = y[:k] * np.sqrt(w) + x[n:n + k] * np.sqrt(1 - w); return y


def quiet(x, floor=-46):
    """Turns the background hiss down between the loud parts."""
    e = np.sqrt(np.convolve(x ** 2, np.hanning(801) / 400, 'same')); g = np.clip(20 * np.log10(e / e.max() + 1e-9) - floor, 0, 12) / 12; return x * np.convolve(g, np.hanning(401) / 200, 'same')


def clicks(n, at, f): x = np.zeros(n); [np.add.at(x, np.arange(secs(t), n), g * f(n - secs(t))) for t, g in at]; return x


# --- animals ------------------------------------------------------------------------------------------------------------

def cow(name, a, b): x = high(rec(name, a, b), 70); return tidy(room(quiet(x), 1.0, 2600, .22, .03, 3), .85, .4)


@sound
def moo_a(): return cow('moo-1', .42, 2.62)
@sound
def moo_b(): return cow('moo-2', .15, 2.75)
@sound
def moo_c(): return cow('moo-3', .15, 2.35)


@sound
def bells():
    """The herd's bells, for when cows are near."""
    return level(folded(high(rec('herd-bells'), 250), 5.0, .8), .7)


@sound
def eagle(): return tidy(room(high(rec('hawk', pitch=.93), 900), 1.6, 5200, .20, .06, 5), .8, .4)


# --- people -------------------------------------------------------------------------------------------------------------

@sound
def crowd():
    """People beside the road: clapping, and voices further back."""
    n = secs(5.8); c, v = level(rec('applause')[:n]), level(high(rec('playground', 2.0), 250)[:n]); return level(folded(c * .45 + v * .9, 5.0, .7), .8)


@sound
def cheer():
    y = high(rec('yeah-1'), 150); z = high(rec('yeah-2'), 150); c = rec('applause'); n = secs(3.4); e = curve([(0, 0), (.25, .5), (1.2, 1), (3.4, 0)], n); return tidy(lay((level(y)[:n], .9, 0), (level(faster(z, .94))[:n], .7, .08), (level(c)[:n] * e, .5, 0)), .9, .8)


# --- engines ------------------------------------------------------------------------------------------------------------

LOOPS = []
def turning(k):
    if not LOOPS: LOOPS.extend(engine.loops())
    return LOOPS[k]


@sound
def engine_low(): return turning(0)
@sound
def engine_high(): return turning(1)


@sound
def nitro():
    """The roar while nitro burns."""
    j = level(rec('jet', .5)); t = level(rec('thruster', 1.0)); a = level(rec('air', .5)); n = min(len(j), len(t), len(a)); x = j[:n] * .8 + t[:n] * .5 + high(a[:n], 1200) * .35; return level(grit(level(folded(x, 2.2, .5)), 1.6), .8)


@sound
def nitro_on():
    n = secs(.8); f = curve([(0, 300), (.12, 1500), (.35, 2600), (.8, 900)], n); x = moving(noise(n, 111), 'band', f, .7) * curve([(0, .2), (.09, 1), (.3, .7), (.8, 0)], n); b = level(rec('firework-3', 0, .8)); return tidy(lay((level(x), .9, 0), (low(b, 1400), .8, 0), (level(rec('thruster', 1.0, 1.8)) * curve([(0, 0), (.1, 1), (.8, 0)], n), .5, 0)), .9, .15)


@sound
def nitro_dry():
    """Pressing the button on an empty tank: two dry clicks and a last breath of gas."""
    a = high(rec('air', 1.0, 1.35), 1800); c = level(rec('ratchet')); return tidy(lay((c, .9, 0), (level(a) * curve([(0, 0), (.02, 1), (.35, 0)], len(a)), .28, .06)), .75, .05)


@sound
def backfire(): s = level(rec('shot', 0, .5)); return tidy(lay((s, 1, 0), (faster(s, 1.15), .7, .085), (faster(s, .9), .45, .19)), .85, .1)


# --- wheels and ground ---------------------------------------------------------------------------------------------------

@sound
def skid():
    """Tyres sliding: the squeal of a real car, over stones."""
    t = level(even_(rec('tyres-1', 1.2, 3.6))); g = level(high(rec('gravel', 1.0, 3.4), 500)); n = min(len(t), len(g)); return level(grit(level(folded(t[:n] * .55 + g[:n] * .9, 1.8, .5)), 1.4), .8)


def even_(x): k = secs(.08); e = np.sqrt(np.convolve(x ** 2, np.hanning(2 * k + 1) / k, 'same')); return x / (e + e.mean() * .2)


@sound
def rough():
    """Off the road: grass, stones and bumps."""
    g = level(rec('gravel', 4.0, 7.4)); l = level(rec('leaves', 1.0, 4.4)); n = min(len(g), len(l)); b = low(noise(n, 151), 150); return level(grit(level(folded(low(g[:n], 5000) * .8 + l[:n] * .6 + level(b) * .7, 2.6, .6)), 1.4), .8)


# --- things that hit and burst ---------------------------------------------------------------------------------------------

def boomed(x, f, dur, g): n = secs(dur); return lay((x, 1, 0), (np.sin(sweep(curve([(0, f * 3), (.05, f * 1.5), (.25, f), (dur, f * .7)], n))) * fall(n, dur * .2, .002), g, 0))


@sound
def boom_big():
    """A car blowing up."""
    a = level(rec('chunky', 0, 3.2)); b = level(rec('firework-1')); return tidy(grit(boomed(lay((a, .9, 0), (b, .8, 0), (level(rec('metal-fall')), .25, .28), (level(rec('glass')), .16, .12)), 42, 1.4, .7), 1.5)[:secs(3.0)], .95, .9)


@sound
def boom():
    """A rocket or a mine."""
    a = level(rec('cannon')); b = level(rec('firework-2')); return tidy(grit(boomed(lay((a, .8, 0), (b, .7, 0)), 60, .9, .55), 1.5)[:secs(1.7)], .95, .5)


@sound
def rocket():
    n = secs(1.0); f = curve([(0, 500), (.05, 1900), (.28, 2700), (1.0, 700)], n); w = level(moving(noise(n, 181), 'band', f, .85) * curve([(0, .1), (.03, 1), (.25, .75), (1.0, 0)], n)); t = level(rec('thruster', .8, 1.8)) * curve([(0, 1), (.4, .7), (1.0, 0)], n); return tidy(grit(lay((w, .8, 0), (t, .7, 0), (level(rec('shot', 0, .4)), .5, 0)), 1.4), .9, .2)


@sound
def mine_drop():
    x = lay((level(rec('metal-close', 0, .5)), .9, 0), (np.zeros(secs(.62)), 0, 0))
    for at in (.24, .37): m = secs(.075); x[secs(at):secs(at) + m] += low(np.sign(np.sin(TAU * 1720 * time(m))) * .16 * np.sin(np.pi * time(m) / .075) ** .4, 5200)
    return tidy(x, .8, .05)


@sound
def crash_big(): return tidy(grit(boomed(lay((level(rec('metal-fall')), .9, 0), (level(rec('metal-hit')), .8, 0), (level(rec('mirror')), .6, .03), (level(rec('collision')), .6, 0)), 58, .6, .5), 1.4), .92, .3)


@sound
def crash(): return tidy(grit(lay((level(rec('collision')), .9, 0), (level(rec('metal-sheet')), .7, 0), (level(rec('door')), .6, 0)), 1.4)[:secs(.6)], .9, .15)


@sound
def thud(): return tidy(grit(boomed(lay((level(low(rec('bang'), 900)), .9, 0), (level(low(rec('door'), 1200)), .6, 0)), 62, .4, .7), 1.4)[:secs(.6)], .9, .15)


@sound
def rustle(): l = level(rec('leaves', 2.2, 2.9)); t = level(rec('twigs', 0, .6)); return tidy(lay((l * curve([(0, 0), (.05, 1), (.4, .6), (.7, 0)], len(l)), .9, 0), (t, .5, .03)), .75, .1)


# --- signals -----------------------------------------------------------------------------------------------------------------

@sound
def crate(): return tidy(lay((level(rec('crate-hit', 0, .4)), .8, 0), (level(rec('steel-2', pitch=1.5)), .55, .05)), .8, .15)


@sound
def repair(): r = level(rec('ratchet')); return tidy(lay((r, .6, 0), (r, .6, .12), (r, .6, .24), (level(rec('steel-4', pitch=1.335)), .7, .30)), .8, .2)


@sound
def filled(): return tidy(lay((level(high(rec('air', 1.0, 1.5), 1500)) * curve([(0, 0), (.05, 1), (.5, 0)], secs(.5)), .35, 0), (level(rec('steel-4', pitch=1.5)), .8, .04)), .8, .2)


@sound
def tap(): return tidy(lay((level(rec('crate-hit', 0, .10)), .5, 0), (level(rec('ratchet', 0, .08)), .5, 0)), .55, .04)


@sound
def beep():
    n = secs(.34); t = time(n); x = (np.sin(TAU * 622 * t) + .4 * np.sin(TAU * 1244 * t) + .22 * np.sin(TAU * 1866 * t)) * curve([(0, 0), (.004, 1), (.16, .8), (.20, 0), (.34, 0)], n); return tidy(room(x, .35, 5000, .22, .01, 26)[:secs(.5)], .75, .1)


@sound
def go():
    """GO: a stadium horn, and the crowd."""
    h = level(rec('horn-gas', 0, 1.25)); y = level(high(rec('yeah-1', 0, 2.2), 200)); return tidy(lay((h * curve([(0, 1), (1.0, .9), (1.25, 0)], len(h)), .75, 0), (y, .6, .15)), .88, .7)


@sound
def honk_a(): return tidy(rec('horn-double'), .8, .1)
@sound
def honk_b(): h = level(rec('horn-car')); return tidy(lay((h[:secs(.14)] * curve([(0, 1), (.12, 1), (.14, 0)], secs(.14)), 1, 0), (h, 1, .19)), .8, .1)


@sound
def lap(): return tidy(high(rec('bell', 0, 1.9), 300), .75, .7)


@sound
def last_lap():
    b = level(high(rec('handbell'), 300)); return tidy(lay(*[(b, .55 + .06 * k, .15 * k) for k in range(6)]), .8, .6)


@sound
def wrong():
    n = secs(.62); t = time(n); s = signal.sawtooth(TAU * 146 * t) + signal.sawtooth(TAU * 155 * t); e = ((t < .24) | ((t > .32) & (t < .56))).astype(float); return tidy(low(s * np.convolve(e, np.ones(200) / 200, 'same'), 1500), .7, .05)


@sound
def back():
    """Back on the road after a wreck."""
    return tidy(room(rec('steel-6', pitch=1.335), .6, 5000, .3, .02, 7), .7, .3)


@sound
def win(): return tidy(high(rec('victory'), 60), .9, .3)
@sound
def lose(): return tidy(room(rec('sax-down'), .7, 4200, .25, .02, 8), .85, .4)


@sound
def country():
    """Birds, insects and wind in the trees."""
    return level(folded(high(rec('countryside'), 180), 9.0, 1.5), .7)


# --- water and mud --------------------------------------------------------------------------------------------------------

@sound
def splash():
    """A car that dives into the river: two big splashes at once, with the weight of a car under them."""
    a = level(rec('splash-1', .13)); b = level(rec('splash-2', .10)); n = secs(1.7); h = level(rec('stream', 2.0, 3.7)) * curve([(0, 0), (.12, 1), (.6, .45), (1.7, 0)], n); return tidy(grit(boomed(lay((faster(a, .84), .8, 0), (faster(b, 1.05), .9, .015), (h, .45, .05)), 52, .5, .45), 1.4)[:n], .92, .6)


@sound
def mud():
    """Wheels in deep mud: a churn of wet steps, one on top of the other."""
    m = high(rec('mud'), 120); parts = [level(m[secs(a):secs(a) + secs(.42)]) * np.hanning(secs(.42)) ** .5 for a in (1.30, 2.05, 3.85, 4.60, 6.55, 7.10, 7.95, 9.0)]; n = secs(2.4); x = np.zeros(n + secs(.5)); r = np.random.default_rng(301)
    for k in range(26): p = parts[k % len(parts)]; at = secs(k * 2.4 / 26 + r.uniform(0, .05)); q = faster(p, r.uniform(.72, 1.05))[:len(x) - at]; x[at:at + len(q)] += q * r.uniform(.6, 1.0)
    x[:secs(.5)] += x[n:]; return level(grit(level(x[:n] + low(noise(n, 303), 260) * .35), 1.5), .8)


@sound
def river():
    """Running water, heard from the bank."""
    return level(folded(high(rec('stream'), 160), 7.5, 1.2), .7)


if __name__ == '__main__':
    for name in sys.argv[1:] or ALL:
        x = save(name, ALL[name]()); print(f'{name:12} {len(x) / SR:5.2f} s   peak {np.abs(x).max():.2f}   loudness {loudness(x):6.1f}')
