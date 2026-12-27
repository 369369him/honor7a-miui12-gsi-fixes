# Kernel Image Provenance and Hashes

These hashes are public research provenance only. **No kernel images or vendor DTBs are redistributed here.**

## p41 kernel image history

| Image | SHA-256 | Status / Notes |
|---|---|---|
| Factory p41 | `d263202a985271db73a122b26371f6c2fae8d14634210d4fb857c642c3d2d373` | Final factory rollback baseline, 58,720,256 B. |
| V1 KSU root | `a59b70a4472a0180aaf29bda40433249210d808f443797b87fb00da533502163` | BakaSU/ReSukiSU v4.2.0-rc3, no SUSFS hiding. |
| V2 / M3 P0 | `1810f63c1054fa9871a93cbbd0728347c91e67cfd6ea26962a7abb415f357de7` | SUSFS P0 4 features, 23 PASS / 0 FAIL. |
| V3 all / M4 | `f8213e587c9707a704cb55c97daa99f43cafee3b652fb2b94253ac68480b8e69` | 9 SUSFS features, 51 PASS / 0 FAIL; MIUI port root baseline. |
| sdfix3 | `db8bae94d698e23926967fff2fdbc579adb02a6ee72f98b5b2d69411fb46e621` | First stable MIUI 12 Global GSI boot (sdcardfs/SELinux panic fix). |
| sdfix5 final | `ea47304b33945453ea104a9d0129578f2cd978950cd2c4c6412036abe7d2d9ba` | True runtime Permissive; pre-p1a baseline. |
| p1a a1a2 v1 | `a35eb8fbc6cd1efe8769c99689b902d0b94667eb925c9709a938a0d813dfbe31` | Silences ART membarrier 283/389 and allows `logd.klogd` read `/proc/kmsg`; current research target. |

Factory p42 ramdisk:

```text
ramdisk_p42_orig.img SHA-256:
88cc869f2c30ce25a04545f255f6d2497d4315be14a6936abbc0f011721e045d
```

## Key kernel patch lineage

| Patch | File / Purpose |
|---|---|
| V1 KSU manual hook | BakaSU/ReSukiSU `v4.2.0-rc3`, `KSU_VERSION=35171`, GCC 4.9, `HZ=300`, `HUAWEI_CFI` disabled, `LOCALVERSION=-g966d209`. |
| M3 P0 SUSFS | `tools/kernel/v2_susfs_compat/` + `tools/kernel/7a_build_tools/m3_susfs_p0.py` + `make_config_v2.py`. |
| M4 full SUSFS | `tools/kernel/v3_susfs_compat/` + `m4_susfs_v3.py` + `make_config_v3.py` + `verify_v3.sh`. |
| sdfix2/sdfix3 | Not redistributed as full source tree here; device-specific `security/selinux/hooks.c` and `fs/sdcardfs/main.c` fixes for MIUI GSI sdcardfs options and SELinux panic. |
| sdfix5 | `security/selinux/selinuxfs.c::sel_write_enforce()` forces runtime Permissive. |
| p1a | `tools/kernel/p1a_kernel.patch`: `traps.c` silent `-ENOSYS` for 283/389, `printk.c` exact allow for `logd.klogd`. |

## Important non-kernel hashes

```text
MIUI 12 Global GSI archive:
  6f257387288a3094288a4e3e90a677119a70747326685604d096c983a5783364
MIUI 12 Global raw system image:
  54f43b6e5572a8259df1eb524c116794354414f7dfe09a4c1d8a79aa13e57c95
Factory EMUI8 firmware outer ZIP MD5:
  4223c5eac95ccc622eebd4b8c10a56e3  (password UPtools)
ReSukiSU v4.2.0-rc3 manager APK SHA-256:
  25657bc449439687608fffa04b4b586de90fc405e3dc6217bd997fc71ba0a0a1
Open Camera 1.57 F-Droid APK SHA-256:
  4a9c6d8c98d536e8858bb15c15aa405124e4190a23fe641e6e53cbeb35a930d9
Google Play services 26.49.34 APK SHA-256:
  76619825a8e0fb0fb40718c10357c5f59c82c57fd1356d52d5ce6041e2556c5b
DocumentsUI LOS17.1 APK SHA-256:
  e8c453cd22e7296c460f97e8b1f8ecfafd92a925e9eed8cc58b42b6d7e962037
```

Third-party APKs and firmware archives are **not** included in this repository; hashes are for verification.
