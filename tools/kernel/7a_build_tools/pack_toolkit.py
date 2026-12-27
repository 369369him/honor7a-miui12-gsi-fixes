#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把荣耀 7A 内核 Root 工程的工具、源码、备份、产物、文档打成一个 zip（不含 WSL 虚拟机本体）。
用法: python3 kernel-build/7a/tools/pack_toolkit.py
输出: <工作区>/荣耀7A_内核Root工具包_2026-12-18.zip
排除: .workbuddy/、kernel-build/downloads/wsl/（WSL rootfs 镜像）、__pycache__、压缩包自身。
"""
import os
import sys
import time
import zipfile
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
NAME = "荣耀7A_内核Root工具包_2026-12-18.zip"
OUT = os.path.join(ROOT, NAME)
PREFIX = "荣耀7A_内核Root工具包"

DOCS = [
    "交接文档_M4暂停_2026-12-18.md",
    "交接文档_荣耀7A_内核Root.md",
    "计划_第二阶段_隐藏能力.md",
    "计划_M4_方案评估_2026-12-18.md",
    "M2_SUSFS_3.18_差距分析.md",
]
DIAG = [
    "lc_sf_dump.txt",
    "logcat_boot.txt",
    "logcat_nofbe.txt",
    "logcat_nofbe_head.txt",
    "logcat_vndk26.txt",
]
INCLUDE_DIRS = ["tools", "Honor7A_Backup", "kernel-build"]
# 目录级排除（相对工作区、统一用 /）
EXCLUDE_PREFIXES = [
    "kernel-build/downloads/wsl",   # Ubuntu WSL rootfs 安装包（属于 Linux 虚拟机镜像）
]
EXCLUDE_DIR_NAMES = {"__pycache__"}
# 已压缩或基本不可压缩的扩展名：直接存储，省 CPU
STORED_EXT = {".zip", ".gz", ".tgz", ".apk", ".img", ".bundle", ".jpg", ".png", ".mp4"}

README = """荣耀 7A (AUM-AL00) 内核 Root 工具包
=========================================
生成日期: 2026-12-18
来源工作区: <WORK_ROOT>

【包内目录】
  docs/          交接文档（M4暂停版、主交接文档）、第二阶段计划、M4 方案评估、M2 差距分析
  kernel-build/  构建与补丁脚本、M3(v2_src) + M4(v3_src) SUSFS 源码、rc3/上游快照、
                 BakaSU 与 susfs4ksu 源码、kh7a_eval（3.18 源码对照副本）、eval_kit、ref_ldn、m1、logs、
                 downloads 中的 NDK/内核/应用/bundle 压缩包（不含 WSL rootfs）、
                 7a/out 下的全部镜像与产物：
                   - V1 kernel_p41_7a_ksu_v1.img（回滚）
                   - V2 kernel_p41_7a_ksu_v2_susfs_p0.img（P0 四项，回滚）
                   - V3 五项单开镜像 enable_log / spoof_cmdline / sus_map / sus_mount / open_redirect
                   - ★ 最终成品 kernel_p41_7a_ksu_v3_all.img（9 项全开，sha256 f8213e58…8e69）
                   - 各版 Image.gz / System.map / config / SHA256SUMS / utsrelease / ksud / maps_probe
                 脚本：run_v1.sh / run_v2.sh / run_v3.sh、wsl_stage0.sh、7a/stage{1,2,3}*.sh、
                 7a/verify_{v2,v3}.sh、7a/tools/*（含 m3_susfs_p0.py、m4_susfs_v3.py、
                 make_config_v{2,3}.py、maps_probe.c、build_maps_probe.sh、pack_toolkit.py）
  tools/         adb/fastboot（platform-tools）、原厂 p41/p42 备份（root/）、
                 TWRP/ramdisk/驱动/固件/phh-su 备份等过程工具
  Honor7A_Backup/ 正式备份（手机 /sdcard/Honor7A_Backup 的电脑副本）
  diagnostics/   早期 logcat 与 lc_sf_dump.txt
  README_工具包.txt 本文件

【未打包（排除项）】
  1. Linux 虚拟机本体：WSL2 发行版 Ubuntu-22.04 的 ext4.vhdx
     - ★ 真实路径（2026-12-19 实测）: C:\\WSL\\Ubuntu-22.04\\ext4.vhdx（16.56 GB）
     - 手动导入的发行版，注册表 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Lxss 中
       DistributionName=Ubuntu-22.04 / BasePath=C:\\WSL\\Ubuntu-22.04 / Version=2
     - 标准位置 AppData\\Local\\Packages\\...Ubuntu... 与 AppData\\Local\\wsl\\ 均不存在
     - 复核（PowerShell）: wsl -l -v ； Get-Item 'C:\\WSL\\Ubuntu-22.04\\ext4.vhdx' | Select FullName,Length
  2. kernel-build/downloads/wsl/ubuntu-22.04-wsl.rootfs.tar.gz（326 MB，WSL rootfs 安装包）
     —— 仍在原工作区，未删除，也不在本压缩包内。
  3. .workbuddy/（WorkBuddy 会话内部数据）
  4. 压缩包自身

【WSL 虚拟机内部关键路径（wsl -d Ubuntu-22.04 -u root）】
  /root/kernsrc                 原厂 3.18.66 内核源码（构建时打 V1 补丁）
  /root/kernsrc/KernelSU        BakaSU 源码，钉在 v4.2.0-rc3（4471 commits / KSU_VERSION 35171）
  /root/aarch64-linux-android-4.9  NDK r11c 的 GCC 4.9 20150123 工具链
  /root/kbuild-7a-v1            V1 构建输出目录
  /root/kbuild-7a-v2            V2 构建输出目录
  /root/7a_stock_config         原厂 config 副本
  /root/ref_tools               参考脚本
  <WORK_ROOT>  Windows 工作区挂载点

【换机后重建 WSL 环境】
  1) 准备 WSL2 发行版 Ubuntu-22.04（wsl --install -d Ubuntu-22.04，或用 rootfs tar 导入：
     wsl --import Ubuntu-22.04 <目标目录> <ubuntu-22.04-wsl.rootfs.tar.gz> --version 2）
  2) PowerShell 执行：
     wsl -d Ubuntu-22.04 -u root -- bash <WORK_ROOT>/kernel-build/wsl_stage0.sh
  3) 重编 V1：wsl -d Ubuntu-22.04 -u root -- bash .../kernel-build/run_v1.sh
     重编 V2：wsl -d Ubuntu-22.04 -u root -- bash .../kernel-build/run_v2.sh
  备份虚拟机：wsl --shutdown 后 wsl --export Ubuntu-22.04 D:\\ubuntu2204_backup.tar
  注意：不要直接删 ext4.vhdx；重置用 wsl --unregister Ubuntu-22.04（先导出）。

详细说明见 docs/交接文档_M4暂停_2026-12-18.md 第 12 节与 docs/交接文档_荣耀7A_内核Root.md 第 20 节。
"""


def main():
    out_dir = os.path.dirname(OUT)
    if os.path.exists(OUT):
        print("[!] 目标已存在，将覆盖:", OUT, flush=True)
        os.remove(OUT)
    t0 = time.time()
    total_files = 0
    total_bytes = 0
    skipped = []
    errors = []
    entries = []  # (abs_path, arcname)

    # 文档与诊断日志
    for name in DOCS:
        p = os.path.join(ROOT, name)
        if os.path.isfile(p):
            entries.append((p, "%s/docs/%s" % (PREFIX, name)))
        else:
            errors.append("缺少文档: " + name)
    for name in DIAG:
        p = os.path.join(ROOT, name)
        if os.path.isfile(p):
            entries.append((p, "%s/diagnostics/%s" % (PREFIX, name)))
        else:
            skipped.append("缺少诊断文件: " + name)

    # 主目录
    for d in INCLUDE_DIRS:
        base = os.path.join(ROOT, d)
        if not os.path.isdir(base):
            errors.append("缺少目录: " + d)
            continue
        for cur, dirs, files in os.walk(base):
            # 目录过滤（就地修改 dirs）
            keep = []
            for dn in dirs:
                if dn in EXCLUDE_DIR_NAMES:
                    continue
                full = os.path.join(cur, dn)
                rel = os.path.relpath(full, ROOT).replace("\\", "/")
                if any(rel == p or rel.startswith(p + "/") for p in EXCLUDE_PREFIXES):
                    skipped.append("排除目录: " + rel)
                    continue
                keep.append(dn)
            dirs[:] = sorted(keep)
            for fn in sorted(files):
                p = os.path.join(cur, fn)
                rel = os.path.relpath(p, ROOT).replace("\\", "/")
                if any(rel == p or rel.startswith(p + "/") for p in EXCLUDE_PREFIXES):
                    continue
                if fn.endswith(".pyc"):
                    continue
                if os.path.getsize(p) == 0:
                    pass
                entries.append((p, "%s/%s" % (PREFIX, rel)))

    total_files = len(entries)
    total_bytes = sum(os.path.getsize(p) for p, _ in entries)
    print("[i] 待打包: %d 个文件, %.1f MB -> %s" % (total_files, total_bytes / 2**20, OUT), flush=True)

    zip_kwargs = dict(mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True)
    try:
        zf = zipfile.ZipFile(OUT, **zip_kwargs)
    except Exception as e:
        print("[!] 无法创建 zip:", e)
        sys.exit(1)

    done = 0
    done_bytes = 0
    last_report = time.time()
    with zf:
        zf.writestr(PREFIX + "/README_工具包.txt", README.encode("utf-8"))
        for p, arc in entries:
            try:
                sz = os.path.getsize(p)
                ext = os.path.splitext(p)[1].lower()
                comp = zipfile.ZIP_STORED if (ext in STORED_EXT or sz >= 64 * 1024 * 1024) else zipfile.ZIP_DEFLATED
                zf.write(p, arc, compress_type=comp)
                done += 1
                done_bytes += sz
            except Exception as e:
                msg = "读取失败 %s: %s" % (p, e)
                errors.append(msg)
                print("[!]", msg, flush=True)
            if time.time() - last_report > 20 or done == total_files:
                el = time.time() - t0
                print("[..] %d/%d 文件, %.0f/%.0f MB, %.1fs" % (
                    done, total_files, done_bytes / 2**20, total_bytes / 2**20, el), flush=True)
                last_report = time.time()

    size = os.path.getsize(OUT)
    print("[i] zip 写入完成: %d 字节 (%.2f MB), 用时 %.1fs" % (size, size / 2**20, time.time() - t0), flush=True)
    if errors:
        print("[!] 错误 %d 条:" % len(errors), flush=True)
        for e in errors[:50]:
            print("   ", e, flush=True)
    else:
        print("[OK] 无错误", flush=True)
    for s in skipped:
        print("[skip]", s, flush=True)

    print("[i] 计算 SHA256 ...", flush=True)
    h = hashlib.sha256()
    with open(OUT, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    print("已写入: %s" % OUT, flush=True)
    print("大小: %d 字节 (%.2f MB)" % (size, size / 2**20), flush=True)
    print("SHA256: %s" % h.hexdigest(), flush=True)
    print("TOOLKIT_ZIP_DONE", flush=True)


if __name__ == "__main__":
    main()
