"""Unpack an Android boot image's ramdisk (gzip + newc cpio) purely in Python.

Usage:
    python unpack_ramdisk.py <boot.img> <outdir>
    python unpack_ramdisk.py --list <boot.img>
"""
import struct, sys, os, gzip, zlib, io

def parse_boot(path):
    d = open(path, 'rb').read()
    if d[:8] != b'ANDROID!':
        raise SystemExit("%s: not an Android boot image" % path)
    ks, ka, rs, ra, ss, sa, ta, ps, dts = struct.unpack_from('<9I', d, 8)
    name = d[48:64].rstrip(b'\x00').decode('latin1')
    cmd = d[64:64 + 512].split(b'\x00')[0].decode('latin1')
    off = (1 + (ks + ps - 1) // ps) * ps
    return dict(data=d, size=len(d), kernel_size=ks, ramdisk_size=rs,
                second_size=ss, page_size=ps, dt_size=dts,
                name=name, cmdline=cmd, ramdisk_off=off)

def gunzip(blob):
    """Decompress gzip stream; tolerate truncation (return what we can)."""
    out = bytearray()
    try:
        dobj = zlib.decompressobj(16 + zlib.MAX_WBITS)
        out += dobj.decompress(blob)
        try:
            out += dobj.flush()
        except Exception:
            pass
    except Exception:
        # fall back to raw deflate at every plausible offset
        for off in range(0, min(len(blob), 64)):
            try:
                dobj = zlib.decompressobj(-zlib.MAX_WBITS)
                out = bytearray(dobj.decompress(blob[off:]))
                break
            except Exception:
                continue
    return bytes(out)

CPIO_MAGIC = b'070701'

def parse_cpio(blob):
    """Yield (name, mode, size, data) for a newc cpio archive."""
    pos = 0
    n = len(blob)
    while pos + 110 <= n:
        if blob[pos:pos + 6] != CPIO_MAGIC:
            break
        def h(k):
            return int(blob[pos + 6 + 8 * k: pos + 6 + 8 * (k + 1)], 16)
        ino, mode, uid, gid, nlink, mtime = h(0), h(1), h(2), h(3), h(4), h(5)
        filesize, devmajor, devminor, rdevmajor, rdevminor = h(6), h(7), h(8), h(9), h(10)
        namesize = h(11)
        chksum = h(12)
        hdrlen = 110
        name_start = pos + hdrlen
        name_end = name_start + namesize
        if name_end > n:
            break
        name = blob[name_start:name_end - 1].decode('utf-8', 'replace')
        pos = name_end
        pos = (pos + 3) & ~3
        data = blob[pos:pos + filesize]
        pos += filesize
        pos = (pos + 3) & ~3
        if name == 'TRAILER!!!':
            break
        yield name, mode, uid, gid, filesize, data

def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    h = parse_boot(path)
    off = h['ramdisk_off']
    blob = h['data'][off:off + h['ramdisk_size']]
    print("== %s" % path)
    print("   size=%d page_size=%d kernel_size=%d ramdisk_size=%d" %
          (h['size'], h['page_size'], h['kernel_size'], h['ramdisk_size']))
    print("   ramdisk_off=%d available=%d need=%d %s" %
          (off, h['size'] - off, h['ramdisk_size'],
           'OK' if h['size'] - off >= h['ramdisk_size'] else 'TRUNCATED'))
    print("   magic=%s cmdline=%.120s" % (blob[:4].hex(), h['cmdline']))

    raw = gunzip(blob)
    print("   cpio bytes=%d" % len(raw))

    if sys.argv[1] == '--list' or (len(sys.argv) > 2 and sys.argv[2] == '--list'):
        pass

    outdir = sys.argv[2] if len(sys.argv) > 2 else None
    entries = list(parse_cpio(raw))
    print("   entries=%d" % len(entries))
    if outdir == '--list':
        for name, mode, uid, gid, size, data in entries:
            kind = 'd' if (mode & 0o170000) == 0o040000 else ('l' if (mode & 0o170000) == 0o120000 else '-')
            print("   %s %6o %8d  %s" % (kind, mode & 0o7777, size, name))
        return
    if not outdir:
        return
    os.makedirs(outdir, exist_ok=True)
    root = os.path.abspath(outdir)
    for name, mode, uid, gid, size, data in entries:
        target = os.path.abspath(os.path.join(root, name))
        if not (target == root or target.startswith(root + os.sep)):
            continue
        if (mode & 0o170000) == 0o040000:
            os.makedirs(target, exist_ok=True)
        elif (mode & 0o170000) == 0o120000:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            try:
                if os.path.lexists(target):
                    os.remove(target)
                os.symlink(data.rstrip(b'\x00').decode('utf-8', 'replace'), target)
            except Exception as e:
                print("   symlink fail %s: %s" % (name, e))
        else:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'wb') as f:
                f.write(data)
            try:
                os.chmod(target, mode & 0o7777)
            except Exception:
                pass
    print("   extracted to %s" % outdir)

if __name__ == '__main__':
    main()
