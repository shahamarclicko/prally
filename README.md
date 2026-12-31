# Prally

A 3D combat racer for phones, seen from above: three laps, three rivals, rockets, mines, turbo and a lot of mud.
Written from scratch in [Blood](https://blood-lang.org), with no game engine. One game, and three thin shells that run it on
Android, iPhone and in a browser.

**[Play it in your browser](https://shahamarclicko.github.io/prally/)**, on a computer or a phone. There is nothing to install.

![Three rally cars splash through a river that runs over the road. White water falls over its lower edge.](docs/ford.jpg)

| ![Cows graze behind a fence beside the road](docs/meadow.jpg) | ![A red arched bridge over a river](docs/bridge.jpg) | ![A windmill in a field of mustard](docs/windmill.jpg) | ![A Ferris wheel beside a road of red earth](docs/wheel.jpg) |
|---|---|---|---|

**This is an early version:** one car and one track. There is no shop or career yet, and the only things it remembers are your
camera, music and sound choices.

## Play it

The quickest way is **[in your browser](https://shahamarclicko.github.io/prally/)**. On a phone, choose "Add to Home Screen" in the
browser's menu: then it opens full screen, like an app. That is also the easiest way to play on an iPhone.

The apps are on the [releases page](https://github.com/shahamarclicko/prally/releases/latest).

| | How |
|---|---|
| **Android** | Copy `prally-android.apk` to a 64-bit phone with Android 9 or newer and open it. |
| **iPhone** | iPhones only open apps signed with an Apple certificate. `prally-ios.ipa` has an ad hoc signature, so sign it with your own: see the top of [`ios/sign.sh`](ios/sign.sh), or use a sideloading tool. Easier: open `ios/Prally.xcodeproj` in Xcode with your own Apple ID and press Run. Needs iOS 17.4 or newer. |
| **Without internet** | Download `prally-web.html` and open it in a browser. |

On a phone, put your thumb on the arrows to steer; the car accelerates by itself.
On a computer: left and right arrows steer, down brakes, up is turbo, Space rocket, M mine, C camera, N music, B sound effects,
P pause, Enter start.

The title and pause screens have switches for music, sound effects and the camera. **Follows the road** turns gently with the
road and never with your steering. **North up** never turns at all.

## Build it

> Blood is early pre-alpha. This project is pinned to **0.0.28**; do not update it casually, because new versions break code.

Install Blood 0.0.28 (macOS 15+ on Apple silicon, or Linux):

```sh
curl -fsSL https://blood-lang.org/install.sh -o install.sh && sh install.sh --version 0.0.28
export PATH="$HOME/.blood/bin:$PATH"
```

| Command | Makes | Also needs |
|---|---|---|
| `blood test` | runs the tests | |
| `./web/build.sh` | `web/dist/prally.html`, one file, and `web/dist/site`, the same for a web server | LLVM with lld (`brew install llvm lld`) |
| `./android/build.sh` | `android/build/prally.apk` | LLVM with lld, a JDK 17 or newer |
| Run in Xcode | the iPhone app | Xcode 16 or newer |
| `./art/make.sh` | all models and pictures again | see the top of that file |
| `./sound/make.sh` | all sounds and both tunes again | Python with numpy and scipy, ffmpeg |

The Android build needs no Android Studio and no NDK. It signs with a key it makes on your computer. To sign with your own,
set `PRALLY_KEY` (a PKCS12 file) and `PRALLY_KEY_PASSWORD`.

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
| `host/` | The plain C functions the iPhone and browser versions call. |
| `android/`, `ios/`, `web/` | One thin shell each: a screen, fingers, a buzz, and a drawing class that follows the game's list. |

## How it works

Every frame the game writes four short lists: the light and camera, which models stand where, loose triangles for smoke
and buttons, and the order to draw it all in. The shell copies them to the graphics chip and follows the order.
An average frame is about 66,000 triangles, plus 62,000 for shadows, and takes the game itself 0.08 ms on a desktop computer.

The river is a ribbon of corners laid along its own bends. Each corner knows how deep the water is, which way it runs and
how much white water there is, and `shaders/water.frag.glsl` moves the waves and foam along with the current. Cows and tube
men are single models too: the painter bends them, from three numbers that the game sends (`shaders/thing.vert.glsl`).

Sound works the same way. The game keeps a list of what has just begun to sound, thirteen sounds that go on (engines, skidding,
mud, river, crowd, countryside), and which tune plays. On phones the game's own mixer turns that into numbers for the
loudspeaker, on a separate thread. In the browser, Web Audio does the mixing.

If Blood stops being a good fit, only `game/` has to be rewritten; the shells, shaders and art stay.

## Not tested yet

- Neither app has run on a real phone. The Android app was installed and played in an Android 11 emulator, sound included. The
  iPhone app was built with Xcode 26 and started in Apple's simulator, where its title screen and the race behind it look
  right; nobody has steered a car there yet. How smoothly either runs on a real phone is unknown.
- Nobody has listened to the sound closely. It was checked with measurements and with a program that recognises sounds.
  Loudness and balance need a pair of ears.

If you try it on a phone, please [open an issue](https://github.com/shahamarclicko/prally/issues) and say which phone it was
and how smoothly it ran.

## Help out

Bug reports, ideas and pull requests are welcome. Run `blood check`, `blood test` and `blood lint` before you send a change;
GitHub runs them again and builds all three versions. [CLAUDE.md](CLAUDE.md) lists the rules the code follows. It is written
for AI coding tools, and useful to people too. Anything you add, code or art, has to be your own or under a licence that allows
commercial use, with a line in [CREDITS.md](CREDITS.md).

## Licence

Code and original art: [MIT](LICENSE). The animals, the moving landmarks, the recordings and the music are by others and keep
their own licences, all of which allow commercial use. Some of their makers **have to be named** wherever the game is
published: see [CREDITS.md](CREDITS.md). Software by others is in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
