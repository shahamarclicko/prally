"""Turns the finished art into the small files the game loads: assets/*.webp for Android and the web, and
ios/Prally/Art/*.webp for iPhone. The fourth channel holds height or gloss, and iPhones blend colours with it while
unpacking, so there it sits beside the colours in a picture twice as wide."""
import os, shutil
from PIL import Image
from kit import OUT, HERE

SIZES = {'grass': 78, 'meadow': 78, 'dirt': 82, 'rough': 78, 'rock': 78, 'leaves': 86, 'cars': 92, 'props': 88, 'sprites': 86, 'badge': 95, 'waves': 100}


def main():
    total = 0
    for name, q in SIZES.items():
        im = Image.open(f'{OUT}/{name}.png').convert('RGBA'); f = os.path.join(HERE, '..', 'assets', f'{name}.webp')
        # exact keeps colours under see-through parts, which stops dark rims on leaves.
        im.save(f, 'WEBP', quality=q, alpha_quality=70, method=6, exact=True, lossless=q == 100); n = os.path.getsize(f); total += n; print(f'{name:8s} {im.size[0]}x{im.size[1]} {n // 1024:5d} KB')
    print('all', total // 1024, 'KB'); total = 0
    for name, q in SIZES.items():
        im = Image.open(f'{OUT}/{name}.png').convert('RGBA'); w, h = im.size; two = Image.new('RGB', (w * 2, h)); two.paste(im.convert('RGB'), (0, 0)); two.paste(im.getchannel('A').convert('RGB'), (w, 0))
        f = os.path.join(HERE, '..', 'ios', 'Prally', 'Art', f'{name}.webp'); os.makedirs(os.path.dirname(f), exist_ok=True); two.save(f, 'WEBP', quality=q, method=6, lossless=q == 100); total += os.path.getsize(f)
    shutil.copy(os.path.join(HERE, '..', 'assets', 'models.bin'), os.path.join(HERE, '..', 'ios', 'Prally', 'Art')); print('for iPhone', total // 1024, 'KB')


main()
