# Linux fixes and settings for the Dell G5 15 SE (5505)

For the Ryzen + RX 5600M model.

> [!WARNING]
> **Use this at your own risk.** It touches ACPI tables, boot images, fan control and hidden BIOS settings. It comes with no warranty, and I'm not
> responsible for damage, data loss or a laptop that doesn't boot. Back up first.
>
> **Before running any script or copying any config, read it and check that it fits your system**: laptop model, BIOS version, distro, boot setup and PCI
> addresses. They were written for one laptop and don't check everything themselves.

Tested on one laptop: Ryzen 5 4600H, BIOS 1.13.0, Arch Linux, linux-zen 7.3.10. It has a modified GPU VBIOS and improved cooling.

| Folder | What it is |
|---|---|
| [`sleep/`](sleep) | Fix: the laptop wakes about a second after going to sleep if the dGPU was on |
| [`rebar/`](rebar) | Fix: Resizable BAR (8 GB instead of 256 MB) without the freeze when the dGPU wakes up. BIOS 1.13.0 only |
| [`hibernation/`](hibernation) | Why hibernation fails and locks up the dGPU, and what fixed it here |
| [`bios/`](bios) | Unlock hidden BIOS settings from a USB stick, and the ones worth changing, such as CPPC |
| [`fans/`](fans) | nbfc fan control, the Fn+F7 key and a G-Mode toggle |
| [`docs/settings.md`](docs/settings.md) | Power setup and final GPU tuning values |

The parts are independent, except that sleep needs S3 turned on in the BIOS first. The sleep and ReBAR fixes need no patched kernel and no flashing.

This is a record of what worked on my laptop. Fork it and adapt it as you like.

## Made with AI

Researched and built with Claude Code and Codex, and tested on my own laptop. An AI assistant can help you set this up too. Have it read the
README and check your BIOS version first, and don't let it bypass the safety checks.

## Credits

- **SUNGOLDSV (Suraaj Vashisht)** found the cause of the ReBAR wake freeze and made the first fix:
  [comment in drm/amd #1707](https://gitlab.freedesktop.org/drm/amd/-/work_items/1707#note_3872712). `rebar/` applies that finding in a different way.
- **Simon May (@Socob)** opened [#1707](https://gitlab.freedesktop.org/drm/amd/-/issues/1707) in 2021 and found the kernel change that exposed the
  freeze. Thanks also to the G5 SE owners who tested in that thread for years.
- **Satori** made the SREP config for this laptop that `bios/` builds on, and the custom VBIOS that this laptop's is based on.
- **SmokelessCPUv2** made SREP, and **DavidS95** hosts a backup of the original [Smokeless_UMAF](https://github.com/DavidS95/Smokeless_UMAF), whose beta download includes it.
- The fan config is based on the Xiaomi Mi Book one from [nbfc-linux](https://github.com/nbfc-linux/nbfc-linux), first adapted to the G5 by someone in the community.
- The [ArchWiki page for this laptop](https://wiki.archlinux.org/title/Dell_G5_SE_5505), a good place to start.
- [ACPICA](https://github.com/acpica/acpica), for `iasl` and `acpiexec`.

Not affiliated with Dell or AMD. My own work here is under the [MIT license](LICENSE). The fan config derives from nbfc-linux and stays under its GPL-3.0
license; the SREP config builds on Satori's work.
