#!/bin/sh
# Builds android/build/prally.apk, ready to install on a phone. Needs Blood, LLVM (clang and ld.lld) and a JDK 17+.
# The Android tools are open-source ones from Google's Maven, fetched once into android/build/tools.
set -eu
cd "$(dirname "$0")/.."
B=$PWD/android/build; T=$B/tools; W=$B/work
mkdir -p "$T"; rm -rf "$W"; mkdir -p "$W/classes" "$W/apk/assets"

case $(uname -s) in Darwin) os=osx ;; *) os=linux ;; esac
GOOGLE=https://dl.google.com/dl/android/maven2/com/android/tools
get() { [ -s "$T/$1" ] || { echo "fetching $1"; curl -fsSL --retry 6 "$2" -o "$T/$1.part" && mv "$T/$1.part" "$T/$1"; }; }
get aapt2.jar "$GOOGLE/build/aapt2/9.5.3-16666295/aapt2-9.5.3-16666295-$os.jar"
get r8.jar "$GOOGLE/r8/9.6.3/r8-9.6.3.jar"
get apksig.jar "$GOOGLE/build/apksig/9.5.3/apksig-9.5.3.jar"
# Android's own classes and resources, to compile against. Not shipped in the app.
get android.jar "https://repo1.maven.org/maven2/org/robolectric/android-all/16-robolectric-13921718-2/android-all-16-robolectric-13921718-2.jar"
[ -x "$T/aapt2" ] || { (cd "$T" && jar xf aapt2.jar aapt2) && chmod +x "$T/aapt2"; }

sh android/native/library.sh
JDK=${JAVA_HOME:-$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java.home = //p')}
"$T/aapt2" compile --dir android/app/res -o "$W/res.zip"
"$T/aapt2" link -I "$T/android.jar" --manifest android/app/AndroidManifest.xml -o "$W/base.apk" "$W/res.zip"
javac -nowarn --release 11 -cp "$T/android.jar" -d "$W/classes" android/app/java/com/clicko/prally/*.java
java -cp "$T/r8.jar" com.android.tools.r8.D8 --release --min-api 28 --lib "$T/android.jar" --lib "$JDK" --output "$W/apk" "$W"/classes/com/clicko/prally/*.class
python3 shaders/build.py
cp assets/* LICENSE CREDITS.md THIRD-PARTY-NOTICES.md "$W/apk/assets/"
mkdir -p "$W/apk/lib/arm64-v8a" && cp "$B/lib/arm64-v8a/libprally.so" "$W/apk/lib/arm64-v8a/"
python3 android/tools/pack.py "$W/base.apk" "$W/apk" "$W/plain.apk"

# Signs with PRALLY_KEY, a PKCS12 file, and PRALLY_KEY_PASSWORD. Without them it makes a key for test installs on this computer.
# Android only installs an update over an older version if both were signed with the same key.
KEY=${PRALLY_KEY:-$B/test.p12}; WORD=${PRALLY_KEY_PASSWORD:-prally-test}
[ -f "$KEY" ] || keytool -genkeypair -keystore "$KEY" -storetype PKCS12 -storepass "$WORD" -alias test -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Prally test" >/dev/null 2>&1
java -cp "$T/apksig.jar" android/tools/Sign.java "$KEY" "$WORD" "$W/plain.apk" "$W/signed.apk"
# Only a file that passes becomes prally.apk.
python3 android/tools/check.py "$W/signed.apk"
mv "$W/signed.apk" "$B/prally.apk"
ls -l "$B/prally.apk"
