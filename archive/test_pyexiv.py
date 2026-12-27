# test_jpeg_header_transplant.py

from pathlib import Path
import hashlib
import pyexiv2

SRC = "source.jpg"
DST = "destination.jpg"

HEADER = 65536


def md5(data):
    return hashlib.md5(data).hexdigest()


print("=" * 80)
print("REFERENCE BUILD")

src_full = Path(SRC).read_bytes()
dst_full = Path(DST).read_bytes()

src = pyexiv2.ImageData(src_full)
dst = pyexiv2.ImageData(dst_full)

dst.modify_exif(src.read_exif())
dst.modify_iptc(src.read_iptc())
dst.modify_xmp(src.read_xmp())

reference = dst.get_bytes()

Path("reference.jpg").write_bytes(reference)

src.close()
dst.close()

print("REFERENCE SIZE:", len(reference))

print("=" * 80)
print("HEADER BUILD")

src = pyexiv2.ImageData(src_full[:HEADER])
dst = pyexiv2.ImageData(dst_full[:HEADER])

dst.modify_exif(src.read_exif())
dst.modify_iptc(src.read_iptc())
dst.modify_xmp(src.read_xmp())

new_header = dst.get_bytes()

src.close()
dst.close()

print("HEADER SIZE:", len(new_header))

print("=" * 80)
print("ASSEMBLE")

manual = new_header + dst_full[HEADER:]

Path("manual.jpg").write_bytes(manual)

print("MANUAL SIZE:", len(manual))

print("=" * 80)
print("VERIFY")

try:
    img = pyexiv2.ImageData(manual)

    print("EXIF:", len(img.read_exif()))
    print("IPTC:", len(img.read_iptc()))
    print("XMP :", len(img.read_xmp()))

    img.close()

    print("VERIFY OK")

except Exception as e:
    print("VERIFY FAIL")
    print(e)

print("=" * 80)
print("COMPARE")

print("REF MD5    :", md5(reference))
print("MANUAL MD5 :", md5(manual))

if reference == manual:
    print("IDENTICAL: YES")
else:
    print("IDENTICAL: NO")

    limit = min(len(reference), len(manual))

    first = None

    for i in range(limit):
        if reference[i] != manual[i]:
            first = i
            break

    print("FIRST DIFF:", first)

    tail_equal = (
        reference[HEADER:] ==
        manual[HEADER:]
    )

    print("TAIL EQUAL:", tail_equal)

print("=" * 80)
print("DONE")