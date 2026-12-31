#!/bin/sh
# Makes every sound in the game from the recordings beside this file: assets/sounds.bin, assets/music.bin, web/music/*.mp3
# and game/sounds.blood. Needs Python with numpy and scipy, and ffmpeg. Only needed to change the sounds.
set -e
cd "$(dirname "$0")"
export PRALLY_SOUND="${PRALLY_SOUND:-/tmp/prally-sound}"
python3 effects.py
python3 pack.py
mkdir -p ../ios/Prally/Art && cp ../assets/sounds.bin ../assets/music.bin ../ios/Prally/Art/
