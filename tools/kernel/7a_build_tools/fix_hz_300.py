#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 3.18 arm64 默认 HZ=100 改回华为原厂 7A 的 HZ=300。
用法: python3 fix_hz_300.py <kernel_src>
只改 arch/arm64/Kconfig 里 'config HZ / int / default 100' 这一处，幂等；
找不到锚点就退出 1，不会误改其他 default 100。
"""
import os
import re
import sys


def main():
    if len(sys.argv) != 2:
        raise SystemExit("用法: fix_hz_300.py <kernel_src>")
    p = os.path.join(sys.argv[1], "arch", "arm64", "Kconfig")
    s = open(p, encoding="utf-8", errors="replace").read()
    pat = re.compile(r"(config\s+HZ\s*\n\s*int\s*\n\s*default\s+)(\d+)(\s*\n)")
    m = pat.search(s)
    if not m:
        print("[fix_hz] 找不到 config HZ 锚点", file=sys.stderr)
        sys.exit(1)
    if m.group(2) == "300":
        print("[fix_hz] arch/arm64/Kconfig 已是 default 300，跳过")
        return
    s2 = s[: m.start()] + m.group(1) + "300" + m.group(3) + s[m.end():]
    open(p, "w", encoding="utf-8").write(s2)
    print("[fix_hz] arch/arm64/Kconfig: default %s -> 300" % m.group(2))


if __name__ == "__main__":
    main()
