#!/bin/sh
# Compiles the game to android/build/lib/arm64-v8a/libprally.so.
# With ANDROID_NDK_HOME set it uses Google's kit. Without it, any LLVM 16 or newer with ld.lld is enough.
set -eu
cd "$(dirname "$0")/../.."
BLOOD=${BLOOD:-blood}
OUT=$PWD/android/build/lib/arm64-v8a
mkdir -p "$OUT"
build() { "$BLOOD" build prallydroid.main --emit cdylib --target android-arm64 -o "$OUT/libprally.so"; }
if [ -n "${ANDROID_NDK_HOME:-}" ]; then build; exit; fi

# Homebrew keeps its LLVM off the PATH, and Apple's own clang does not match any ld.lld.
for brew in /opt/homebrew/opt/llvm/bin /opt/homebrew/opt/lld/bin; do [ -d "$brew" ] && PATH="$brew:$PATH"; done
CLANG=$(command -v "${CLANG:-clang}")
LLD=$(command -v "${LLD:-ld.lld}")
KIT=$PWD/android/build/kit
rm -rf "$KIT"; mkdir -p "$KIT"
FOR=--target=aarch64-linux-android28
"$CLANG" $FOR -O2 -fPIC -ffreestanding -mno-outline-atomics -c android/native/start.c -o "$KIT/crtbegin_so.o"
"$CLANG" $FOR -x c -c /dev/null -o "$KIT/crtend_so.o"
"$CLANG" $FOR -x c -c /dev/null -o "$KIT/none.o"
printf '!<arch>\n' > "$KIT/libgcc.a"
# One empty stand-in for each system library, holding only the names in imports.txt.
for lib in libc libdl libm libGLESv3 libaaudio; do
    awk -v lib="$lib:" '$1 == lib { for (i = 2; i <= NF; i++) if (substr($i, 1, 1) == "*") print "int " substr($i, 2) ";"; else print "void " $i "(void) {}" }' android/native/imports.txt > "$KIT/$lib.c"
    "$CLANG" $FOR -w -ffreestanding -fno-builtin -shared -nostdlib --ld-path="$LLD" -Wl,-soname,$lib.so "$KIT/$lib.c" -o "$KIT/$lib.so"
done
printf '#!/bin/sh\nexec "%s" -B"%s" -L"%s" -Wno-unused-command-line-argument "$@"\n' "$CLANG" "$KIT" "$KIT" > "$KIT/clang"
printf '#!/bin/sh\nexec "%s" "$@"\n' "$LLD" > "$KIT/ld.lld"
chmod +x "$KIT/clang" "$KIT/ld.lld"
BLOOD_CC="$KIT/clang" build
