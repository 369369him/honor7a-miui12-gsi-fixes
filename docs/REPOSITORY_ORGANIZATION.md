# GitHub 仓库整理说明 / Repository Organization

## 中文版

为了避免主仓库显得杂乱，本仓库按下面规则整理：

```text
docs/       说明文档、历史总史、镜像发行索引、免责声明、缺陷清单
tools/      自写脚本、补丁、校验工具、一键刷机框架
evidence/   脱敏后的只读诊断、检测器日志、校验和
README.md   双语总入口（中文在上，英文在下）
MANIFEST.sha256   主仓库树所有文件的 SHA-256
```

### 大文件在哪里

**大镜像不放主仓库树**，统一放 GitHub Releases：

1. MIUI12 READY CURRENT 分卷发布  
   `v1.0.0-aum-al00a-miui12-ready`  
   https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready

2. LOS17.1 镜像、内核与补丁归档  
   `v1.0.0-los17-archive`  
   https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive

每个 Release 都带：

```text
README 说明
SHA256SUMS
分卷合并脚本（如有）
```

### 版本边界

```text
LOS17.1 archive：
  社区 LOS17.1 GSI + 手机端 VNDK/FBE/亮度补丁 + V3 all 内核 + ReSukiSU 管理器

MIUI12 READY CURRENT：
  当前 4GiB 已扩容 AUM-AL00A 3+32 系统链镜像
  不含 p55 userdata，不清 data，不自动扩容

主仓库树：
  文档、脚本、证据、无镜像骨架包
```

---

## English Version

To keep the repository clean, files are organized as follows:

```text
docs/       Documentation, full history, release indexes, disclaimer, limitations
tools/      Original scripts, patches, validators, one-click flash framework
evidence/   Sanitized read-only diagnostics, detector logs, checksums
README.md   Bilingual entry point (Chinese first, English second)
MANIFEST.sha256   SHA-256 checksums for all files in the main tree
```

### Where large images live

**Large images are not stored in the main repository tree.** They are published in GitHub Releases:

1. MIUI12 READY CURRENT split release  
   `v1.0.0-aum-al00a-miui12-ready`  
   https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready

2. LOS17.1 images, kernels, manager, and saved patches archive  
   `v1.0.0-los17-archive`  
   https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive

Each release includes:

```text
README notes
SHA256SUMS
Combine scripts when split
```

### Scope boundaries

```text
LOS17.1 archive:
  Community LOS17.1 GSI + saved phone-side VNDK/FBE/brightness patches
  + final V3 all kernel + ReSukiSU manager

MIUI12 READY CURRENT:
  Current 4GiB-expanded AUM-AL00A 3+32 system-chain image
  No p55 userdata, no wipe, no auto-expand

Main repository tree:
  Documentation, scripts, evidence, no-image framework ZIPs
```
