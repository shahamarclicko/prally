#!/bin/sh
# Xcode runs this before compiling: it turns the game into libprally.a for the phone or the simulator.
set -eu
export PATH="$HOME/.blood/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
command -v blood >/dev/null || { echo "error: Blood is not installed. See README.md"; exit 1; }
cd "$SRCROOT/.."
case "$PLATFORM_NAME" in
    iphonesimulator) target=ios-sim-arm64 ;;
    iphoneos) target=ios-arm64 ;;
    *) echo "error: Prally builds for iPhone and iPad, not $PLATFORM_NAME"; exit 1 ;;
esac
# Xcode's own settings would confuse the compiler Blood calls.
env -u SDKROOT -u IPHONEOS_DEPLOYMENT_TARGET -u LD -u CC \
    blood build prallyhost --release --emit staticlib --target "$target" -o "$DERIVED_FILE_DIR/libprally.a"

# The licences of everything inside go into the app too.
BUNDLE="$TARGET_BUILD_DIR/$UNLOCALIZED_RESOURCES_FOLDER_PATH"
mkdir -p "$BUNDLE" && cp LICENSE CREDITS.md THIRD-PARTY-NOTICES.md "$BUNDLE/"
