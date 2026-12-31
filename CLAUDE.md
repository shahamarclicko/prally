# Prally

3D combat racer seen from above, in Blood 0.0.28, no game engine. README.md has the layout and build commands.

- **Blood is new and changes fast.** Before writing any, read `~/.blood/toolchains/v0.0.28/share/skill/SKILL.md`, then use `blood map --sig 'std.*word*'` and `blood guide TOPIC`. Do not guess its syntax from Rust.
- After each change: `blood check && blood test`. Before finishing: `blood lint`.
- `game/` stays free of platform code and host access. Shells in `android/`, `ios/` and `web/` hold no rules.
- The simulation runs in fixed steps of 1/120 s and must stay repeatable: use `g.rng`, never a clock. `pose.blood`, `view.blood` and `scene.blood` only affect the picture.
- **The player must always be able to follow their car.** The camera never turns with the steering, nothing may cover the car (`clear_view` in `shaders/light.glsl`), and buttons and scenery stay calmer than the cars. Tests in `prally_tests.blood` guard the camera.
- `Corner`, `Loose` (24 bytes), `Thing` (64), `Batch` (32) and the 64 light numbers are shared by `stage.blood`, the shaders, `Paint.java`, `Paint.swift` and `web/index.html`. Changing one means changing all. So does the order of looks in `shaders/build.py`.
- After editing `shaders/`: the web and Android builds pick it up; for iPhone run `python3 ios/shaders.py` (needs glslang and spirv-cross).
- In shaders avoid `pow` of a negative number and `smoothstep` with its edges reversed: both are undefined and break on some phones.
- Sound: rules call `cue` or `cue_at` (`game/sound.blood`) when something happens, `listen` sets the drones once a frame. Nothing about sound or animals may change a race, so both use `g.wild`, never `g.rng`.
- A `Game` belongs to the thread that opened it. A `Mixer` (and Android's `Speaker`) may be used from any thread, but only one call at a time: the shells hold a lock, and a second call would find nothing.
- `Cue` (16 bytes), `Drone` (12), the number of drones and the way sounds are packed are shared by `sound.blood`, `mixer.blood`, `sound/pack.py` and `web/index.html`.
- `game/sounds.blood`, `assets/sounds.bin`, `assets/music.bin` and `web/music/` are made by `sound/`. `game/models.blood`, `game/type.blood`, the rest of `assets/` and `ios/Prally/Art` are made by `art/`. Edit the scripts there, not the results. Pictures use the fourth channel for height or gloss, so they must be loaded without blending it into the colours.
- `game/bot_tests.blood` checks difficulty with a simulated player. Eight races are noisy, so measure with more before you tune. The difficulty is as it should be: if a change breaks it, retune the rivals to match, not the test.
- The APK build ends with `android/tools/check.py`, which rejects files Android would refuse to install. After changing how the APK is packed or signed, also install it in an emulator before handing it over.
- A new system function used on Android must be added to `android/native/imports.txt`, and must exist in Android 9.
- **Cows are scenery.** There are few of them (seen once or twice a lap), they are alive, and no car can ever hit them; the eagle appears at random in the sky. Cows stand in fenced meadows. `keep_in` (`going.blood`) stops every car at `t.edge`, and a test drives a car at every fence of the lap: keep both when you move anything.
- Scripted people and animals looked bad, so living or moving scenery starts from a real model with a free licence. Hot-air balloons, a carousel and people beside the road were considered and left out.
- **One idea per stretch of road, one or two landmarks each.** Variety, but never a mess.
- The road has its own height (`Node.z`): use `t.floor(x, y)` for whatever carries a car (ground or bridge) and `t.ground` for the land. Nothing may assume the road lies at 0.
- `CONTROL` points are named by number (`t.knot(k, past)`) in `plant.blood`, `going.blood` and `river.blood`. After adding or removing one, move those numbers too.
- Living models are bent in the vertex shader: `Thing.p` below 0 is a cow, below -50 a tube man. Never give another model a negative `p`.
- After changing a sheet's size in `art/` run `swatches.py`, `fair.py`, `pack.py` and `pictures.py`, in that order.
- Names, tracks and all other art are original. Do not copy those of other games. Anything taken from elsewhere needs a licence that allows commercial use and a line in `CREDITS.md`. The credits at the bottom of the title screen must stay.
