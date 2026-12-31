"""Levels every sound against the others and packs them for the game:
assets/sounds.bin   effects, for every platform (four bits a sample, 32,000 samples a second)
assets/music.bin    the two tunes for the phone apps, left and right apart, in the same form
web/music/*.mp3     the same tunes for the browser, which unpacks them by itself
game/sounds.blood   the table of what is where"""
import os, subprocess
import numpy as np
from scipy.io import wavfile
from kit import *
import effects, engine

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); BLOCK = 1024; PER = (BLOCK - 4) * 2 + 1
# How loud each one is at its loudest, by kit.loudness(). The race tune stays well under them, so that the race itself is heard.
LEVEL = {'moo_a': -15, 'moo_b': -15, 'moo_c': -16, 'bells': -27, 'eagle': -15, 'crowd': -22, 'cheer': -15, 'engine_low': -23, 'engine_high': -23.5, 'nitro': -20, 'nitro_on': -13, 'nitro_dry': -20, 'backfire': -19,
         'skid': -24, 'rough': -23, 'boom_big': -9, 'boom': -12, 'rocket': -14, 'mine_drop': -18, 'crash_big': -12, 'crash': -16, 'thud': -15, 'rustle': -20, 'crate': -17, 'repair': -16, 'filled': -16, 'tap': -21, 'beep': -15, 'go': -12,
         'honk_a': -18, 'honk_b': -17, 'lap': -17, 'last_lap': -14, 'wrong': -17, 'back': -20, 'win': -13, 'lose': -13, 'country': -33, 'splash': -13, 'mud': -21, 'river': -25}
LOOPS = {'bells', 'crowd', 'engine_low', 'engine_high', 'nitro', 'skid', 'rough', 'country', 'mud', 'river'}
# File, how loud on average, and the seconds it lasts where beats and beats a minute are known: that makes the loop exact.
TUNES = {'race': ('awake.mp3', -25.5, 128 * 60 / 134), 'title': ('carnival.ogg', -23, None)}


def softly(x, top=.97): a = np.abs(x); k = top * .8; return np.where(a > k, np.sign(x) * (k + (top - k) * np.tanh((a - k) / (top - k))), x)


def squeeze(x):
    """Four bits a sample. ffmpeg tries several ways through each block and keeps the closest."""
    pcm = np.pad(np.round(np.clip(x, -1, 1) * 32767).astype('<i2'), (0, -len(x) % PER)); r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'adpcm_ima_wav', '-block_size', str(BLOCK), '-trellis', '8', '-f', 'wav', '-'], input=pcm.tobytes(), capture_output=True, check=True).stdout
    at = r.index(b'data') + 8; want = len(pcm) // PER * BLOCK; out = r[at:at + want]; assert len(out) == want, (len(out), want); return out


def tune(file, loud, long):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'recordings', file), '-f', 'f32le', '-ac', '2', '-ar', '44100', '-'], capture_output=True, check=True).stdout; x = np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(float); long = long or x.shape[1] / 44100
    # Phones have small speakers: a little less of the lowest notes, a little more of the top. Filtered as a loop, so the ends still meet.
    f = np.fft.rfftfreq(x.shape[1], 1 / 44100); h = over(np.maximum(f, 1), 42) * (1 - .38 * under(np.maximum(f, 1), 110)) * (1 + .30 * over(np.maximum(f, 1), 3200)); y = np.fft.irfft(np.fft.rfft(x) * h, x.shape[1])
    lo = 10 * np.log10((signal.sosfilt(signal.butter(2, 80, 'high', fs=44100, output='sos'), y) ** 2).mean()); return softly(y * db(loud - lo)), long


def main():
    table = []; data = b''
    for name in effects.ALL:
        x = wavfile.read(f'{OUT}/{name}.wav')[1] / 32768; y = softly(x * db(LEVEL[name] - loudness(x))); table.append((name, len(data) // BLOCK, len(y), name in LOOPS)); data += squeeze(y)
    open(f'{ROOT}/assets/sounds.bin', 'wb').write(data); print('sounds.bin', len(data) // 1024, 'KB', len(table), 'sounds', round(sum(t[2] for t in table) / SR), 'seconds')
    music = []; tones = b''; os.makedirs(f'{ROOT}/web/music', exist_ok=True)
    for name, (file, loud, long) in TUNES.items():
        y, long = tune(file, loud, long); n = secs(long)
        for side in range(2):
            z = signal.resample(y[side], n); music.append((len(tones) // BLOCK, n)); tones += squeeze(z)
        # The browser's copy begins and ends a quarter of a second into its neighbours, so it does not matter how much each browser trims.
        k = 11025; e = np.concatenate([y[:, -k:], y, y[:, :k]], 1).T.astype('<f4'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '128k', f'{ROOT}/web/music/{name}.mp3'], input=e.tobytes(), check=True); print(name, round(long, 4), 's', os.path.getsize(f'{ROOT}/web/music/{name}.mp3') // 1024, 'KB for the browser')
    open(f'{ROOT}/assets/music.bin', 'wb').write(tones); print('music.bin', len(tones) // 1024, 'KB')
    b = f'''/// Made by sound/pack.py. Do not edit.
namespace prally

/// Sounds are packed in blocks: one whole sample, then four bits for each of the others.
pub const BLOCK_BYTES: u64 = {BLOCK}
pub const BLOCK_SAMPLES: u64 = {PER}
pub const SAMPLE_RATE: f32 = {SR}.0
/// Bangs a second in the two engine loops at their own speed.
pub const ENGINE_LOW: f32 = {engine.LOW}
pub const ENGINE_HIGH: f32 = {engine.HIGH}

/// First block, how many samples, and whether it goes round and round.
pub const SOUND_COUNT: u64 = {len(table)}
pub const SOUNDS: [(u32, u32, bool); {len(table)}] = [
''' + ''.join(f'    ({a}, {n}, {"true" if l else "false"}),\n' for _, a, n, l in table) + f''']

''' + ''.join(f'pub const S_{t[0].upper()}: u32 = {i}\n' for i, t in enumerate(table)) + f'''
/// The tunes: first block and samples of the left side, then of the right. The race tune first, then the title tune.
pub const TUNES: [(u32, u32); {len(music)}] = [{", ".join(f"({a}, {n})" for a, n in music)}]
'''
    open(f'{ROOT}/game/sounds.blood', 'w').write(b)


main()
