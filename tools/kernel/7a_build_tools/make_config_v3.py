#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 V3（BakaSU rc3 + SUSFS P0 + M4 子项）构建用 .config（就地修改）。

用法: python3 make_config_v3.py <config路径> <feature>
feature 取值: enable_log | spoof_cmdline | sus_map | sus_mount | open_redirect | all
  - 单个 feature：只打开所选那 1 个 M4 子项，其余 4 项保持 n（单项验证用）
  - all：5 个 M4 子项全部打开（最终合并版，P0 4 项 + M4 5 项 = 9 项）
"""
import sys

FEATURE_OPT = {
    "enable_log": "KSU_SUSFS_ENABLE_LOG",
    "spoof_cmdline": "KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG",
    "sus_map": "KSU_SUSFS_SUS_MAP",
    "sus_mount": "KSU_SUSFS_SUS_MOUNT",
    "open_redirect": "KSU_SUSFS_OPEN_REDIRECT",
}

Y_BASE = [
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

N_BASE = [
    # 与 V1/V2 相同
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


def main():
    if len(sys.argv) != 3:
        raise SystemExit("用法: make_config_v3.py <config> <feature|all>")
    p, feature = sys.argv[1], sys.argv[2]
    if feature != "all" and feature not in FEATURE_OPT:
        raise SystemExit("未知 feature: %s（可选: %s, all）"
                         % (feature, ", ".join(FEATURE_OPT)))

    if feature == "all":
        Y = Y_BASE + list(FEATURE_OPT.values())
        N = list(N_BASE)
    else:
        sel = FEATURE_OPT[feature]
        Y = Y_BASE + [sel]
        N = N_BASE + [o for o in FEATURE_OPT.values() if o != sel]

    want = {}
    for k in Y:
        want[k] = "y"
    for k in N:
        want[k] = "n"
    for k, v in STR.items():
        want[k] = v

    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    seen = set()
    out = []
    for ln in lines:
        key = None
        if ln.startswith("CONFIG_"):
            key = ln[len("CONFIG_"):].split("=", 1)[0]
        elif ln.startswith("# CONFIG_") and ln.endswith(" is not set"):
            key = ln[len("# CONFIG_"):-len(" is not set")]
        if key not in want:
            out.append(ln)
            continue
        if key in seen:
            continue
        seen.add(key)
        v = want[key]
        if v == "y":
            out.append("CONFIG_%s=y" % key)
        elif v == "n":
            out.append("# CONFIG_%s is not set" % key)
        else:
            out.append("CONFIG_%s=%s" % (key, v))

    for key, v in want.items():
        if key in seen:
            continue
        if v == "y":
            out.append("CONFIG_%s=y" % key)
        elif v == "n":
            out.append("# CONFIG_%s is not set" % key)
        else:
            out.append("CONFIG_%s=%s" % (key, v))

    open(p, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    if feature == "all":
        print("[make_config_v3] feature=all -> 5 项 M4 全开（9 项总开）；共 %d 行 -> %s"
              % (len(out), p))
    else:
        print("[make_config_v3] feature=%s -> %s=y，其余 4 项 M4=n；共 %d 行 -> %s"
              % (feature, sel, len(out), p))


if __name__ == "__main__":
    main()
