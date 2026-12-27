"""Patch two IS_GLOBAL_BUILD gates in MiuiSettingsObserver so the power-key
shortcut observer/read run on this global GSI, while leaving the global ROM
flags and all other framework behavior unchanged.

Input: current services.jar (brightness-floor patched, SHA-256 3bcd...).
Only two 2-code-unit if-nez instructions in classes.dex are replaced with
two nops each; code size, offsets, registers and jar entry metadata unchanged.
"""
import hashlib
import os
import struct
import zipfile
import zlib

from androguard.core.dex import DEX
from loguru import logger

logger.remove()

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_JAR = os.path.join(HERE, "services.jar.before")
OUT_JAR = os.path.join(HERE, "services.patched.jar")
OUT_DEX = os.path.join(HERE, "services_classes.patched.dex")

EXPECTED_SRC_SHA256 = "3bcd46e13e76e892a4956d4d12e04dab58ba9d7bef4ef8671b00fb5453d32c6d"

raw_jar = open(SRC_JAR, "rb").read()
assert hashlib.sha256(raw_jar).hexdigest() == EXPECTED_SRC_SHA256, "unexpected source services.jar"

with zipfile.ZipFile(SRC_JAR) as z:
    raw_dex = z.read("classes.dex")

dex = bytearray(raw_dex)
d = DEX(raw_dex)
target_class = "Lcom/android/server/policy/BaseMiuiPhoneWindowManager$MiuiSettingsObserver;"
targets = []
for c in d.get_classes():
    if c.get_name() != target_class:
        continue
    for m in c.get_methods():
        name = m.get_name()
        desc = m.get_descriptor().replace(" ", "")
        if (name, desc) == ("observe", "()V"):
            targets.append((name + desc, m.get_code_off(), 0xB8, 0x0139, 0x000C))
        elif (name, desc) == ("onChange", "(Z)V"):
            targets.append((name + desc, m.get_code_off(), 0x16, 0x0239, 0x0011))

assert len(targets) == 2, targets

patches = []
for label, code_off, unit, expect_w0, expect_w1 in targets:
    insns_off = code_off + 16
    off = insns_off + unit * 2
    w0, w1 = struct.unpack_from("<HH", dex, off)
    print(f"{label}: code_off={code_off:#x} unit={unit:#x} byte_off={off:#x} raw={w0:#06x} {w1:#06x}")
    assert (w0, w1) == (expect_w0, expect_w1), f"unexpected instruction at {label}: {w0:#x} {w1:#x}"
    struct.pack_into("<HH", dex, off, 0x0000, 0x0000)  # nop; nop -> unconditional fallthrough
    patches.append((off, w0, w1))

# Recompute DEX SHA-1 (bytes 32..end) and Adler32 (bytes 12..end).
sig = hashlib.sha1(bytes(dex[32:])).digest()
dex[12:32] = sig
chk = zlib.adler32(bytes(dex[12:])) & 0xFFFFFFFF
struct.pack_into("<I", dex, 8, chk)

# Validate disassembly of both methods.
d2 = DEX(bytes(dex))
checked = {}
for c in d2.get_classes():
    if c.get_name() != target_class:
        continue
    for m in c.get_methods():
        name = m.get_name()
        desc = m.get_descriptor().replace(" ", "")
        if (name, desc) not in {("observe", "()V"), ("onChange", "(Z)V")}:
            continue
        insns = list(m.get_code().get_bc().get_instructions())
        print(f"\n{name}{desc}:")
        addr = 0
        for idx, ins in enumerate(insns):
            length = ins.get_length()
            if (name == "observe" and 77 <= idx <= 84) or (name == "onChange" and 9 <= idx <= 18):
                print(f"  {idx:3d} unit={addr//2:#x} {ins.get_name()} {ins.get_output()}")
            addr += length
        checked[(name, desc)] = insns

obs = checked[("observe", "()V")]
chg = checked[("onChange", "(Z)V")]
assert obs[79].get_name() == "nop" and obs[79].get_length() == 2
assert obs[80].get_name() == "nop" and obs[80].get_length() == 2
assert obs[81].get_name() == "const-string/jumbo"
assert "long_press_power_key" in str(obs[81].get_output())
assert chg[11].get_name() == "nop" and chg[11].get_length() == 2
assert chg[12].get_name() == "nop" and chg[12].get_length() == 2
assert chg[13].get_name() == "iget-object"

diffs = [(i, raw_dex[i], dex[i]) for i in range(len(raw_dex)) if raw_dex[i] != dex[i]]
code_diff = [(hex(i), a, b) for i, a, b in diffs if any(p[0] <= i < p[0] + 4 for p in patches)]
header_diff = [(hex(i), a, b) for i, a, b in diffs if i < 32]
other_diff = [(hex(i), a, b) for i, a, b in diffs
              if i >= 32 and not any(p[0] <= i < p[0] + 4 for p in patches)]
print("\nDEX diffs total", len(diffs), "code bytes", len(code_diff), "header bytes", len(header_diff))
print("code diffs", code_diff)
assert len(code_diff) == 6, code_diff  # per branch: 0x39,0x01 and 0x0c/0x11 -> zero
assert not other_diff, other_diff

# Rebuild jar, preserving stored entries and metadata.
with zipfile.ZipFile(SRC_JAR) as z, zipfile.ZipFile(OUT_JAR, "w") as zo:
    for info in z.infolist():
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_STORED
        zi.external_attr = info.external_attr
        zi.internal_attr = info.internal_attr
        zi.create_system = info.create_system
        zi.flag_bits = info.flag_bits
        data = bytes(dex) if info.filename == "classes.dex" else z.read(info.filename)
        zo.writestr(zi, data)

open(OUT_DEX, "wb").write(dex)
with zipfile.ZipFile(SRC_JAR) as zsrc, zipfile.ZipFile(OUT_JAR) as z2:
    assert z2.testzip() is None
    assert z2.read("classes.dex") == bytes(dex)
    for n in z2.namelist():
        if n != "classes.dex":
            assert z2.read(n) == zsrc.read(n), n

out_bytes = open(OUT_JAR, "rb").read()
print("OUT_JAR", OUT_JAR, len(out_bytes), hashlib.sha256(out_bytes).hexdigest())
print("OUT_DEX sha256", hashlib.sha256(bytes(dex)).hexdigest(), "adler32", hex(chk), "sha1", sig.hex())
