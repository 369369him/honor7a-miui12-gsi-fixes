#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于 7A 原厂 config.txt 生成 V2（SUSFS P0）构建用的 .config（就地修改）。
用法: python3 make_config_v2.py <config路径>
"""
import sys

Y = [
    # KernelSU manual hook
    "KSU",
    "KSU_MANUAL_HOOK",
    "KSU_MULTI_MANAGER_SUPPORT",
    "KSU_MANUAL_HOOK_AUTO_SETUID_HOOK",
    "KSU_MANUAL_HOOK_AUTO_INITRC_HOOK",
    "KSU_MANUAL_HOOK_AUTO_INPUT_HOOK",
    # SUSFS P0（v2.4.0 接口兼容层）
    "KSU_SUSFS",
    "KSU_SUSFS_SUS_PATH",
    "KSU_SUSFS_SUS_KSTAT",
    "KSU_SUSFS_SPOOF_UNAME",
    "KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS",
    # WLAN 特性（与 V1 相同）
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
    # 非 P0 的 SUSFS 子项全部关闭（对应源码不会被编译）
    "KSU_SUSFS_SUS_MOUNT",
    "KSU_SUSFS_ENABLE_LOG",
    "KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG",
    "KSU_SUSFS_OPEN_REDIRECT",
    "KSU_SUSFS_SUS_MAP",
    # 与 V1 相同
    "HUAWEI_CFI",
    "HUAWEI_CFI_TAG",
    "MODULE_SIG",
    "MODULE_SIG_ALL",
    "MODULE_SIG_FORCE",
    "KSU_TRACEPOINT_HOOK",
    "LOCALVERSION_AUTO",
]
# 保持与原厂 uname -r 完全一致：3.18.66-g966d209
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
        raise SystemExit("用法: make_config_v2.py <config>")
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
    print("[make_config_v2] 已写入 %d 行 -> %s" % (len(out), p))


if __name__ == "__main__":
    main()
