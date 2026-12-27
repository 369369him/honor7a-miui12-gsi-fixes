"""Rebuild a boot image's ramdisk, replacing one file and preserving every other byte.

Usage:
    python repack_ramdisk.py <in_boot.img> <out_boot.img> <file_in_ramdisk> <replacement_file>
"""
import struct, sys, os, zlib, io, gzip

CPIO_MAGIC = b'070701'
HDR = 110


def parse_boot(path):
    """boot_img_hdr v0 layout (EMUI8):
       0  magic[8]
       8  kernel_size, kernel_addr, ramdisk_size, ramdisk_addr,
          second_size, second_addr, tags_addr, page_size, dt_size, unused  (10 x u32 -> ends at 48)
       48 name[16]
       64 cmdline[512]
       576 extra_cmdline[1024]
       1600..page_size  padding
    """
    d = open(path, 'rb').read()
    if d[:8] != b'ANDROID!':
        raise SystemExit("%s: not an Android boot image" % path)
    (ks, ka, rs, ra, ss, sa, ta, ps, dts, unused) = struct.unpack_from('<10I', d, 8)
    return dict(data=d, size=len(d),
                kernel_size=ks, kernel_addr=ka,
                ramdisk_size=rs, ramdisk_addr=ra,
                second_size=ss, second_addr=sa,
                tags_addr=ta, page_size=ps, dt_size=dts,
                unused=unused,
                name=d[48:64], cmdline=d[64:576],
                extra=d[576:1600],
                hdr_rest=d[1600:ps])


def gunzip(blob):
    dobj = zlib.decompressobj(16 + zlib.MAX_WBITS)
    return dobj.decompress(blob) + dobj.flush()


def parse_cpio_raw(blob):
    """Entries keep their raw 110-byte header so a no-op rebuild is byte-identical."""
    entries = []
    pos = 0
    n = len(blob)
    while pos + HDR <= n:
        if blob[pos:pos + 6] != CPIO_MAGIC:
            break
        rawhdr = blob[pos:pos + HDR]
        vals = [int(rawhdr[6 + 8 * k: 6 + 8 * (k + 1)], 16) for k in range(13)]
        filesize, namesize = vals[6], vals[11]
        name_start = pos + HDR
        name_end = name_start + namesize
        if name_end > n:
            break
        name = blob[name_start:name_end - 1].decode('utf-8', 'replace')
        pos = (name_end + 3) & ~3
        data = blob[pos:pos + filesize]
        pos = (pos + filesize + 3) & ~3
        entries.append(dict(rawhdr=rawhdr, vals=vals, namesize=namesize,
                            name=name, data=data, trailer=(name == 'TRAILER!!!')))
        if name == 'TRAILER!!!':
            break
    return entries


def build_cpio(entries):
    out = bytearray()
    for e in entries:
        hdr = bytearray(e['rawhdr'])
        want = len(e['data'])
        field = hdr[6 + 8 * 6: 6 + 8 * 7]
        if int(field, 16) != want:
            # preserve the original hex letter case so nothing else shifts
            txt = b'%08X' % want if field != field.lower() else b'%08x' % want
            hdr[6 + 8 * 6: 6 + 8 * 7] = txt
        out += bytes(hdr)
        out += e['name'].encode('utf-8') + b'\x00'
        while len(out) % 4:
            out += b'\x00'
        out += e['data']
        while len(out) % 4:
            out += b'\x00'
    return bytes(out)


def main():
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    src, dst, target, repl = sys.argv[1:5]
    h = parse_boot(src)
    ps = h['page_size']
    off = (1 + (h['kernel_size'] + ps - 1) // ps) * ps
    blob = h['data'][off:off + h['ramdisk_size']]
    raw = gunzip(blob)
    print("cpio in: %d bytes" % len(raw))

    entries = parse_cpio_raw(raw)
    print("entries: %d (incl. trailer)" % len(entries))

    newdata = open(repl, 'rb').read()
    hit = 0
    for e in entries:
        if e['name'] == target and not e['trailer']:
            print("replacing %s: %d -> %d bytes" % (target, len(e['data']), len(newdata)))
            e['data'] = newdata
            hit += 1
    if hit != 1:
        raise SystemExit("target %r found %d times (expected 1)" % (target, hit))

    newraw = build_cpio(entries)
    print("cpio out: %d bytes (delta %+d)" % (len(newraw), len(newraw) - len(raw)))

    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as gz:
        gz.write(newraw)
    newgz = buf.getvalue()
    print("gzip out: %d bytes (was %d, delta %+d)" % (len(newgz), len(blob), len(newgz) - len(blob)))

    if off + len(newgz) > h['size']:
        raise SystemExit("new ramdisk does not fit in the partition")
    if h['second_size'] or h['dt_size']:
        raise SystemExit("second/dt payloads not supported by this tool")

    hdr = bytearray(b'ANDROID!')
    hdr += struct.pack('<10I', h['kernel_size'], h['kernel_addr'],
                       len(newgz), h['ramdisk_addr'],
                       h['second_size'], h['second_addr'],
                       h['tags_addr'], ps, h['dt_size'], h['unused'])
    hdr += h['name']
    hdr += h['cmdline']
    hdr += h['extra']
    hdr += h['hdr_rest']
    while len(hdr) < ps:
        hdr += b'\x00'
    hdr = bytes(hdr[:ps])

    # header must match the source byte-for-byte except the ramdisk_size field
    orig_hdr = h['data'][:ps]
    if hdr[:16] != orig_hdr[:16] or hdr[20:] != orig_hdr[20:]:
        raise SystemExit("header mismatch outside ramdisk_size field")

    img = bytearray(hdr)
    img += newgz
    while len(img) % ps:
        img += b'\x00'
    while len(img) < h['size']:
        img += b'\x00'
    img = bytes(img[:h['size']])

    open(dst, 'wb').write(img)
    print("wrote %s  %d bytes" % (dst, len(img)))


if __name__ == '__main__':
    main()
