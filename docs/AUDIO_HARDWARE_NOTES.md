# Audio Hardware Notes

## Speaker layout

Honor 7A has:

- One bottom external speaker (front lower-right)
- One bottom microphone (lower-left)
- One earpiece at the top

There are two sound emitters total, but only **one** external loudspeaker. There is no stereo dual-speaker hardware.

## Bottom speaker PA

```text
Chip:          NXP TFA9872
I2C:           2-0034
Audio path:    Quaternary MI2S, mono
Properties:    speaker_pa=tfa9872
               smartpa_num=1
               stero_smartpa=0
               MI2S_RX Channels=One
```

Key TFA9872 datasheet limits observed during research:

```text
VBAT operating:       2.7 - 5.5 V
VBAT absolute max:    -0.3 - 6 V
VDDD/VDDE operating:  1.65 - 1.95 V (typ 1.8 V)
VDDD/VDDE abs max:    -0.3 - 2.5 V
VDDP operating:       2.7 - 10 V
VBST typical:         9.5 V (9.32 - 9.68 V)
VBST/VDDP abs max:    -0.3 - 12 V
OUTA/OUTB abs max:    -0.3 - 12 V
OCP threshold min:    2 A (protection threshold, not continuous current)
Average output power: 8 ohm 5.1 W / 6 ohm 5.9 W / 4 ohm 6.0 W
Peak output power:    8 ohm 10.0 W / 6 ohm 11.8 W
Typical current:      122 mA at Po=380 mW, RL=6 ohm, VBAT=4.0 V
Idle current:         1.8 mA
Shutdown current:     1 uA
```

Debugfs `/sys/kernel/debug/tfa98xx-34/`:

- `TEMP` is an external temperature setting, not measured die temperature.
- `OTC` / `MTPEX` are calibration flags.
- `R` triggers calibration; do not read casually.

## Earpiece

Earpiece is driven by PM8937 internal codec (`msm8x16-wcd` / Cajon) RX1/EAR. Exposed controls are limited:

```text
EAR PA Gain POS_1P5_DB / POS_6_DB
EAR PA Boost ENABLE / DISABLE
RX1 Digital Volume=84
```

No public voltage/current telemetry or transducer rating is available. Any "earpiece left + speaker right" true stereo idea requires vendor audio HAL/DSP routing work, not only mixer/ALSA controls.
