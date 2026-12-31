#!/bin/sh
# simulator.sh APP FOLDER : installs the app in an iPhone simulator, lets it run, checks that it is still alive and takes pictures.
# The last one is also saved as iphone-simulator.jpg, small enough to look at on GitHub.
set -eu
APP=$1; OUT=$2; ID=com.clicko.prally
mkdir -p "$OUT"
PHONE=$(xcrun simctl list devices available | grep -E '^ +iPhone' | head -1 | grep -oE '[0-9A-F]{8}-[0-9A-F-]{27}')
xcrun simctl list devices available | grep "$PHONE"
xcrun simctl bootstatus "$PHONE" -b
xcrun simctl install "$PHONE" "$APP"
xcrun simctl launch --stdout="$PWD/$OUT/output.txt" --stderr="$PWD/$OUT/errors.txt" "$PHONE" "$ID"
for n in 1 2 3; do
    sleep 15
    xcrun simctl io "$PHONE" screenshot "$OUT/title-$n.png"
done
sips -s format jpeg -s formatOptions 80 -Z 1600 "$OUT/title-3.png" --out iphone-simulator.jpg
if ! xcrun simctl spawn "$PHONE" launchctl list | grep -q "$ID"; then
    echo "::error::The app stopped by itself"
    cat "$OUT/errors.txt" || true
    find "$HOME/Library/Logs/DiagnosticReports" -name '*Prally*' -exec cat {} + 2>/dev/null | head -120 || true
    exit 1
fi
xcrun simctl shutdown "$PHONE"
