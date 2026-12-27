import struct, sys
p = sys.argv[1]
d = open(p,'rb').read()
print("file:", p, "size:", len(d))
magic = d[:8]
print("magic:", magic)
ks, ks2 = struct.unpack_from('<II', d, 8)
rs, rs2 = struct.unpack_from('<II', d, 16)
ps, ps2 = struct.unpack_from('<II', d, 24)
print("kernel_size=%d page_size=%d" % (ks, ps))
print("ramdisk_size=%d second_size=%d" % (rs, rs2))
print("page_size=%d" % (ps))
print("dt_size=%d" % struct.unpack_from('<I', d, 40)[0])
# v2 header fields
if len(d) > 72:
    print("name:", d[48:48+16].rstrip(b'\x00'))
    cmd = d[64:64+512].split(b'\x00')[0]
    print("cmdline:", cmd[:200])
