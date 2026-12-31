#!/bin/sh
# Makes all the art again, then the files the game loads: assets/, ios/Prally/Art, game/models.blood and game/type.blood.
# Everything is modelled and painted by the scripts in this folder, except the animals and the tall things that move: those
# come from Sketchfab, sit in animals/ and fair/ and are only simplified here. CREDITS.md names their authors.
# Needs Python 3.13 with: pip install bpy numpy scipy pillow playwright && playwright install chromium
# Run one line by itself after a small change. The first line takes ten minutes or more, the rest a few.
set -eu
cd "$(dirname "$0")"
python3 ground.py grass,meadow,dirt,rough,rock 1024 40
python3 foliage.py all
python3 livery.py
python3 animals.py
python3 water.py
python3 swatches.py all
# After swatches.py: these keep the places of their colours on that sheet.
python3 fair.py
python3 sprites.py
python3 hud.py
python3 pack.py
python3 pictures.py
