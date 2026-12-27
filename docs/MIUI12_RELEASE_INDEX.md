# MIUI12 READY CURRENT 分卷发行索引

## 中文版

> 本页说明当前 AUM-AL00A / AUM-AL00 3GB+32GB 的 MIUI 12 Global GSI 修复态 READY 分卷包。  
> 大镜像不放主仓库树，统一放在 GitHub Release。

Release：

**https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready**

### 适用范围

```text
设备：AUM-AL00A / AUM-AL00
内存：3GB RAM 级别
存储：32GB eMMC
当前 p54 system：已扩到 4GiB
当前 p55 userdata：f2fs
```

### 这个包做什么

```text
刷入 p54 system：当前 MIUI12 Global GSI 修复态
刷入 p51 vendor：当前 vendor 兼容补丁态
刷入 p42 ramdisk：当前 MIUI ramdisk
刷入 p41 kernel：当前 p1a 内核
```

### 这个包不做什么

```text
不重新分区
不自动扩容 system
不清空 userdata
不写 p55 个人数据
不写 oeminfo / persist / modemst / nvme / frp / secure_storage
```

如果需要从**未扩容的原厂 2.47GiB system**开始，不能直接用这个 READY 包；需要先做 stock-to-expanded 流程并补齐 ARM64 `parted / mke2fs / make_f2fs`。当前框架里已有动态读取 GPT 的扩容脚本，但完整未扩容一键包尚未实机验证。

### 分卷与合并

Release 中的 5 个分卷：

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part1.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part2.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part3.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part4.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part5.zip
```

合并方式：

```text
Windows：运行 COMBINE_WINDOWS.bat
Linux/macOS：运行 sh combine_linux.sh
```

合并后得到：

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.zip
```

SHA-256：

```text
279da2cc24b68d838d0204dee24a5d625ee66d762fb0f1f22e846e306d98181b
```

解压这个压缩 ZIP 后得到完整可刷包：

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT.zip
```

SHA-256：

```text
505f50a4c560c638f3269a4a1d5a0b2713b41f97f35427dec945db53eaf48b63
```

在 hybrid TWRP 中安装这个内层 ZIP 即可。

### 已知边界

- 当前 SELinux 是真实 Permissive，不是 Enforcing，详见 `docs/MIUI12_KNOWN_LIMITATIONS.md`。
- 指纹录入流程仍受 Settings 缺少密码 Activity 限制。
- 不含 p55 userdata，不含账号、Wi‑Fi 密码、IMEI、序列号、ADB 公钥或原始未脱敏日志。

---

## English Version

This page indexes the current AUM-AL00A / AUM-AL00 3GB+32GB MIUI 12 Global GSI READY split release.

Release:

**https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready**

### Scope

```text
Device: AUM-AL00A / AUM-AL00
RAM: 3GB class
Storage: 32GB eMMC
p54 system: already expanded to 4GiB
p55 userdata: f2fs
```

### What it flashes

```text
p54 system  = current MIUI12 Global GSI repaired state
p51 vendor  = current vendor compatibility state
p42 ramdisk = current MIUI ramdisk
p41 kernel  = current p1a kernel
```

### What it does not do

```text
Does not repartition.
Does not auto-expand system.
Does not wipe userdata.
Does not write p55 personal data.
Does not touch oeminfo / persist / modemst / nvme / frp / secure_storage.
```

For a device still on the original unexpanded 2.47GiB system, do **not** use this READY package directly. A stock-to-expanded flow with verified ARM64 `parted / mke2fs / make_f2fs` is still required. The dynamic GPT expansion script exists in the framework, but the full unexpanded one-click package is not yet validated.

### Split volumes and recombination

Download all five parts:

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part1.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part2.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part3.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part4.zip
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.part5.zip
```

Recombine:

```text
Windows: run COMBINE_WINDOWS.bat
Linux/macOS: sh combine_linux.sh
```

This produces:

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT_COMPRESSED.zip
```

SHA-256:

```text
279da2cc24b68d838d0204dee24a5d625ee66d762fb0f1f22e846e306d98181b
```

Extract it to get the complete flashable ZIP:

```text
Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT.zip
```

SHA-256:

```text
505f50a4c560c638f3269a4a1d5a0b2713b41f97f35427dec945db53eaf48b63
```

Install the inner ZIP in hybrid TWRP.

### Known boundaries

- SELinux is real runtime Permissive, not Enforcing. See `docs/MIUI12_KNOWN_LIMITATIONS.md`.
- Fingerprint enrollment remains blocked by missing Settings password activities.
- No p55 userdata, accounts, Wi-Fi passwords, IMEI, serial, ADB keys, or raw unredacted logs.
