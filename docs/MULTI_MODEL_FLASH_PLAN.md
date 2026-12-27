# 多机型 / 多容量一键刷机包设计

## 中文版

## 目标

将本地一键刷机工具从单一 `AUM-AL00 32GB` 扩展到：

```text
3GB + 32GB 机型
2GB + 16GB 机型
不同 AUM 子型号 / CUST / 名称
```

目标不是“一个镜像通吃所有机型”，而是：

> **一个工具框架 + 按机型/容量读取 profile + 严格检测 + 各自镜像/配置。**

## 为什么不能一个 ZIP 通刷所有机型

已解压的大原厂包中包含多个机型专属子包，例如：

```text
AUM-AL00A_all_cn
AUM-AL20B_all_cn
AUM-AL30B_all_cn
AUM-TL00A_cmccco_cn
AUM-TL20B_cmccco_cn
AUM-TL30B_cmccco_cn
```

这些子包对应不同型号、CUST、运营商、相机/指纹/硬件配置。  
不同 CUST 与硬件配置不能靠改一个 `ro.product.model` 解决，更不能盲目刷错 vendor/cust/oeminfo。

红线：

```text
只读取原厂包中的型号、版本、cust 信息作为 profile 依据；
不混刷不同机型 vendor/cust/modemst/oeminfo/persist；
不把 3+32 的分区表硬套到 2+16。
```

## 分区扩容profile

### 3GB + 32GB 已验证 profile

```text
p54 system:    3,670,016 – 12,058,624   约 4 GiB
p55 userdata: 12,058,625 – 61,071,326   约 23.37 GiB，f2fs
```

这是当前 AUM-AL00 32GB 本机实测值。

### 2GB + 16GB profile

4PDA 16GB 示例：

```text
p54 system:    3,670,016 – 12,058,624   约 4 GiB
p55 userdata: 12,058,625 – 21,491,679   约 4.5 GiB，f2fs
```

注意：这是 **16GB 机型示例**，不能用于当前 32GB 机器。实际打包时必须从 2+16 真机或原厂 GPT 读取 `p55` 末扇区确认。

## 自动检测字段

ZIP 内脚本启动后必须先采集：

```text
设备型号：
  ro.product.vendor.model
  ro.product.vendor.device
  ro.hw.oemName
  vendor/build.prop fingerprint

存储容量：
  blockdev --getsize64 /dev/block/mmcblk0
  parted unit s print 中 p54/p55 的 Start / End

内存容量：
  /proc/meminfo MemTotal

当前系统：
  ro.build.display.id
  ro.build.version.release
```

然后匹配：

```text
profiles/<MODEL>_<RAM>_<STORAGE>.env
```

例如：

```text
profiles/AUM-AL00_2G_32G.env
profiles/AUM-AL20_3G_32G.env
profiles/AUM-AL00_2G_16G.env
profiles/AUM-TL00_2G_32G.env
```

如果检测不到 profile，脚本必须中止，不能猜测。

## 推荐的 ZIP 结构

```text
Honor7A_MultiModel_OneClick.zip
├── META-INF/com/google/android/update-binary
├── tools/
│   ├── common.sh
│   ├── detect_profile.sh
│   ├── expand_system_dynamic.sh
│   └── flash_selected.sh
├── profiles/
│   ├── AUM-AL00_2G_32G.env
│   ├── AUM-AL20_3G_32G.env
│   ├── AUM-AL00_2G_16G.env
│   └── AUM-TL00_2G_32G.env
├── images/
│   ├── miui12/
│   │   └── system.img.raw
│   ├── los17/
│   │   └── system.img.raw
│   ├── kernels/
│   │   ├── p41_p1a.img
│   │   ├── p41_v3_all.img
│   │   └── p41_factory.img
│   ├── vendor/
│   │   ├── AUM-AL00_vendor.img
│   │   └── AUM-AL20_vendor.img
│   └── ramdisk/
│       ├── AUM-AL00_ramdisk.img
│       └── AUM-AL20_ramdisk.img
└── tools_bin/
    ├── parted
    ├── mke2fs
    ├── make_f2fs
    └── resize2fs
```

## 2+16 特别注意

```text
MIUI 12 Global GSI + 2GB RAM 内存压力明显；
不建议再开 AOSP low_ram 全局模式，除非单独验证；
userdata 扩完约 4.5GiB，应用安装空间有限；
zram 1.5GB 会占用 userdata 或 swap 空间策略需复核；
Open Camera 与轻量应用更适合。
```

## 3+32 特别注意

```text
当前全部修复和 root 检测审计主要基于 32GB AUM-AL00；
若 AUM-AL20 有后置指纹/双摄，指纹录入仍受 Settings 缺 Activity 限制；
MIUI 相机私有 vendor tag 问题仍存在；
vendor/cust 必须与机型匹配，不能直接套 AL00 vendor。
```

## 一键体验

对用户来说仍然可以是一键：

1. 放 ZIP 到外置 SD/OTG；
2. 创建确认文件 `CONFIRM_WIPE_DATA`；
3. 可选创建 `ROM=miui12` / `ROM=los17`、`KERNEL=p1a` / `v3all` / `factory`；
4. TWRP 安装 ZIP；
5. 脚本自动检测机型与存储容量，选择 profile，扩容并刷入。

但底层必须 refusal-first：**检测不匹配就停，不猜、不强行刷。**

---

## English Version

# Multi-Model / Multi-Capacity One-Click Flash Package Design

## Goal

Extend the local one-click flashing tool from the single `AUM-AL00 32GB` profile to:

```text
3GB + 32GB devices
2GB + 16GB devices
different AUM submodels / CUST / model names
```

The goal is **not** to make one universal image that flashes every model.  
The goal is:

> **one tool framework + per-model/per-storage profiles + strict detection + matching images.**

## Why one ZIP cannot safely flash every model

The extracted stock firmware archive contains multiple model-specific subpackages, for example:

```text
AUM-AL00A_all_cn
AUM-AL20B_all_cn
AUM-AL30B_all_cn
AUM-TL00A_cmccco_cn
AUM-TL20B_cmccco_cn
AUM-TL30B_cmccco_cn
```

These correspond to different models, CUST branches, carriers, camera/fingerprint configurations, and hardware variants.  
Different CUST and hardware configurations cannot be solved by changing only `ro.product.model`, and vendor/cust/oeminfo must never be mixed blindly.

Red lines:

```text
Only use model/version/cust information from the stock package as profile source data;
do not cross-flash vendor/cust/modemst/oeminfo/persist between models;
do not hardcode the 3+32 partition table onto 2+16 devices.
```

## Expansion profiles

### Validated 3GB + 32GB profile

```text
p54 system:    3,670,016 – 12,058,624   about 4 GiB
p55 userdata: 12,058,625 – 61,071,326   about 23.37 GiB, f2fs
```

This is the verified layout on the current AUM-AL00 32GB device.

### 2GB + 16GB profile

4PDA 16GB example:

```text
p54 system:    3,670,016 – 12,058,624   about 4 GiB
p55 userdata: 12,058,625 – 21,491,679   about 4.5 GiB, f2fs
```

Important: this is a **16GB example**, not for the current 32GB device. A real 2+16 device or its stock GPT must be verified before packaging.

## Detection fields

The ZIP script must collect:

```text
Model:
  ro.product.vendor.model
  ro.product.vendor.device
  ro.hw.oemName
  vendor/build.prop fingerprint

Storage:
  blockdev --getsize64 /dev/block/mmcblk0
  p54/p55 Start / End from parted unit s print

Memory:
  /proc/meminfo MemTotal

Current OS:
  ro.build.display.id
  ro.build.version.release
```

Then match:

```text
profiles/<MODEL>_<RAM>_<STORAGE>.env
```

Examples:

```text
profiles/AUM-AL00_2G_32G.env
profiles/AUM-AL20_3G_32G.env
profiles/AUM-AL00_2G_16G.env
profiles/AUM-TL00_2G_32G.env
```

If no profile matches, the script must abort. No guessing.

## Recommended ZIP layout

```text
Honor7A_MultiModel_OneClick.zip
├── META-INF/com/google/android/update-binary
├── tools/
│   ├── common.sh
│   ├── detect_profile.sh
│   ├── expand_system_dynamic.sh
│   └── flash_selected.sh
├── profiles/
│   ├── AUM-AL00_2G_32G.env
│   ├── AUM-AL20_3G_32G.env
│   ├── AUM-AL00_2G_16G.env
│   └── AUM-TL00_2G_32G.env
├── images/
│   ├── miui12/
│   │   └── system.img.raw
│   ├── los17/
│   │   └── system.img.raw
│   ├── kernels/
│   │   ├── p41_p1a.img
│   │   ├── p41_v3_all.img
│   │   └── p41_factory.img
│   ├── vendor/
│   │   ├── AUM-AL00_vendor.img
│   │   └── AUM-AL20_vendor.img
│   └── ramdisk/
│       ├── AUM-AL00_ramdisk.img
│       └── AUM-AL20_ramdisk.img
└── tools_bin/
    ├── parted
    ├── mke2fs
    ├── make_f2fs
    └── resize2fs
```

## 2+16 special notes

```text
MIUI 12 Global GSI + 2GB RAM has noticeable memory pressure;
do not enable global AOSP low_ram unless separately validated;
userdata after expansion is only about 4.5GiB, so app space is limited;
zram 1.5GB and swap/userdata behavior need review;
Open Camera and lightweight apps are recommended.
```

## 3+32 special notes

```text
All current fixes and root detection audits are mainly based on 32GB AUM-AL00;
if AUM-AL20 has rear fingerprint/dual camera, fingerprint enrollment remains blocked by missing Settings activities;
MIUI camera private vendor tag issue remains;
vendor/cust must match the exact model and must not be copied from AL00 blindly.
```

## User experience

For the user, it can still feel like one click:

1. Put the ZIP on external SD/OTG;
2. Create `CONFIRM_WIPE_DATA`;
3. Optionally create `ROM=miui12` / `ROM=los17` and `KERNEL=p1a` / `v3all` / `factory`;
4. Install the ZIP in TWRP;
5. The script detects model and storage, selects the profile, expands partitions, and flashes.

Internally, the rule is refusal-first: **if detection does not match, stop. Never guess or force-flash.**
