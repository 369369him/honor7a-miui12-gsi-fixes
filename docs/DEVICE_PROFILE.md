# Device Profile

## Identity

```text
Device:        HONOR AUM-AL00 / HWAUM-Q
Market name:   Honor 7A / 荣耀畅玩 7A
SoC:           Qualcomm MSM8937
Android:       10 / SDK 29 (MIUI 12 Global GSI)
Vendor base:   EMUI 8.0.0.204(C00)
Kernel:        3.18.66-g966d209, custom p41
Root:          KernelSU / ReSukiSU (ksud 4.2.0-rc3)
```

## Mixed identity properties (expected for GSI + EMUI vendor)

```text
ro.build.display.id=AUM-AL00 8.0.0.204(C00)
ro.build.fingerprint=HONOR/AUM-AL00/HWAUM-Q:8.0.0/HONORAUM-AL00/204(C00):user/release-keys
ro.vendor.build.fingerprint=HONOR/AUM-AL00/HWAUM-Q:8.0.0/HONORAUM-AL00/204(C00):user/release-keys
ro.product.brand=Android
ro.product.manufacturer=Xiaomi
ro.product.device=msm8937_64
ro.product.name=msm8937_64
ro.product.system.model=Redmi 8
ro.product.system.device=olive
```

This is a normal consequence of combining a Redmi 8 / olive based MIUI Global GSI with Honor7A AUM-AL00 vendor/odm/cust. Changing only top-level props does not make the device a real Redmi 8 or a real unmodified Honor EMUI8 device.

## Region / locale snapshot

```text
ro.miui.build.region=global
ro.product.locale=en-GB
ro.product.locale.region=CN
persist.sys.locale=zh-CN
ro.hw.country=cn
gsm.operator.iso-country=cn,cn
gsm.sim.operator.iso-country=cn,cn
ro.carrier=unknown
persist.sys.cota.carrier=XM
```

Recommendation: keep `ro.miui.build.region=global` and avoid forcing it to `cn` on a Global GSI. If needed, only align locale fields to `zh-CN` / `zh` / `CN`.

## Memory / low-RAM

```text
MemTotal:     ~2.7 GB
zram0:        1.5 GB
ro.config.hw_low_ram=false
ro.config.low_ram=<unset>
```

AOSP low-RAM mode is not enabled. Enabling `ro.config.low_ram=true` globally changes system-wide memory policy and is not recommended without long-term testing. Per-app `ActivityManager.isLowRamDevice()` spoofing is possible only with a process-level hook framework.

## Hardware notes

- Single bottom speaker + single earpiece. No stereo dual speaker.
- Bottom speaker PA: NXP TFA9872, I2C `2-0034`, mono, `speaker_pa=tfa9872`, `smartpa_num=1`, `stero_smartpa=0`.
- Only 5 sensors exposed: accelerometer, light, proximity, step counter, significant motion. No magnetometer/compass or gyroscope in hardware/ODM.
