# AUM 各机型差异与原厂包结构分析

## 中文版

> 本页基于已解压的原厂 EMUI 8.0.0.204(C00) 多型号包逐层分析。  
> 只记录公开结构、文件名、大小、SHA-256 与推断，不包含 IMEI、序列号、用户数据或原厂镜像本体。

## 1. 当前这台机器的定位

用户确认：当前手机是**中国大陆售卖的 3GB RAM + 32GB 存储版本**。

此前实机读到的非个人字段：

```text
ro.hw.oemName=AUM-AL00A
ro.build.display.id=AUM-AL00 8.0.0.204(C00)
ro.build.fingerprint=HONOR/AUM-AL00/HWAUM-Q:8.0.0/HONORAUM-AL00/204(C00):user/release-keys
MemTotal=2905320 kB
eMMC total sectors=61071360
p54 system=4GiB expanded
p55 userdata=about 23.37GiB f2fs
```

结论：

> 这台机器应按 **AUM-AL00A / AUM-AL00，国行 all_cn，3GB+32GB** 处理。  
> **不要因为 RAM 是 3GB 就把它误判成 AUM-AL20B。**  
> 原厂包显示，软件型号分支和 RAM/存储规格并不是一一对应的。

历史资料中曾把 `AUM-AL00` 视作 2+32、`AUM-AL20` 视作 3+32，这是市场规格层面的常见说法；但就这台实机与原厂包校验结果看，软件刷写分支是 `AUM-AL00A_all_cn`，硬件容量是 3+32。

---

## 2. 原厂包不是按 2+16 / 3+32 分成不同 system/vendor

外层原厂包：

```text
Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ(1).zip
MD5: 4223c5eac95ccc622eebd4b8c10a56e3
解压密码: UPtools
```

解压后结构：

```text
Software/dload/
  update_sd.zip                              公共主包
  AUM-AL00A_all_cn/update_sd_AUM-AL00A_all_cn.zip
  AUM-AL20B_all_cn/update_sd_AUM-AL20B_all_cn.zip
  AUM-AL30B_all_cn/update_sd_AUM-AL30B_all_cn.zip
  AUM-TL00A_cmccco_cn/update_sd_AUM-TL00A_cmccco_cn.zip
  AUM-TL20B_cmccco_cn/update_sd_AUM-TL20B_cmccco_cn.zip
  AUM-TL30B_cmccco_cn/update_sd_AUM-TL30B_cmccco_cn.zip
```

### 公共主包 `update_sd.zip`

`update_sd.zip` 内的 `UPDATE.APP` 为 3,625,761,644 B，包含 32 个条目：

```text
SHA256RSA, CRC, AMSS_VERLIST, PACKAGE_TYPE, GPT,
RPM, TZ, SBL1, APDP, MSADP, MODEM, AMSS_VER, DSP,
CMNLIB, KEYMASTER, CMNLIB64, DEVCFG, LKSECAPP,
ABOOT, KERNEL, RAMDISK, RECOVERY_RAMDISK, RECOVERY_VENDOR,
ERECOVERY_KERNEL, ERECOVERY_RAMDIS, ERECOVERY_VENDOR,
SYSTEM, CACHE, ODM, VENDOR, PRODUCT, USERDATA
```

关键镜像大小：

| 镜像 | APP 内大小 |
|---|---:|
| `KERNEL` | 46,863,658 B |
| `RAMDISK` | 11,484,466 B |
| `RECOVERY_RAMDISK` | 30,373,174 B |
| `MODEM` | 100,663,298 B |
| `SYSTEM` | 2,586,086,340 B |
| `VENDOR` | 559,609,382 B |
| `PRODUCT` | 135,306,182 B |
| `ODM` | 16,192,586 B |

这些是 **所有 AUM 变体共享的公共主包**。  
所以：

```text
AUM-AL00A / AL20B / AL30B / TL00A / TL20B / TL30B
共用同一套 SYSTEM / VENDOR / PRODUCT / ODM / KERNEL / MODEM
```

2+16 / 3+32 的 RAM 与 eMMC 容量差异，不是靠不同 system/vendor 区分的。

---

## 3. 六个 variant 子包的真实差异

每个 variant 子包里只有少量差异条目，不含完整 system/vendor。

解析结果：

| variant | zip 大小 | CRC 大小 | CUST 大小 / SHA 前16 | VERSION 大小 / SHA 前16 |
|---|---:|---:|---|---|
| `AUM-AL00A_all_cn` | 733,982,639 | 62,266 | 154,002,804 / `a5dbaf1eb4611aee` | 12,477,632 / `a3fb549ff72c01d8` |
| `AUM-AL20B_all_cn` | 939,259,822 | 77,510 | 154,002,804 / `a5dbaf1eb4611aee` | 12,670,576 / `4482d0aa6696093e` |
| `AUM-AL30B_all_cn` | 939,242,871 | 77,504 | 154,002,804 / `a5dbaf1eb4611aee` | 12,551,588 / `6668a0a9900e4292` |
| `AUM-TL00A_cmccco_cn` | 751,642,750 | 63,090 | 122,954,968 / `7695a94493007745` | 17,138,856 / `85db7ea1c31b2c41` |
| `AUM-TL20B_cmccco_cn` | 1,074,403,470 | 86,912 | 122,954,968 / `7695a94493007745` | 17,393,204 / `c3bfcc2e8887f49f` |
| `AUM-TL30B_cmccco_cn` | 1,074,408,497 | 86,904 | 122,954,968 / `7695a94493007745` | 17,261,916 / `1e1c2718e6a6e9f1` |

### 关键发现

1. **AL00A / AL20B / AL30B 的 CUST 完全相同**  
   SHA-256 前 16 位都是 `a5dbaf1eb4611aee`。  
   说明国行公开版 all_cn 三个型号共用 CUST。

2. **TL00A / TL20B / TL30B 的 CUST 完全相同**  
   SHA-256 前 16 位都是 `7695a94493007745`。  
   说明移动定制 cmccco_cn 三个型号共用 CUST。

3. **all_cn 与 cmccco_cn 的主要差异是 CUST**  
   - all_cn CUST：154,002,804 B  
   - cmccco_cn CUST：122,954,968 B  
   差异约 31 MB，来自运营商定制配置。

4. **每个具体型号的 VERSION 与 CRC 不同**  
   具体型号身份主要靠 `VERSION` 和 `CRC` 区分，不是靠 system/vendor。

5. **所有 variant 的 `AMSS_VERLIST` 相同**  
   大小 2,458 B，SHA-256 前 16 位 `2c7ab1de665ea384`。  
   内含 103 条字符串：102 条 `AUM-AL20 8.0.0.*` 与 1 条 `AUM-AL00 8.0.0.1(C00)`。  
   这是多型号共用主包的历史版本清单，不能单独用来判定当前型号。

---

## 4. 机型差异总结

### 4.1 国行 all_cn 三个分支

```text
AUM-AL00A_all_cn
AUM-AL20B_all_cn
AUM-AL30B_all_cn
```

共同点：

```text
共用 SYSTEM / VENDOR / PRODUCT / ODM
共用 CUST
共用 AMSS_VERLIST
```

差异：

```text
VERSION 不同
CRC 不同
```

所以国行 all_cn 里，AL00A / AL20B / AL30B 不是三套完全不同的系统，而是同一公共主包 + 不同型号版本/校验配置。

### 4.2 移动定制 cmccco_cn 三个分支

```text
AUM-TL00A_cmccco_cn
AUM-TL20B_cmccco_cn
AUM-TL30B_cmccco_cn
```

共同点：

```text
共用 SYSTEM / VENDOR / PRODUCT / ODM
共用 TL CUST
共用 AMSS_VERLIST
```

差异：

```text
VERSION 不同
CRC 不同
```

与 all_cn 最大差异是 CUST，集中在运营商定制配置。

### 4.3 对当前 3+32 国行机器的实际意义

当前机器是国行 3+32，软件标识为 `AUM-AL00A`：

```text
对应分支：AUM-AL00A_all_cn
G System/Vendor：使用公共主包
CUST：all_cn CUST
VERSION：AL00A VERSION
CRC：AL00A CRC
```

不要因为它是 3+32 就强行套 `AUM-AL20B_all_cn` 的 VERSION/CRC。  
如果要纯原厂回滚或型号校验，应以实机 `ro.hw.oemName`、vendor fingerprint 与原厂 VERSION 为准。

---

## 5. 对 GSI/MIUI 移植的影响

对 MIUI GSI / LOS17.1 的影响：

```text
AUM-AL00A 与 AUM-AL20B 使用同一套公共 system/vendor/kernel/modem
所以 GSI 兼容层基本不需要为 AL00A / AL20B 分别重做
```

需要区分的是：

```text
型号 profile
ro.hw.oemName
RAM/存储容量
GPT/userdata 末扇区
原厂 VERSION/CRC/CUST
```

也就是说：

> 多机型刷机包应按“软件型号分支 + RAM/存储容量 + GPT”做 profile，而不是按“3GB RAM 就等于 AL20B”来猜。

当前正确 profile：

```text
AUM-AL00A_3G_32G
```

红线：

```text
不要把 cmccco_cn 的 CUST 刷进 all_cn
不要把 AL20B 的 VERSION/CRC 强刷到 AL00A
不要混刷 oeminfo / persist / modemst / nvme / frp / secure_storage
```

---

## English Version

This page analyzes the unpacked stock EMUI 8.0.0.204(C00) multi-model package.  
It records only public structure, filenames, sizes, SHA-256, and inferences. No IMEI, serial, user data, or stock image binaries are included.

### Current device position

The user confirmed the current phone is the **China mainland 3GB RAM + 32GB storage** variant.

Previously measured non-personal fields:

```text
ro.hw.oemName=AUM-AL00A
ro.build.display.id=AUM-AL00 8.0.0.204(C00)
ro.build.fingerprint=HONOR/AUM-AL00/HWAUM-Q:8.0.0/HONORAUM-AL00/204(C00):user/release-keys
MemTotal=2905320 kB
eMMC total sectors=61071360
p54 system=4GiB expanded
p55 userdata=about 23.37GiB f2fs
```

Conclusion:

> Treat this device as **AUM-AL00A / AUM-AL00, China open all_cn, 3GB+32GB**.  
> Do **not** reclassify it as AUM-AL20B just because it has 3GB RAM.  
> The original package shows that software model branch and RAM/storage size are not one-to-one.

### Stock package structure

Outer archive:

```text
Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ(1).zip
MD5: 4223c5eac95ccc622eebd4b8c10a56e3
Password: UPtools
```

Inside `Software/dload/` there is one common main package plus six variant packages.

The common main `update_sd.zip` contains `UPDATE.APP` with 32 entries including:

```text
GPT, RPM, TZ, SBL1, MODEM, KEYMASTER, ABOOT,
KERNEL, RAMDISK, RECOVERY_RAMDISK,
SYSTEM, ODM, VENDOR, PRODUCT, USERDATA
```

Key image sizes:

| Image | APP size |
|---|---:|
| `KERNEL` | 46,863,658 B |
| `RAMDISK` | 11,484,466 B |
| `RECOVERY_RAMDISK` | 30,373,174 B |
| `MODEM` | 100,663,298 B |
| `SYSTEM` | 2,586,086,340 B |
| `VENDOR` | 559,609,382 B |
| `PRODUCT` | 135,306,182 B |
| `ODM` | 16,192,586 B |

All AUM variants share this common main package. Differences such as 2+16 vs 3+32 are not implemented as separate full system/vendor packages.

### Variant differences

| variant | zip size | CRC size | CUST size / SHA16 | VERSION size / SHA16 |
|---|---:|---:|---|---|
| `AUM-AL00A_all_cn` | 733,982,639 | 62,266 | 154,002,804 / `a5dbaf1eb4611aee` | 12,477,632 / `a3fb549ff72c01d8` |
| `AUM-AL20B_all_cn` | 939,259,822 | 77,510 | 154,002,804 / `a5dbaf1eb4611aee` | 12,670,576 / `4482d0aa6696093e` |
| `AUM-AL30B_all_cn` | 939,242,871 | 77,504 | 154,002,804 / `a5dbaf1eb4611aee` | 12,551,588 / `6668a0a9900e4292` |
| `AUM-TL00A_cmccco_cn` | 751,642,750 | 63,090 | 122,954,968 / `7695a94493007745` | 17,138,856 / `85db7ea1c31b2c41` |
| `AUM-TL20B_cmccco_cn` | 1,074,403,470 | 86,912 | 122,954,968 / `7695a94493007745` | 17,393,204 / `c3bfcc2e8887f49f` |
| `AUM-TL30B_cmccco_cn` | 1,074,408,497 | 86,904 | 122,954,968 / `7695a94493007745` | 17,261,916 / `1e1c2718e6a6e9f1` |

Key findings:

1. `AL00A / AL20B / AL30B` all share the same all_cn CUST.
2. `TL00A / TL20B / TL30B` all share the same cmccco_cn CUST.
3. all_cn vs cmccco_cn differs mainly in CUST.
4. Each concrete model differs in VERSION and CRC.
5. All variants share the same `AMSS_VERLIST`: 2,458 B, SHA-256 prefix `2c7ab1de665ea384`.

### Impact on GSI / MIUI porting

For MIUI GSI / LOS17.1:

```text
AUM-AL00A and AUM-AL20B share the same common system/vendor/kernel/modem.
The GSI compatibility layer does not need to be rebuilt separately for AL00A vs AL20B.
```

What must be distinguished:

```text
software model branch
ro.hw.oemName
RAM/storage capacity
GPT/userdata end sector
stock VERSION/CRC/CUST
```

Correct current profile:

```text
AUM-AL00A_3G_32G
```

Do not force AL20B VERSION/CRC onto an AL00A device, and do not mix cmccco_cn CUST into all_cn.
