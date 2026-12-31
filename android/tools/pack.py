"""Adds files to a base APK: pack.py BASE FOLDER OUT. Libraries stay uncompressed on 16 KB boundaries, as Android needs.
The sounds stay uncompressed too, because the game reads them straight from the APK."""
# Signing moves things about. It keeps a file on its boundary only if the padding record says which boundary that is.
import pathlib, sys, zipfile

base, folder, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
entries = []
with zipfile.ZipFile(base) as z:
    for i in z.infolist():
        entries.append((i.filename, z.read(i), i.compress_type == zipfile.ZIP_STORED))
for p in sorted(folder.rglob('*')):
    if p.is_file():
        entries.append((p.relative_to(folder).as_posix(), p.read_bytes(), p.suffix in ('.so', '.webp', '.bin')))

with zipfile.ZipFile(out, 'w') as z:
    for name, data, plain in entries:
        info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_STORED if plain else zipfile.ZIP_DEFLATED
        if plain:
            step = 16384 if name.endswith('.so') else 4
            # The record: its own number, its length, the boundary, then zeros up to that boundary.
            start = z.fp.tell() + 30 + len(name.encode()) + 6
            gap = -start % step
            info.extra = b'\x35\xd9' + (gap + 2).to_bytes(2, 'little') + step.to_bytes(2, 'little') + bytes(gap)
        z.writestr(info, data)
