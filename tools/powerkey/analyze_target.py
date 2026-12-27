import hashlib
import os
import struct
import sys
import zipfile

from androguard.core.dex import DEX
from loguru import logger
logger.remove()

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.path.join(HERE, "services.jar.before")

with zipfile.ZipFile(JAR) as z:
    print("jar entries:")
    for info in z.infolist():
        print(" ", info.filename, info.file_size, info.compress_type)
    raw = z.read("classes.dex")

open(os.path.join(HERE, "services_classes.before.dex"), "wb").write(raw)
print("classes.dex sha256", hashlib.sha256(raw).hexdigest())

d = DEX(raw)
target = "Lcom/android/server/policy/BaseMiuiPhoneWindowManager$MiuiSettingsObserver;"
found = False
for c in d.get_classes():
    if c.get_name() != target:
        continue
    found = True
    print("class", c.get_name())
    for m in c.get_methods():
        name = m.get_name()
        desc = m.get_descriptor().replace(" ", "")
        if (name, desc) not in {
            ("observe", "()V"),
            ("onChange", "(Z)V"),
            ("onChange", "(ZLandroid/net/Uri;)V"),
        }:
            continue
        print(f"\nMETHOD {name}{desc} code_off={m.get_code_off()} registers={m.get_registers_size() if hasattr(m, 'get_registers_size') else '?'}")
        code = m.get_code()
        if code is None:
            print("  no code")
            continue
        bc = code.get_bc()
        addr = 0
        for idx, ins in enumerate(bc.get_instructions()):
            out = str(ins.get_output())
            length = ins.get_length()
            show = False
            if name == "observe" and 72 <= idx <= 90:
                show = True
            if name == "onChange" and desc == "(Z)V" and 4 <= idx <= 22:
                show = True
            if name == "onChange" and desc == "(ZLandroid/net/Uri;)V" and 35 <= idx <= 50:
                show = True
            if show:
                print(f"  {idx:4d} addr={addr:#06x} unit={addr//2:#06x} len={length} {ins.get_name()} {out}")
            addr += length
        print("  total code units", addr, "insns_size", code.get_length() if hasattr(code, "get_length") else "?")
assert found
