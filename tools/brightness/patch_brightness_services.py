"""Patch MIUI 12 services.jar brightnessToColor for Honor 7A / Huawei EMUI8 vendor.

Original (BACKLIGHT_BIT=11) returns raw 0..2047 brightness as if it were a color.
Huawei legacy lights.msm8937.so interprets color as ARGB and computes
(77*R + 150*G + 29*B) >> 8, causing sawtooth brightness.

Patch only MiuiLightsService.brightnessToColor:
  and-int/lit16 v0, v4, 4095   -> shr-int/lit8 v0, v4, #3   (11-bit -> 8-bit)
  goto +0x0c (return raw v0)   -> goto +0x03 (jump to existing ARGB packing)
Existing packing makes 0xFFvvvvvv gray, whose luminance is exactly v.
No size/register changes. Only 6 bytes in code item differ.
"""
import hashlib, os, struct, sys, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "device_baseline", "services.jar")
OUT = os.path.join(HERE, "services_brightness.jar")
OUT_DEX = os.path.join(HERE, "services_classes_brightness.dex")

from loguru import logger
logger.remove()
from androguard.core.dex import DEX

z = zipfile.ZipFile(SRC)
infos = z.infolist()
raw_dex = z.read("classes.dex")
dex = bytearray(raw_dex)
d = DEX(raw_dex)
target = None
for c in d.get_classes():
    if c.get_name() == "Lcom/android/server/lights/MiuiLightsService;":
        for m in c.get_methods():
            if m.get_name() == "brightnessToColor" and m.get_descriptor().replace(" ", "") == "(III)I":
                target = m
assert target is not None
co = target.get_code_off()
reg_sz, ins_sz, outs_sz, tries_sz, dbg_off, insns_sz = struct.unpack_from("<HHHHII", dex, co)
assert (reg_sz, ins_sz, outs_sz, tries_sz, insns_sz) == (6, 3, 2, 0, 61), (reg_sz, ins_sz, outs_sz, tries_sz, insns_sz)
insn_off = co + 16
words = struct.unpack_from("<%dH" % insns_sz, dex, insn_off)
assert words[46:49] == (0x40D5, 0x0FFF, 0x0C28), tuple(hex(x) for x in words[46:49])
# code units 46-47: shr-int/lit8 v0, v4, #3  (22b: AA=0 dest, BB=4 src, CC=3 literal)
# code unit 48: goto +3 (target = code unit 51, addr 102: existing ARGB pack)
struct.pack_into("<HHH", dex, insn_off + 46 * 2, 0x00E1, 0x0304, 0x0328)
sig = hashlib.sha1(bytes(dex[32:])).digest()
dex[12:32] = sig
chk = zlib.adler32(bytes(dex[12:])) & 0xFFFFFFFF
struct.pack_into("<I", dex, 8, chk)

# Validate parsed result and show method.
d2 = DEX(bytes(dex))
found = None
for c in d2.get_classes():
    if c.get_name() == "Lcom/android/server/lights/MiuiLightsService;":
        for m in c.get_methods():
            if m.get_name() == "brightnessToColor":
                found = m
assert found is not None
ins = list(found.get_code().get_bc().get_instructions())
text = [i.get_name() + " " + i.get_output() for i in ins]
print("VERIFY patched method:")
for i, s in enumerate(text):
    if i >= 20:
        print("  ", i, s)
assert any("shr-int/lit8 v0, v4, 3" in s for s in text), text[21]
assert any("goto +3" in s for s in text), text[22]
# Verify only intended words changed in dex (header checksum/sha1/signature plus 6 bytes).
diffs = [(i, raw_dex[i], dex[i]) for i in range(len(dex)) if raw_dex[i] != dex[i]]
print("DEX byte diffs:", len(diffs), "ranges:", [(hex(i), hex(a), hex(b)) for i, a, b in diffs if i >= 32])

# Rebuild jar with stored entries, preserving names/order/timestamps/attrs.
with zipfile.ZipFile(OUT, "w") as zo:
    for info in infos:
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_STORED
        zi.external_attr = info.external_attr
        zi.internal_attr = info.internal_attr
        zi.create_system = info.create_system
        zi.flag_bits = info.flag_bits
        data = bytes(dex) if info.filename == "classes.dex" else z.read(info.filename)
        zo.writestr(zi, data)
open(OUT_DEX, "wb").write(dex)
# Validate jar round trip
z2 = zipfile.ZipFile(OUT)
assert z2.testzip() is None
assert z2.read("classes.dex") == bytes(dex)
assert z2.read("classes2.dex") == z.read("classes2.dex")
print("SRC SHA256", hashlib.sha256(open(SRC, "rb").read()).hexdigest())
print("OUT SHA256", hashlib.sha256(open(OUT, "rb").read()).hexdigest(), "size", os.path.getsize(OUT))
print("DEX SHA256", hashlib.sha256(bytes(dex)).hexdigest(), "adler32", hex(chk), "sha1", sig.hex())
