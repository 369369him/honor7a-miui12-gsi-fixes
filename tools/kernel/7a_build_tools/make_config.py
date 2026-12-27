#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于 7A 原厂 config.txt 生成 V1 构建用的 .config（就地修改）。
用法: python3 make_config.py <config路径>
"""
import sys

Y = [
    # KernelSU manual hook（3.18 唯一方式；SUSFS 子项全部不启用）
    "KSU",
    "KSU_MANUAL_HOOK",
    "KSU_MULTI_MANAGER_SUPPORT",
    "KSU_MANUAL_HOOK_AUTO_SETUID_HOOK",
    "KSU_MANUAL_HOOK_AUTO_INITRC_HOOK",
    "KSU_MANUAL_HOOK_AUTO_INPUT_HOOK",
    # WLAN 特性（LDN 同款，prima 按 Android 构建路径默认开启这些）
    "WLAN_FEATURE_11W",
    "QCOM_VOWIFI_11R",
    "ENABLE_LINUX_REG",
    "WLAN_OFFLOAD_PACKETS",
    "PRIMA_WLAN_LFR",
    "PRIMA_WLAN_OKC",
    "PRIMA_WLAN_11AC_HIGH_TP",
    "NL80211_TESTMODE",
]
N = [
    # CFI 依赖 AOSP 预置 gcc4.9 cfi.so 插件，NDK 工具链没有
    "HUAWEI_CFI",
    "HUAWEI_CFI_TAG",
    # 关闭模块签名：允许未签名模块（含原厂 vendor .ko）加载
    "MODULE_SIG",
    "MODULE_SIG_ALL",
    "MODULE_SIG_FORCE",
    # 3.18 不走 tracepoint hook
    "KSU_TRACEPOINT_HOOK",
    "LOCALVERSION_AUTO",
    # V1 明确不启用 SUSFS
    "KSU_SUSFS",
]
# 保持与原厂 uname -r 完全一致：3.18.66-g966d209（原厂 LOCALVERSION_AUTO 的 git 后缀）
STR = {"LOCALVERSION": '"-g966d209"'}


def want(key):
    if key in Y:
        return "y"
    if key in N:
        return "n"
    if key in STR:
        return STR[key]
    return None


def main():
    if len(sys.argv) != 2:
        raise SystemExit("用法: make_config.py <config>")
    p = sys.argv[1]
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    seen = set()
    out = []
    for ln in lines:
        key = None
        if ln.startswith("CONFIG_"):
            key = ln[len("CONFIG_"):].split("=", 1)[0]
        elif ln.startswith("# CONFIG_") and ln.endswith(" is not set"):
            key = ln[len("# CONFIG_"):-len(" is not set")]
        v = want(key) if key else None
        if v is None:
            out.append(ln)
        elif key in seen:
            continue
        else:
            seen.add(key)
            if v == "y":
                out.append("CONFIG_%s=y" % key)
            elif v == "n":
                out.append("# CONFIG_%s is not set" % key)
            else:
                out.append("CONFIG_%s=%s" % (key, v))
    for key in Y + N:
        if key in seen:
            continue
        v = want(key)
        out.append(("CONFIG_%s=y" % key) if v == "y" else ("# CONFIG_%s is not set" % key))
        seen.add(key)
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[make_config] 已写入 %d 行 -> %s" % (len(out), p))


if __name__ == "__main__":
    main()
