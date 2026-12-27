# 相关 GitHub 项目索引

## 中文版

> 本页记录 2026-12-28 对 GitHub 上 Honor 7A / HONOR AUM / MSM8937 相关项目的检索结果。  
> 仅作资料索引，不表示这些项目与当前设备完全兼容，也不建议混刷分区或 vendor。

## 1. 直接相关：Honor 7A / AUM

| 项目 | 说明 |
|---|---|
| [369369him/honor7a-miui12-gsi-fixes](https://github.com/369369him/honor7a-miui12-gsi-fixes) | 本仓库：AUM-AL00 MIUI12 GSI、LOS17.1 归档、V3 all 内核、ReSukiSU、一键刷机框架与完整历史 |
| [algphello/kernel_huawei_msm8937](https://github.com/algphello/kernel_huawei_msm8937) | Honor 7A / MSM8937 原厂 3.18 内核源码，本项目的内核起点 |
| [algphello/android_device_honor_msm8937_64](https://github.com/algphello/android_device_honor_msm8937_64) | Honor 7A AUM-L29 TWRP 设备树 |
| [algphello/android_device_honor_AUM-L29](https://github.com/algphello/android_device_honor_AUM-L29) | AUM-L29 旧设备树/配置 |
| [algphello/android_device_honor_7a](https://github.com/algphello/android_device_honor_7a) | algphello 的 Honor 7A 设备树 |
| [algphello/honor_atomu_twrp](https://github.com/algphello/honor_atomu_twrp) | Honor Atomu / 7A 相关 TWRP 项目 |
| [SCOTT-HAMILTON/honor_7A_AUM-L29_backup](https://github.com/SCOTT-HAMILTON/honor_7A_AUM-L29_backup) | AUM-L29 备份/重命名脚本，面向 fastboot 与解锁 Bootloader 的手机 |

## 2. AUM / LND 主线 Linux 与固件

| 项目 | 说明 |
|---|---|
| [FrostI7Alex/firmware-huawei-aum](https://github.com/FrostI7Alex/firmware-huawei-aum) | 支持 MSM8937 SoC 上的 AUM 和 LND 型号固件资料 |
| [FrostI7Alex/linux-huawei-aum](https://github.com/FrostI7Alex/linux-huawei-aum) | 支持 MSM8937 SoC 上的 AUM 和 LND 型号主线 Linux 内核 |
| [FrostI7Alex/lk2](https://github.com/FrostI7Alex/lk2) | 从 `msm8916-mainline/lk2nd` 分支，相关高通设备次级引导程序 |

## 3. hw8937 组织：MSM8937/8917 设备开发

组织主页：

**https://github.com/hw8937**

| 项目 | 说明 |
|---|---|
| [hw8937/android_device_honor_msm8937_64-recovery](https://github.com/hw8937/android_device_honor_msm8937_64-recovery) | [WIP] Honor 7A AUM-L29 OrangeFox/TWRP 设备树 |
| [hw8937/android_kernel_huawei_msm8937](https://github.com/hw8937/android_kernel_huawei_msm8937) | [进行中] 华为/荣耀 MSM8937 统一内核 |
| [hw8937/kernel_huawei_msm8937](https://github.com/hw8937/kernel_huawei_msm8937) | Honor 7A Pro 内核源码，fork 自 algphello |
| [hw8937/halium_device_msm8937_64](https://github.com/hw8937/halium_device_msm8937_64) | Android 9.0 Halium 设备树 |
| [hw8937/twrp_device_honor_msm8937-new](https://github.com/hw8937/twrp_device_honor_msm8937-new) | [实验性] 华为/荣耀 MSM8937 统一 TWRP 设备树 |
| [hw8937/lk2nd](https://github.com/hw8937/lk2nd) | MSM8937/相关高通设备 lk2nd 引导程序 |
| [hw8937/local_manifests](https://github.com/hw8937/local_manifests) | 设备本地清单 |

## 4. 同 SoC 但不同机型：仅作参考

这些项目面向 LDN / 畅享8 / Y7 Prime / Nova 2 Lite 等 MSM8937 设备，**不是 AUM-AL00 专用，不能照搬分区或 vendor**。

| 项目 | 说明 |
|---|---|
| [adeii/huawei-london-kernel](https://github.com/adeii/huawei-london-kernel) | 华为 London 系列 MSM8937 内核 |
| [yener90/android_device_huawei_msm8937-common](https://github.com/yener90/android_device_huawei_msm8937-common) | 华为 MSM8937 common 设备树 |
| [yener90/android_kernel_huawei_MSM8937](https://github.com/yener90/android_kernel_huawei_MSM8937) | 华为 MSM8937 内核 |
| [huawei-msm8937/android_kernel_huawei_msm8937](https://github.com/huawei-msm8937/android_kernel_huawei_msm8937) | WIP 内核，备注音频不能正常工作 |
| [Miiyo/android_kernel_huawei_msm8937](https://github.com/Miiyo/android_kernel_huawei_msm8937) | LDN-XXX / Y7 Prime / Nova 2 Lite 3.18 内核 |
| [QiTianCatKiss/kernel_huawei_enjoy8_msm8937](https://github.com/QiTianCatKiss/kernel_huawei_enjoy8_msm8937) | 华为畅享8 LDN-AL20 内核源码 |
| [ProgrammingPleb/huawei_kernel_msm8937](https://github.com/ProgrammingPleb/huawei_kernel_msm8937) | LDN-XXX 内核源码归档 |

## 5. 检索结论

```text
AUM-AL00：仓库搜索结果中真正相关的是本仓库
AUM-AL20：仓库搜索没有找到真正相关项目
AUM-L29：algphello、SCOTT-HAMILTON 等旧项目
Honor 7A：algphello 系列最集中
hw8937：最系统的 MSM8937/8917 华为/荣耀设备开发组织
FrostI7Alex：AUM/LND 主线 Linux 与固件资料
```

GitHub 上针对 Honor 7A / AUM 系列的公开项目主要停留在：

```text
TWRP 设备树
3.18 内核源码
Halium / lk2nd
AUM/LND 主线 Linux
```

真正把 AUM-AL00 + MIUI12 GSI + LOS17.1 + KernelSU/SUSFS 3.18 自定义内核 + 一键刷机框架 + 完整历史归档系统整理出来的，目前主要是本仓库。

---

## English Version

This page records the 2026-12-28 GitHub search results for Honor 7A / HONOR AUM / MSM8937 related projects.  
It is an index only; it does not imply full compatibility with this device, and partitions or vendor blobs must not be mixed blindly.

## 1. Directly related: Honor 7A / AUM

| Project | Notes |
|---|---|
| [369369him/honor7a-miui12-gsi-fixes](https://github.com/369369him/honor7a-miui12-gsi-fixes) | This repository: AUM-AL00 MIUI12 GSI, LOS17.1 archive, V3 all kernel, ReSukiSU, one-click framework, full history |
| [algphello/kernel_huawei_msm8937](https://github.com/algphello/kernel_huawei_msm8937) | Honor 7A / MSM8937 stock 3.18 kernel source, starting point of this project |
| [algphello/android_device_honor_msm8937_64](https://github.com/algphello/android_device_honor_msm8937_64) | TWRP device tree for Honor 7A AUM-L29 |
| [algphello/android_device_honor_AUM-L29](https://github.com/algphello/android_device_honor_AUM-L29) | Old AUM-L29 device tree/config |
| [algphello/android_device_honor_7a](https://github.com/algphello/android_device_honor_7a) | Honor 7A device tree by algphello |
| [algphello/honor_atomu_twrp](https://github.com/algphello/honor_atomu_twrp) | Honor Atomu / 7A TWRP-related project |
| [SCOTT-HAMILTON/honor_7A_AUM-L29_backup](https://github.com/SCOTT-HAMILTON/honor_7A_AUM-L29_backup) | AUM-L29 backup/rename script for fastboot and unlocked Bootloader devices |

## 2. AUM / LND mainline Linux and firmware

| Project | Notes |
|---|---|
| [FrostI7Alex/firmware-huawei-aum](https://github.com/FrostI7Alex/firmware-huawei-aum) | Firmware materials for AUM and LND MSM8937 devices |
| [FrostI7Alex/linux-huawei-aum](https://github.com/FrostI7Alex/linux-huawei-aum) | Mainline Linux kernel for AUM and LND MSM8937 devices |
| [FrostI7Alex/lk2](https://github.com/FrostI7Alex/lk2) | Fork of `msm8916-mainline/lk2nd` for related Qualcomm devices |

## 3. hw8937 organization: MSM8937/8917 development

Organization:

**https://github.com/hw8937**

| Project | Notes |
|---|---|
| [hw8937/android_device_honor_msm8937_64-recovery](https://github.com/hw8937/android_device_honor_msm8937_64-recovery) | [WIP] OrangeFox/TWRP device tree for Honor 7A AUM-L29 |
| [hw8937/android_kernel_huawei_msm8937](https://github.com/hw8937/android_kernel_huawei_msm8937) | [WIP] Unified kernel for Huawei/Honor MSM8937 devices |
| [hw8937/kernel_huawei_msm8937](https://github.com/hw8937/kernel_huawei_msm8937) | Honor 7A Pro kernel source forked from algphello |
| [hw8937/halium_device_msm8937_64](https://github.com/hw8937/halium_device_msm8937_64) | Android 9.0 Halium device tree |
| [hw8937/twrp_device_honor_msm8937-new](https://github.com/hw8937/twrp_device_honor_msm8937-new) | [Experimental] Unified TWRP device tree for Huawei/Honor MSM8937 |
| [hw8937/lk2nd](https://github.com/hw8937/lk2nd) | lk2nd bootloader for related Qualcomm MSM8937 devices |
| [hw8937/local_manifests](https://github.com/hw8937/local_manifests) | Local manifests |

## 4. Same SoC, different devices: reference only

These projects target LDN / Honor 7C / Enjoy 8 / Y7 Prime / Nova 2 Lite and other MSM8937 devices. They are **not AUM-AL00 specific** and must not be used as a direct partition/vendor source.

| Project | Notes |
|---|---|
| [adeii/huawei-london-kernel](https://github.com/adeii/huawei-london-kernel) | Huawei London MSM8937 kernel |
| [yener90/android_device_huawei_msm8937-common](https://github.com/yener90/android_device_huawei_msm8937-common) | Huawei MSM8937 common device tree |
| [yener90/android_kernel_huawei_MSM8937](https://github.com/yener90/android_kernel_huawei_MSM8937) | Huawei MSM8937 kernel |
| [huawei-msm8937/android_kernel_huawei_msm8937](https://github.com/huawei-msm8937/android_kernel_huawei_msm8937) | WIP kernel, audio noted as non-working |
| [Miiyo/android_kernel_huawei_msm8937](https://github.com/Miiyo/android_kernel_huawei_msm8937) | LDN-XXX / Y7 Prime / Nova 2 Lite 3.18 kernel |
| [QiTianCatKiss/kernel_huawei_enjoy8_msm8937](https://github.com/QiTianCatKiss/kernel_huawei_enjoy8_msm8937) | Enjoy 8 LDN-AL20 kernel source |
| [ProgrammingPleb/huawei_kernel_msm8937](https://github.com/ProgrammingPleb/huawei_kernel_msm8937) | LDN-XXX kernel archive |

## 5. Search conclusion

```text
AUM-AL00: this repository is the only truly relevant repository result
AUM-AL20: no truly relevant repository result found
AUM-L29: algphello, SCOTT-HAMILTON, older projects
Honor 7A: algphello repositories are the main cluster
hw8937: most organized MSM8937/8917 Huawei/Honor development organization
FrostI7Alex: AUM/LND mainline Linux and firmware materials
```

Public GitHub projects for Honor 7A / AUM mainly focus on:

```text
TWRP device trees
3.18 kernel sources
Halium / lk2nd
AUM/LND mainline Linux
```

A systematic archive combining AUM-AL00 + MIUI12 GSI + LOS17.1 + custom 3.18 KernelSU/SUSFS kernel + one-click framework + complete history is mainly this repository.
