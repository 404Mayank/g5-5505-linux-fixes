# Hidden BIOS settings

SREP is a small program that starts from a USB stick and follows a config file. With this one, it unlocks the hidden parts of Dell's own BIOS menu.
The config is Satori's for this laptop, extended to show more settings and with clearer names.

SREP patches the menu in memory while it starts, so nothing is flashed. **The settings you change are saved, though, and a wrong one can stop
the laptop from booting.** Change one at a time and note the old value.

`SREP_Config.cfg` is for **stock BIOS 1.13.0 only**.

> [!IMPORTANT]
> Written for one laptop. Read the steps and check that they fit your system before you follow them.

## Use

1. Download `UMAF_BETA.zip` from [Smokeless_UMAF](https://github.com/DavidS95/Smokeless_UMAF) and unpack it to a FAT32 USB stick. Its boot file is
   SREP 0.1.4c. The other zip there has no SREP in it. Only the `EFI` folder and `SREP_Config.cfg` are needed.
2. **Replace the `SREP_Config.cfg` on the stick with the one from this folder before booting it.** UMAF's own config opens a generic AMD menu instead, and
   its README reports that the normal BIOS setup of some Dells stopped opening after using it. Their fix: boot UMAF, open Boot Manager and delete the
   "Misc" entry.
3. Turn Secure Boot off, press F12 at the Dell logo and pick the stick.

The BIOS setup opens with these tabs: Main, Dell, AMD+PCIe, Power, Security, Boot, Wireless, Info, Exit. Boot without the stick to get the normal menu back.

To undo a change, set the option back to its default. According to Satori's notes, some settings only go back after reflashing the same BIOS version.

**Think before updating the BIOS.** From 1.23.0 on, Dell reportedly blocks going back to older versions (not tested here). The [ReBAR fix](../rebar) and this
config need 1.13.0. Setting *UEFI Firmware Capsule Updates* (Security tab) to Disabled should keep Windows and `fwupd` from updating it on their own; that
isn't tested either. If ReBAR is installed, uninstall it before you update.

## Worth changing

| Setting | Where | Value | Why |
|---|---|---|---|
| CPPC CTRL | AMD+PCIe → AMD CBS → NBIO Common Options → SMU Common Options → CPPC | Enabled | Lets Linux use `amd_pstate`, see below |
| Sleep Mode | Dell | Force S3 | Real sleep instead of Modern Standby |
| S3/Modern Standby Support | AMD+PCIe → AMD PBS | S3 Enable | Same |
| Discrete GPU D3Cold HPD Support | AMD+PCIe → AMD PBS | Enabled | The dGPU was set this way here, and powers off when idle |
| UMA Frame buffer Size | AMD+PCIe → AMD CBS → NBIO Common Options → GFX Configuration (shown once *iGPU Configuration* there is `UMA_SPECIFIED`) | 1G | It was set to 4 GB here, which is RAM the system can't use |
| PSPP Policy | AMD+PCIe → PCI Express Configurations | Performance | NVMe drives ran at half speed with Balanced-High. No difference in idle power |
| SmartShift, both switches | 1. Dell → SmartShift: Disabled. 2. AMD+PCIe → AMD CBS → NBIO Common Options → SMU Common Options → SmartShift Control: Manual, then SmartShift Enable: Disable | Off | Stops the firmware from shifting power between CPU and GPU, so you control the GPU's power limit yourself |
| CPU Heat Limit Code (Dell's name: Active Thermal Mode) | Dell | 151 or 156 | CPU temperature limit: 151 = 92 °C (default), 156 = 95 °C. Higher means hotter and louder, and the gain was not measured |
| Fast Boot | Boot | Minimal | The firmware part of startup went from about 11 s to 8.2 s, probably from this. Other settings changed at the same time |

For the iGPU memory, Satori's guide also turns on IOMMU and PCIe ARI, raises *Above 4GB MMIO Limit* (AMD PBS) from 40 to 43 bits, and sets *UMA Version* to
Non-Legacy. This laptop has all of them set. Whether they are needed was not tested.

A changed UMA size makes an existing hibernation image unusable, so shut down fully first.

## Don't touch

**Custom Pstate0 / Pstate0 VID** (AMD CBS): UMAF's README lists the P-state VID as able to brick a laptop.

## CPPC

With CPPC off, Linux can't use `amd_pstate` and falls back to `acpi-cpufreq`, which has a few fixed CPU speeds and doesn't go below 1.40 GHz. With it on, the CPU uses its full range,
down to about 400 MHz, and power profiles control how eager it is through the energy preference (EPP). Check with:

```
cat /sys/devices/system/cpu/amd_pstate/status   # active
```

Battery life with CPPC off was not measured.
