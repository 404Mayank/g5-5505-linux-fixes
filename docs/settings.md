# Power setup and GPU values

## Power

- **CPPC on** in the hidden BIOS settings ([`bios/`](../bios)), with `amd_pstate=active` on the kernel command line.
- **power-profiles-daemon** as the only power manager. Don't run auto-cpufreq or TLP next to it.
- **Balanced on battery**, not Power Saver. Power Saver held the CPU at 1.40 GHz under load. Energy for the same job:

  | Profile on battery | 1 thread | 12 threads |
  |---|---|---|
  | Power Saver | 3.88 s, 9.8 J | 2.17 s, 13.1 J |
  | Balanced | 2.63 s, 6.9 J | 1.48 s, 11.0 J |

  At idle both used the same. In Chrome, Power Saver does save about 3.5 W while scrolling, because Chrome drops to 30 fps.
- **dGPU asleep** when unused: `cat /sys/bus/pci/devices/0000:03:00.0/power/runtime_status` should say `suspended`.
- **Some apps wake the dGPU just by starting**, because Vulkan opens every GPU to list them. mpv, Chrome and GTK 4 apps did here. Each wake took 8–12 s and peaked at
  about 76 W. For GTK 4 apps, set `GSK_RENDERER=gl` in your session's environment.
- **Brightness and keyboard light** are what is left. Going from 90 % to 40 % brightness saved 1.9 W, and turning the keyboard light off 0.7 W.

With 50 % brightness and the keyboard light off, the laptop idled at 7.6 W.

## GPU

> [!WARNING]
> These are the final values of one laptop with a **modified VBIOS and improved cooling**. Even there the GPU hotspot passed 100 °C in long benchmarks with
> full fans. Most stock laptops won't get close. Don't copy them.

| Setting | Value |
|---|---|
| Core | 1800 MHz at 960 mV, 1550 MHz at 825 mV |
| Memory | 800 MHz (1600 in Windows tools) |
| Core current limit | 90 A |
| Power limit | 125 W, on the charger |
