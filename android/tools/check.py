"""Checks a finished APK for the things a phone refuses to install: check.py APK. Stops the build if one is wrong."""
import struct, sys, zipfile

path = sys.argv[1]
raw = open(path, 'rb').read()
wrong = []


def need(ok, words):
    if not ok: wrong.append(words)


with zipfile.ZipFile(path) as z:
    need(z.testzip() is None, 'a damaged file inside')
    names = z.namelist()
    need(len(names) == len(set(names)), 'the same name twice')
    for must in ('AndroidManifest.xml', 'classes.dex', 'resources.arsc', 'lib/arm64-v8a/libprally.so', 'assets/sounds.bin', 'assets/music.bin'): need(must in names, f'{must} is missing')
    for i in z.infolist():
        name, extra = struct.unpack('<HH', raw[i.header_offset + 26:i.header_offset + 30])
        start = i.header_offset + 30 + name + extra
        plain = i.compress_type == zipfile.ZIP_STORED
        if i.filename in ('assets/sounds.bin', 'assets/music.bin'): need(plain, f'{i.filename} is compressed, so the game could not read it')
        if i.filename == 'resources.arsc': need(plain and start % 4 == 0, 'resources.arsc must be uncompressed and start on a multiple of 4')
        if i.filename.endswith('.so'):
            # Android runs the library straight from the APK, so it has to start on a memory page. Pages are 4 or 16 KB.
            need(plain, f'{i.filename} is compressed')
            need(start % 16384 == 0, f'{i.filename} starts {start % 16384} bytes past a 16 KB page')
            lib = raw[start:start + i.file_size]
            at, size, count = struct.unpack('<Q', lib[32:40])[0], *struct.unpack('<HH', lib[54:58])
            for k in range(count):
                head = lib[at + k * size:at + (k + 1) * size]
                if struct.unpack('<I', head[:4])[0] == 1: need(struct.unpack('<Q', head[48:56])[0] % 16384 == 0, f'{i.filename} is linked for small pages')
need(b'APK Sig Block 42' in raw, 'no signature')

if wrong: sys.exit('This APK would not install:\n  ' + '\n  '.join(wrong))
print('checked: ready to install')
