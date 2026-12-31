#!/bin/sh
# sign.sh IN OUT.ipa [PROFILE] : signs the iPhone app with Apple's codesign and packs it. IN is an .ipa or a built .app.
# Runs on a Mac.
#
# To run on an iPhone the app needs a certificate and a provisioning profile from an Apple developer account:
#   SIGN_AS="Apple Development: Your Name (ABCDE12345)" sh ios/sign.sh prally-ios.ipa mine.ipa mine.mobileprovision
# BUNDLE_ID changes the app's id, for a profile that was made for another one.
#
# Without them the app gets an ad hoc signature. It seals the contents, but names nobody, and an ordinary iPhone refuses it.
set -eu
IN=$1; OUT=$2; PROFILE=${3:-}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
case $IN in
    *.ipa) unzip -q "$IN" -d "$T" ;;
    *) mkdir "$T/Payload"; cp -R "$IN" "$T/Payload/" ;;
esac
APP=$(ls -d "$T"/Payload/*.app)
if [ -n "${BUNDLE_ID:-}" ]; then plutil -replace CFBundleIdentifier -string "$BUNDLE_ID" "$APP/Info.plist"; fi

if [ -n "$PROFILE" ]; then
    [ -n "${SIGN_AS:-}" ] || { echo "Say which certificate to use: SIGN_AS=... . These are in your keychain:"; security find-identity -v -p codesigning; exit 1; }
    cp "$PROFILE" "$APP/embedded.mobileprovision"
    # The app may ask for what the profile allows, under its own full name.
    security cms -D -i "$PROFILE" > "$T/profile.plist"
    plutil -extract Entitlements xml1 -o "$T/allowed.plist" "$T/profile.plist"
    TEAM=$(plutil -extract TeamIdentifier.0 raw "$T/profile.plist")
    ID=$(plutil -extract CFBundleIdentifier raw "$APP/Info.plist")
    plutil -replace application-identifier -string "$TEAM.$ID" "$T/allowed.plist"
    codesign --force --sign "$SIGN_AS" --entitlements "$T/allowed.plist" "$APP"
else
    codesign --force --sign - "$APP"
fi
codesign --verify --strict --verbose=2 "$APP"
codesign --display --verbose=2 "$APP"

rm -f "$OUT"
FULL=$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")
(cd "$T" && zip -qry "$FULL" Payload)
echo "signed: $OUT"
