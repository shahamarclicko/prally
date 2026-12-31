# Prally

A 3D combat racer for phones, seen from above, written in [Blood](https://blood-lang.org) with no game engine.
Three laps, three rivals, rockets, mines and turbo.

**This is still an early version:** one car and one track. There is no shop or career yet, and the only things it remembers
are your camera, music and sound choices.

> Blood is early pre-alpha. This project is pinned to **0.0.28**; do not update it casually, because new versions break code.

## Play it

| | How |
|---|---|
| **Android** | Copy `android/build/prally.apk` to a 64-bit phone with Android 9 or newer and open it. It installs over earlier versions. |
| **iPhone** | Open `ios/Prally.xcodeproj` in Xcode 16 or newer, choose your team under Signing, press Run. |
| **Computer** | Open `web/dist/prally.html`. |

On a phone, put your thumb on the arrows to steer; the car accelerates by itself.
On a computer: left and right arrows steer, down brakes, up is turbo, Space rocket, M mine, C camera, N music, B sound effects,
P pause, Enter start.

The title and pause screens have switches for music, sound effects and the camera. **Follows the road** turns gently with the
road and never with your steering. **North up** never turns at all.

## Build it

Install Blood 0.0.28 (macOS 15+ on Apple silicon, or Linux):

```sh
curl -fsSL https://blood-lang.org/install.sh -o install.sh && sh install.sh --version 0.0.28
export PATH="$HOME/.blood/bin:$PATH"
```

| Command | Makes | Also needs |
|---|---|---|
| `blood test` | runs the tests | |
| `./web/build.sh` | `web/dist/prally.html` | `brew install llvm lld` |
| `./android/build.sh` | `android/build/prally.apk` | `brew install llvm lld openjdk` |
| Run in Xcode | the iPhone app | Xcode 16 or newer |
| `./art/make.sh` | all models and pictures again | see the top of that file |
| `./sound/make.sh` | all sounds and both tunes again | Python with numpy and scipy, `brew install ffmpeg` |

The Android build needs no Android Studio. It signs with a throwaway test key, so make your own before publishing.

## Where things are

| Folder | What is in it |
|---|---|
| `game/` | The whole game: rules, driving, rivals, camera, and what is in the picture. Knows nothing about phones. |
| `game/car.blood` | How the car handles. **Start here to change the feel.** |
| `game/race.blood` | Laps, weapons, crates, rivals' decisions, damage, bumping into things. |
| `game/track.blood` | The circuit (`CONTROL` points, each with its height) and the racing line. |
| `game/plant.blood` | What stands beside the road, stretch by stretch. `landmarks` holds everything placed on purpose. |
| `game/going.blood` | Mud, stones and water on the road, and the last word on how far from it a car can get. |
| `game/land.blood` | The shape of the ground: ruts, ditches, slopes, fields and ponds. |
| `game/river.blood` | Where the river runs, its pools and stones, the bridge, and the moving water. |
| `game/fair.blood` | The tall things that move: big wheel, windmills, wind pumps, dancing tube men. Also the boats. |
| `game/animals.blood` | Cows that graze, look about and walk in their meadows, and the eagle in the sky. They never touch the race. |
| `game/sound.blood` | What is heard when: engines, gears, horns, animals, which tune plays. |
| `game/mixer.blood` | Adds all sounds up for the phone apps. |
| `game/view.blood` | Both cameras, touch buttons, pause. |
| `game/scene.blood`, `hud.blood` | The world, and everything on the glass. |
| `shaders/` | How surfaces look: light, shadows, clay, water, car paint. |
| `assets/` | Finished models, pictures and sounds. Made by `art/` and `sound/`. |
| `art/` | Scripts that model and paint everything. All original, except the animals and the tall things that move. |
| `sound/` | Recordings, and the scripts that cut, clean and level them. `LEVEL` in `pack.py` sets how loud each one is. |
| `CREDITS.md` | Who made the animals, the moving things, the recordings and the music, and **which of them have to be named** when you publish. |
| `host/` | The plain C functions the iPhone and browser versions call. |
| `android/`, `ios/`, `web/` | One thin shell each: a screen, fingers, a buzz, and a drawing class that follows the game's list. |

## How it works

Every frame the game writes four short lists: the light and camera, which models stand where, loose triangles for smoke
and buttons, and the order to draw it all in. The shell copies them to the graphics chip and follows the order.
An average frame is about 66,000 triangles, plus 62,000 for shadows, and takes the game itself 0.08 ms.

The river is a ribbon of corners laid along its own bends. Each corner knows how deep the water is, which way it runs and
how much white water there is, and `shaders/water.frag.glsl` moves the waves and foam along with the current. Cows and tube
men are single models too: the painter bends them, from three numbers that the game sends (`shaders/thing.vert.glsl`).

Sound works the same way. The game keeps a list of what has just begun to sound, thirteen sounds that go on (engines, skidding,
mud, river, crowd, countryside), and which tune plays. On phones the game's own mixer turns that into numbers for the loudspeaker, on a
separate thread. In the browser, Web Audio does the mixing.

If Blood stops being a good fit, only `game/` has to be rewritten; the shells, shaders and art stay.

## Not tested yet

- Neither app has run on a real phone. The Android app was installed and played in an Android 11 emulator, sound included. Its real speed is unknown.
- Nobody has listened to the sound yet. It was checked with measurements and with a program that recognises sounds. Loudness and balance need a pair of ears.
- The iPhone app has never been built in Xcode. Its Swift and Metal code were checked against stand-ins for Apple's libraries.
- `android/build.sh` has only run on Linux.
# prally
