#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 BakaSU(KernelSU) 内核源码接入 7A 内核树（幂等）：
  1) drivers/kernelsu -> ../KernelSU/kernel 符号链接
  2) drivers/Makefile 追加 obj-$(CONFIG_KSU) += kernelsu/
  3) drivers/Kconfig 在最后一个 endmenu 前插入 source "drivers/kernelsu/Kconfig"
用法: python3 wire_ksu_7a.py [KSRC]   (默认 $KSRC 或 ~/kernsrc)
"""
import os
import sys


def die(msg):
    print("[wire_ksu] ERROR:", msg)
    sys.exit(1)


KSRC = os.path.abspath(
    sys.argv[1] if len(sys.argv) > 1
    else os.environ.get("KSRC") or os.path.expanduser("~/kernsrc")
)
KSU = os.path.join(KSRC, "KernelSU")

if not os.path.isdir(os.path.join(KSU, "kernel")):
    die("KernelSU/kernel 不存在: " + KSU)

# 1) 符号链接
link = os.path.join(KSRC, "drivers", "kernelsu")
target = "../KernelSU/kernel"
if os.path.islink(link):
    cur = os.readlink(link)
    if cur != target:
        os.remove(link)
        os.symlink(target, link)
        print("[wire_ksu] symlink 更新: %s -> %s" % (cur, target))
    else:
        print("[wire_ksu] symlink 已存在: drivers/kernelsu -> " + target)
elif os.path.exists(link):
    die("drivers/kernelsu 已存在但不是符号链接，拒绝覆盖")
else:
    os.symlink(target, link)
    print("[wire_ksu] symlink 创建: drivers/kernelsu -> " + target)

resolved = os.path.realpath(link)
if not os.path.isfile(os.path.join(resolved, "Kbuild")):
    die("symlink 解析后未见 Kbuild: " + resolved)

# 2) drivers/Makefile
mf = os.path.join(KSRC, "drivers", "Makefile")
s = open(mf, encoding="utf-8", errors="replace").read()
if "obj-$(CONFIG_KSU) += kernelsu/" in s:
    print("[wire_ksu] drivers/Makefile 已有 kernelsu 条目")
else:
    if not s.endswith("\n"):
        s += "\n"
    s += "\nobj-$(CONFIG_KSU) += kernelsu/\n"
    open(mf, "w", encoding="utf-8").write(s)
    print("[wire_ksu] drivers/Makefile 追加: obj-$(CONFIG_KSU) += kernelsu/")

# 3) drivers/Kconfig
kc = os.path.join(KSRC, "drivers", "Kconfig")
s = open(kc, encoding="utf-8", errors="replace").read()
line = 'source "drivers/kernelsu/Kconfig"'
if line in s:
    print("[wire_ksu] drivers/Kconfig 已有 kernelsu source")
else:
    idx = s.rfind("endmenu")
    if idx < 0:
        die("drivers/Kconfig 找不到 endmenu")
    s = s[:idx] + line + "\n" + s[idx:]
    open(kc, "w", encoding="utf-8").write(s)
    print("[wire_ksu] drivers/Kconfig 在最后一个 endmenu 前插入 source")

print("[wire_ksu] OK")
