#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""去掉 7A 顶层 Makefile 里无条件追加的 CFI 插件参数（NDK r10e GCC 4.9 没有 cfi.so）。
用法: python3 fix_cfi_plugin.py <kernsrc>
幂等：已处理过则跳过。
"""
import sys
import os

old = "KBUILD_CFLAGS += -fplugin=$(srctree)/../aarch64-linux-android-4.9/libexec/gcc/aarch64-linux-android/4.9.x/cfi.so -fplugin-arg-cfi-logfault"
new = "# [7A-V1] 去掉 CFI 插件（NDK GCC 4.9 无 cfi.so；CONFIG_HUAWEI_CFI 已关闭）: " + old


def main():
    if len(sys.argv) != 2:
        raise SystemExit("用法: fix_cfi_plugin.py <kernsrc>")
    p = os.path.join(sys.argv[1], "Makefile")
    s = open(p, encoding="utf-8", errors="surrogateescape").read()
    lines = s.splitlines()
    done = 0
    for i, ln in enumerate(lines):
        if ln.strip() == old:
            lines[i] = new
            done += 1
        elif ln.startswith("# [7A-V1] 去掉 CFI 插件"):
            done += 1
    if done == 0:
        raise SystemExit("[fix_cfi_plugin] 找不到目标行，Makefile 可能不是 7A 3.18.66 源码")
    open(p, "w", encoding="utf-8", errors="surrogateescape").write("\n".join(lines) + "\n")
    print("[fix_cfi_plugin] OK: 已注释无条件 -fplugin ... cfi.so logfault 行 (命中 %d)" % done)


if __name__ == "__main__":
    main()
