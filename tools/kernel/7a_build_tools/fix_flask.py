#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修复 BakaSU(KernelSU) 在 3.18 上的 flask.h 找不到问题（幂等）。
Kbuild 原本只加了 srctree 的 include；flask.h / av_permissions.h 是构建时生成到
objtree 的，须补 -I$(objtree)/security/selinux。
用法: python3 fix_flask.py [KernelSU目录]   (默认 ~/kernsrc/KernelSU)
"""
import os
import sys

KSU = os.path.abspath(
    sys.argv[1] if len(sys.argv) > 1
    else os.environ.get("KSU_DIR") or os.path.expanduser("~/kernsrc/KernelSU")
)
KBUILD = os.path.join(KSU, "kernel", "Kbuild")
if not os.path.isfile(KBUILD):
    print("[fix_flask] ERROR: 找不到", KBUILD)
    sys.exit(1)

s = open(KBUILD, encoding="utf-8", errors="replace").read()
MARKER = "-I$(objtree)/security/selinux"
if MARKER in s:
    print("[fix_flask] 已包含", MARKER)
    sys.exit(0)

ANCHOR = ("ccflags-y += -I$(srctree)/security/selinux "
          "-I$(srctree)/security/selinux/include\n")
if ANCHOR not in s:
    print("[fix_flask] ERROR: 找不到锚点行")
    sys.exit(1)

ADD = ("# flask.h / av_permissions.h 构建时生成，只存在于 objtree，srctree 里没有\n"
       "ccflags-y += " + MARKER + " -I$(objtree)/security/selinux/include\n")
s = s.replace(ANCHOR, ANCHOR + ADD, 1)
open(KBUILD, "w", encoding="utf-8").write(s)
print("[fix_flask] 已修补:", KBUILD)
