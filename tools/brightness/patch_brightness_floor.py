"""Second-pass brightness fix: enforce a visible minimum backlight for nonzero brightness.

Input is the already validated linear jar/dex (brightness >> 3 -> 0..255).
Only MiuiLightsService.brightnessToColor code units are changed in place:
  * brightness 0 still maps to black / backlight 0 (screen can truly turn off)
  * nonzero brightness below 32 maps to 32/255 (about 12.5%), so MIUI auto
    brightness lows (observed set=6) no longer render as physical backlight 0
  * brightness >= 256 keeps the existing linear mapping unchanged
  * other light IDs / BACKLIGHT_BIT values keep original raw behavior
No code size, register count, dex offsets, or jar entry metadata change.
"""
import hashlib, os, struct, zipfile, zlib
from loguru import logger
logger.remove()
from androguard.core.dex import DEX

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_JAR = os.path.join(HERE, "services_brightness.jar")
SRC_DEX = os.path.join(HERE, "services_classes_brightness.dex")
OUT_JAR = os.path.join(HERE, "services_brightness_floor.jar")
OUT_DEX = os.path.join(HERE, "services_classes_brightness_floor.dex")
raw = open(SRC_DEX, "rb").read()
dex = bytearray(raw)
d = DEX(raw)
target = None
for c in d.get_classes():
    if c.get_name() == "Lcom/android/server/lights/MiuiLightsService;":
        for m in c.get_methods():
            if m.get_name() == "brightnessToColor" and m.get_descriptor().replace(" ", "") == "(III)I":
                target = m
assert target is not None
co = target.get_code_off()
reg_sz, ins_sz, outs_sz, tries_sz, dbg_off, insns_sz = struct.unpack_from("<HHHHII", dex, co)
assert (reg_sz, ins_sz, outs_sz, tries_sz, insns_sz) == (6, 3, 2, 0, 61)
ioff = co + 16
w = list(struct.unpack_from("<61H", dex, ioff))
assert w[0] == 0x4001 and w[15] == 0x043b and w[16] == 0x001f  # move v0,v4 ; if-gez v4,+31
assert w[46:49] == [0x00e1, 0x0304, 0x0328]  # already patched shr-int/lit8 v0,v4,3 ; goto +3
assert w[49:51] == [0x00d5, 0x00ff] and w[51:61] == [0x0115,0xff00,0x02e0,0x1000,0x21b6,0x02e0,0x0800,0x21b6,0x10b6,0x000f]

# Dalvik if-gez branches when v4 >= 0 (signed). Nonnegative values go to
# the new checks at addr19; negative values fall through to return lastColor.
w[16] = 19 - 15                       # addr15 if-gez v4 -> addr19
# addr17: return v5 (negative brightness keeps original lastColor fallback)
w[17] = 0x050f
# addr18: nop padding to align next check at addr19
w[18] = 0x0000
# addr19: if-eqz v4, :pack(51) -- v0 is already 0; real zero stays backlight 0
w[19:21] = [0x0438, 51 - 19]
# addr21: shr-int/lit8 v0,v4,3
w[21:23] = [0x00e1, 0x0304]
# addr23: const/16 v1, 32
w[23:25] = [0x0113, 0x0020]
# addr25: if-ge v0,v1,:pack(51) -- values >=32 untouched
w[25:27] = [0x1035, 51 - 25]
# addr27: move v0,v1 (v0=32)
w[27] = 0x1001
# addr28: goto :pack(51)
w[28] = ((51 - 28) << 8) | 0x28
# addr29..45: unreachable padding, explicit nops
for i in range(29, 46):
    w[i] = 0x0000
struct.pack_into("<61H", dex, ioff, *w)
sig = hashlib.sha1(bytes(dex[32:])).digest()
dex[12:32] = sig
chk = zlib.adler32(bytes(dex[12:])) & 0xFFFFFFFF
struct.pack_into("<I", dex, 8, chk)
# Validate disassembly
d2 = DEX(bytes(dex))
found = None
for c in d2.get_classes():
    if c.get_name() == "Lcom/android/server/lights/MiuiLightsService;":
        for m in c.get_methods():
            if m.get_name() == "brightnessToColor":
                found = m
assert found is not None
text = [i.get_name() + " " + str(i.get_output()) for i in found.get_code().get_bc().get_instructions()]
for i, s in enumerate(text):
    print(f"  {i:2d} {s}")
assert any("if-eqz v4, +34" in s or "if-eqz v4, 34" in s or "if-eqz v4" in s for s in text)
assert any("const/16 v1, 32" in s for s in text)
assert any("if-ge v0, v1" in s for s in text)
diffs = [(i, raw[i], dex[i]) for i in range(len(dex)) if raw[i] != dex[i]]
print("DEX byte diffs", len(diffs), "code diffs", [(hex(i),hex(a),hex(b)) for i,a,b in diffs if i >= ioff and i < ioff+122])
# Rebuild jar, stored entries and metadata preserved from validated first-pass jar
z = zipfile.ZipFile(SRC_JAR); infos = z.infolist()
with zipfile.ZipFile(OUT_JAR, "w") as zo:
    for info in infos:
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_STORED
        zi.external_attr = info.external_attr; zi.internal_attr = info.internal_attr
        zi.create_system = info.create_system; zi.flag_bits = info.flag_bits
        data = bytes(dex) if info.filename == "classes.dex" else z.read(info.filename)
        zo.writestr(zi, data)
open(OUT_DEX, "wb").write(dex)
z2 = zipfile.ZipFile(OUT_JAR); assert z2.testzip() is None and z2.read("classes.dex") == bytes(dex)
for n in z.namelist():
    if n != "classes.dex": assert z2.read(n) == z.read(n), n
print("SRC_JAR SHA256", hashlib.sha256(open(SRC_JAR,"rb").read()).hexdigest())
print("OUT_JAR SHA256", hashlib.sha256(open(OUT_JAR,"rb").read()).hexdigest(), "size", os.path.getsize(OUT_JAR))
print("OUT_DEX SHA256", hashlib.sha256(bytes(dex)).hexdigest(), "adler32", hex(chk), "sha1", sig.hex())
