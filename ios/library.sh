#!/bin/sh
# Xcode runs this before compiling: it turns the game into libprally.a for the phone or the simulator.
# With PRALLY_LIBRARY, a folder filled by library-linux.sh, it takes the finished library from there and needs no Blood.
set -eu
export PATH="$HOME/.blood/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$SRCROOT/.."
case "$PLATFORM_NAME" in
    iphonesimulator) target=ios-sim-arm64 ;;
    iphoneos) target=ios-arm64 ;;
    *) echo "error: Prally builds for iPhone and iPad, not $PLATFORM_NAME"; exit 1 ;;
esac
if [ -n "${PRALLY_LIBRARY:-}" ]; then
    cp "$PRALLY_LIBRARY/$PLATFORM_NAME.a" "$DERIVED_FILE_DIR/libprally.a"
else
    command -v blood >/dev/null || { echo "error: Blood is not installed. See README.md"; exit 1; }
    # Xcode's own settings would confuse the compiler Blood calls.
    env -u SDKROOT -u IPHONEOS_DEPLOYMENT_TARGET -u LD -u CC \
        blood build prallyhost --release --emit staticlib --target "$target" -o "$DERIVED_FILE_DIR/libprally.a"
fi

# The licences of everything inside go into the app too.
BUNDLE="$TARGET_BUILD_DIR/$UNLOCALIZED_RESOURCES_FOLDER_PATH"
mkdir -p "$BUNDLE" && cp LICENSE CREDITS.md THIRD-PARTY-NOTICES.md "$BUNDLE/"
