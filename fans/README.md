# Fans, Fn+F7 and G-Mode

> [!IMPORTANT]
> Written for one laptop. Read the files and check that they fit your system before you copy or run them.

## Fan control

Needs [nbfc-linux](https://github.com/nbfc-linux/nbfc-linux) (tested with 1.3.0) and the `alienware_wmi` kernel driver for the GPU temperature.

> [!WARNING]
> **Fans are off below 65 °C** and reach 100 % at 81 °C. The test laptop has improved cooling. On a stock one, lower the `UpThreshold` values
> and watch the temperatures under load. Don't use this file on another model: it writes to the embedded controller.

```
sudo cp "Dell Inc. G5 5505.json" /var/lib/nbfc/configs/
sudo cp nbfc.json /etc/nbfc/nbfc.json      # back up your own first
sudo systemctl enable --now nbfc_service
nbfc status
```

`nbfc.json` makes both fans follow the hottest of the CPU and Dell's sensors. Dell's GPU sensor reads about 15 °C below the GPU's hotspot.

The config is based on nbfc's `Xiaomi Mi Book (TM1613, TM1703).json`, which uses the same fan registers. Someone in the community adapted it to the G5.
The original runs the fans from 255 (off) to 40 (full), but the G5's are already at full speed at about 80, so nbfc showed only about
80 % there. `MaxSpeedValue` is 80 here, so full speed shows as 99–100 %. The fan curve is my own.

## Fn+F7

The key sends scancode 0x68. This maps it to F19, which you can bind to anything in your desktop:

```
sudo cp 90-g5-gmode-key.hwdb /etc/udev/hwdb.d/
sudo systemd-hwdb update && sudo udevadm trigger
```

Test it with `sudo evtest` or `wev`.

## G-Mode toggle

`gmode-toggle.sh` switches to the Performance profile and full fans, and back. It needs nbfc and power-profiles-daemon. Bind it to F19.

With `alienware_wmi`, the Performance profile already turns on Dell's G-Mode. nbfc keeps controlling the fans, so the script sets them to 100 % too.
In a 17-second full CPU load it was under 2 % faster than Balanced: its main use is cooling before a heavy load.
