#!/bin/sh
# simulator.sh APP FOLDER SITE : runs the app in an iPhone simulator, checks that it stays alive and takes pictures. Then opens
# the browser version in the same phone's Safari. The last picture of each is also saved as iphone-simulator.jpg and
# iphone-safari.jpg, small enough to look at on GitHub.
set -eu
APP=$1; OUT=$2; SITE=$3; ID=com.clicko.prally
mkdir -p "$OUT"
PHONE=$(xcrun simctl list devices available | grep -E '^ +iPhone' | head -1 | grep -oE '[0-9A-F]{8}-[0-9A-F-]{27}')
xcrun simctl list devices available | grep "$PHONE"
xcrun simctl bootstatus "$PHONE" -b
small() { sips -s format jpeg -s formatOptions 80 -Z 1600 "$1" --out "$2"; }

xcrun simctl install "$PHONE" "$APP"
xcrun simctl launch --stdout="$PWD/$OUT/output.txt" --stderr="$PWD/$OUT/errors.txt" "$PHONE" "$ID"
for n in 1 2 3; do
    sleep 15
    xcrun simctl io "$PHONE" screenshot "$OUT/title-$n.png"
done
small "$OUT/title-3.png" iphone-simulator.jpg
if ! xcrun simctl spawn "$PHONE" launchctl list | grep -q "$ID"; then
    echo "::error::The app stopped by itself"
    cat "$OUT/errors.txt" || true
    find "$HOME/Library/Logs/DiagnosticReports" -name '*Prally*' -exec cat {} + 2>/dev/null | head -120 || true
    exit 1
fi
xcrun simctl terminate "$PHONE" "$ID"

python3 -m http.server 8765 --bind 127.0.0.1 --directory "$SITE" &
SERVER=$!
xcrun simctl openurl "$PHONE" http://127.0.0.1:8765/
for n in 1 2; do
    sleep 60
    xcrun simctl io "$PHONE" screenshot "$OUT/safari-$n.png"
done
kill "$SERVER"
small "$OUT/safari-2.png" iphone-safari.jpg
xcrun simctl shutdown "$PHONE"
