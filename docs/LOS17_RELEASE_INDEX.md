# LOS17.1 镜像、内核与补丁发行索引

## 中文版

> 本页说明 Honor7A AUM-AL00 在 LineageOS 17.1 / Android 10 阶段的公开归档。  
> 大镜像不放主仓库树，统一放在 GitHub Releases，便于主仓库保持清晰。

Release：

**https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive**

### 这个阶段的实际状态

用户记忆基本准确：LOS17.1 系统本身在修好 VNDK 27→26、去掉 `/vendor/etc/fstab.qcom` 的 FBE、修好亮度后，日常使用几乎没什么大 bug；主要工作量集中在 **3.18 内核上的 KernelSU / SUSFS 隐藏与验证**。

### 关键文件

| 文件 | 说明 |
|---|---|
| `lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz` | 当时实机使用的社区 LOS17.1 Android10 A-only GSI 原始 xz，SHA-256 `636a5d7a…550ac` |
| `los17_raw.part1.bin`–`part5.bin` | 上述镜像解出的 raw ext4，按 500MB 分片；合并后为 `los17.1_avS_raw.img`，SHA-256 `6b8988e6…6439` |
| `los17_sparse.part1.bin`–`part4.bin` | sparse 镜像分片；合并后为 `los17.1_avS.img`，SHA-256 `2f911c58…3188` |
| `LOS17_saved_patches.zip` | 手机端保存的 VNDK/FBE/亮度补丁文件：原版与修改版 `libandroid_servers.so`、`fstab.qcom.orig/new`、`init.vndk-27.rc.orig` |
| `kernel_p41_orig.img` | LOS17 阶段原厂 p41 内核备份，SHA-256 `d263202a…d373` |
| `ramdisk_p42_orig.img` | 原厂 p42 ramdisk 备份，SHA-256 `88cc869f…045d` |
| `kernel_p41_7a_ksu_v1.img` | V1 内核 Root，SHA-256 `a59b70a4…2163` |
| `kernel_p41_7a_ksu_v2_susfs_p0.img` | V2 P0，四项 SUSFS，23 PASS，SHA-256 `1810f63c…7de7` |
| `kernel_p41_7a_ksu_v3_all_f8213e58.img` | **LOS17/Root/SUSFS 阶段最终 V3 all 内核**，SHA-256 `f8213e58…8e69`，9 项全开，51 PASS |
| `ReSukiSU_v4.2.0-rc3_35171-arm64-v8a-release.apk` | 对应 ReSukiSU 管理器，SHA-256 `25657bc4…a0a1` |
| `TWRP-3.3.0-msm8937_64-20190413.img` | 早期历史 Recovery；完整文件 SHA-256 `51430002…6fa6d2`，但本机后期使用 hybrid p41+sdfix3+p43 救援链，不建议直接用它启动 |
| `lineage-17.1-20261011-UNOFFICIAL-atu_l21.img.xz` | ATU-L21 参考镜像，非本机实刷系统，容易混淆，仅作归档 |

### 重要说明

1. **V3 all 的准确哈希是 `f8213e58…8e69`。**  
   `kernel-build/7a/out/kernel_p41_7a_ksu_v3_all.img` 当前同名文件哈希为 `db8bae94…e621`，那是后期 sdfix3 阶段的哈希，不是 LOS17 最终 V3 all。
2. **没有伪造历史自制 `CARD_FLASH.zip`。**  
   历史记录中有 `lineage-17.1-..._CARD_FLASH.zip`，SHA-256 `596315f1…a9e963`，但当前电脑未找到文件本体，因此只记录，不伪造上传。
3. **没有上传手机完整最终 LOS17 p54 system 镜像。**  
   当时手机上的完整最终 system 分区没有回传成整盘镜像；电脑里保存的是社区基线 + 手机端补丁原/改文件 + V3 all 内核。
4. 不包含 IMEI、序列号、Wi‑Fi 密码、账号、ADB 公钥、p55 userdata、个人文件或原始未脱敏日志。

### 分片合并

Release 中提供：

```text
COMBINE_LOS17_RAW_WINDOWS.bat
combine_los17_raw_linux.sh
COMBINE_LOS17_SPARSE_WINDOWS.bat
combine_los17_sparse_linux.sh
SHA256SUMS.txt
SHA256SUMS_SPLIT_LARGE.txt
README_LOS17_RELEASE.txt
```

---

## English Version

This page indexes the public archive of Honor7A AUM-AL00 LineageOS 17.1 / Android 10 artifacts.

Release:

**https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive**

Large images are kept in GitHub Releases rather than the main repository tree.

### Actual state of this phase

The user's memory is mostly accurate: after fixing VNDK 27→26, removing FBE from `/vendor/etc/fstab.qcom`, and fixing brightness, the LOS17.1 system itself had very few remaining bugs. Most work went into **custom 3.18 KernelSU / SUSFS kernel modifications and verification**.

### Key files

| File | Meaning |
|---|---|
| `lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz` | Community LOS17.1 Android10 A-only GSI actually used on the device, SHA-256 `636a5d7a…550ac` |
| `los17_raw.part1.bin`–`part5.bin` | Raw ext4 extracted image split into 500MB chunks; recombines to `los17.1_avS_raw.img`, SHA-256 `6b8988e6…6439` |
| `los17_sparse.part1.bin`–`part4.bin` | Sparse image split into chunks; recombines to `los17.1_avS.img`, SHA-256 `2f911c58…3188` |
| `LOS17_saved_patches.zip` | Saved phone-side VNDK/FBE/brightness patches: original and patched `libandroid_servers.so`, `fstab.qcom.orig/new`, `init.vndk-27.rc.orig` |
| `kernel_p41_orig.img` | Original p41 kernel backup, SHA-256 `d263202a…d373` |
| `ramdisk_p42_orig.img` | Original p42 ramdisk backup, SHA-256 `88cc869f…045d` |
| `kernel_p41_7a_ksu_v1.img` | V1 kernel Root, SHA-256 `a59b70a4…2163` |
| `kernel_p41_7a_ksu_v2_susfs_p0.img` | V2 P0, four SUSFS features, 23 PASS, SHA-256 `1810f63c…7de7` |
| `kernel_p41_7a_ksu_v3_all_f8213e58.img` | **Final LOS17/Root/SUSFS V3 all kernel**, SHA-256 `f8213e58…8e69`, 9 features enabled, 51 PASS |
| `ReSukiSU_v4.2.0-rc3_35171-arm64-v8a-release.apk` | Matching ReSukiSU manager, SHA-256 `25657bc4…a0a1` |
| `TWRP-3.3.0-msm8937_64-20190413.img` | Historical recovery; full file SHA-256 `51430002…6fa6d2`, but later rescue used hybrid p41+sdfix3+p43 |
| `lineage-17.1-20261011-UNOFFICIAL-atu_l21.img.xz` | ATU-L21 reference only, not flashed on this device |

### Important notes

1. **The correct V3 all hash is `f8213e58…8e69`.**  
   The same-named file `kernel-build/7a/out/kernel_p41_7a_ksu_v3_all.img` currently has hash `db8bae94…e621`, which belongs to the later sdfix3 phase, not the LOS17 final V3 all.
2. **The historical self-made `CARD_FLASH.zip` is not fabricated.**  
   It is documented as `596315f1…a9e963`, but the file itself is not currently present on disk.
3. **No full final phone-side LOS17 p54 system image exists in this archive.**  
   The archive contains the community baseline, saved phone-side patches, and the final V3 all kernel.
4. No IMEI, serial, Wi-Fi passwords, accounts, ADB keys, p55 userdata, personal files, or raw unredacted logs.

### Recombination

The release includes combine scripts and SHA-256 manifests:

```text
COMBINE_LOS17_RAW_WINDOWS.bat
combine_los17_raw_linux.sh
COMBINE_LOS17_SPARSE_WINDOWS.bat
combine_los17_sparse_linux.sh
SHA256SUMS.txt
SHA256SUMS_SPLIT_LARGE.txt
README_LOS17_RELEASE.txt
```
