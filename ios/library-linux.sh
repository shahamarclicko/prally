#!/bin/sh
# library-linux.sh FOLDER : compiles the game for iPhone and for the simulator without a Mac: iphoneos.a and iphonesimulator.a.
# GitHub uses it because its free Macs with Apple's chips are scarce, and Blood runs on no other Mac. Needs Blood and LLVM 16+.
set -eu
mkdir -p "$1"; OUT=$(cd "$1" && pwd)
cd "$(dirname "$0")/.."
# Blood hands the finished pieces to Apple's libtool. LLVM has one that does the same.
[ -e /usr/bin/libtool ] || { echo "Do this first: sudo ln -s \"\$(command -v llvm-libtool-darwin || ls /usr/bin/llvm-libtool-darwin-* | tail -1)\" /usr/bin/libtool"; exit 1; }
# It also asks for Apple's kit. The game uses nothing from it, so an empty folder will do.
EMPTY=$(mktemp -d)
BLOOD_IOS_SDK=$EMPTY blood build prallyhost --release --emit staticlib --target ios-arm64 -o "$OUT/iphoneos.a"
BLOOD_IOS_SIMULATOR_SDK=$EMPTY blood build prallyhost --release --emit staticlib --target ios-sim-arm64 -o "$OUT/iphonesimulator.a"
rmdir "$EMPTY"
