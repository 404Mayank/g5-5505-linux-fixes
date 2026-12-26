# Resizable BAR on the Dell G5 5505 SE

amdgpu leaves the dGPU's BAR at 256 MB on this laptop, because resizing it caused random freezes when the dGPU woke up. The freeze comes
from the firmware: while the dGPU wakes, its PCIe window briefly covers the iGPU's memory. SUNGOLDSV found this
([drm/amd #1707](https://gitlab.freedesktop.org/drm/amd/-/issues/1707)).

This adds an extra boot entry, `g5-rebar.efi`, with two additions in its initramfs:

1. `g5rebar.aml`, a small ACPI table that closes that hole.
2. A hook that sets the dGPU's BAR0 to 8 GB before amdgpu loads. Off until you turn it on.

The kernel and amdgpu stay stock, and your other boot entries stay as they are. Every kernel update through pacman rebuilds the entry.

> [!IMPORTANT]
> Written for one laptop. Read the scripts and check that they fit your system before you run them.

## Requirements

- Dell G5 5505 with **BIOS 1.13.0**. The installer refuses other versions; don't bypass that. The ACPI table itself only checks that the firmware's
  data has the expected layout. The exact checksum of the firmware code is compared later, by the hook, before it resizes the BAR.
- Arch Linux or a derivative with mkinitcpio, the busybox initramfs (`udev` hook, not `systemd`) and `resume` in `HOOKS` if you hibernate.
- No early amdgpu: remove `kms` from `HOOKS` and `amdgpu` from `MODULES` in `/etc/mkinitcpio.conf`. Arch has `kms` there by default. The BAR can only be resized
  before the driver loads. The installer checks this.
- Unified kernel images in `/efi/EFI/Linux`, started by systemd-boot, with the kernel command line in `/etc/kernel/cmdline`.
- Secure Boot off. Kernel lockdown blocks ACPI tables from the initramfs.
- 150 MB free on the ESP.

Tested only with *Above 4GB MMIO Limit* raised from 40 to 43 bits in the [hidden BIOS settings](../bios). The addresses on this page come from that setup and
will differ with another limit. The checks don't depend on them, but the default limit was never tried.

Only linux-zen was tested. For another kernel, set its package name on every command: `sudo KERNEL_PKG=linux ./g5-rebar install`.

## Commands

| Command | Does |
|---|---|
| `sudo ./g5-rebar install` | Adds the entry, ACPI table only |
| `sudo ./g5-rebar resize on` / `off` | Turns the resize on or off and rebuilds the entry |
| `systemctl reboot --boot-loader-entry=g5-rebar.efi` | Boots it once. The next boot is the default entry again |
| `./verify` | Shows whether both parts are active |
| `./wake-test [N]` | N dGPU power-off/wake cycles, stops at the first GPU error |
| `sudo ./g5-rebar uninstall` | Removes everything |

If the entry doesn't boot or freezes: hold the power button, start normally, and the default entry comes up unchanged. If you made
`g5-rebar.efi` the default, hold Space at power-on and pick your old entry.

**Uninstall this before updating the BIOS** (`sudo ./g5-rebar uninstall`). The BIOS version is only checked at install. After an update the ACPI table would
still load and rely on its own, looser checks.

## Test plan

All four stages passed on the laptop this was written on: 50 of 50 dGPU wakes clean, sleep and hibernation fine. It has been in daily use only since
25 December 2026, so long-term stability is unknown. Repeat the stages on yours.

Save open work before each stage. Do them in order; stop at the first failure.

### 1. ACPI table alone

`sudo ./g5-rebar install`, boot the entry, `./verify`.

- Pass: boot entry `g5-rebar.efi`, ACPI table `11`, hook `resize is off in the configuration`, BAR0 256 MB, no new errors. Then
  `glxgears` on the iGPU and `./wake-test 20` passes.
- ACPI table `0`: the firmware's data isn't as expected. `not loaded`: `sudo dmesg | grep -i 'table upgrade'`. Either way stop; the
  table changed nothing.
- Wake errors: the table is at fault, since nothing else changed. Uninstall.

This stage gives no benefit by itself. It shows that the table is harmless.

### 2. Resize

`sudo ./g5-rebar resize on`, boot the entry, `./verify`.

- Pass: hook `BAR0 is now 8192 MB`, visible VRAM 6128 of 6128 MB. The window should be `0x24=fff1ffe1 0x28=00000101 0x2c=00000103`
  (predicted from the kernel source; other values are fine if the hook accepted them).
- Then with `glxgears` or a video running on the iGPU: `./wake-test 50`, then a game on the dGPU, then a few days of normal use.
- Hook says BAR0 is at 256 MB: the reason is in the same line. Safe to keep using.
- dGPU missing or amdgpu errors at load: the address range the firmware advertises above 1 TB doesn't work. `resize off`.
- Freeze or ring timeout: note the last line of `~/g5-rebar-wake.log`, save `journalctl -b -1 -k`, then `resize off`. The freeze then has a
  second cause that this doesn't fix.

### 3. S3

`systemctl suspend`, wake, `./verify`, `./wake-test 5`. Three times. If the laptop wakes at once with the dGPU on, that is a separate problem: see [`../sleep`](../sleep).

- Pass: same BAR0 and window as in stage 2, no errors.
- Fail: `resize off`, repeat. If it passes then, the large BAR is the cause; if not, uninstall.

### 4. Hibernation

Skip this if hibernation didn't work before. With the original VBIOS it failed here with `Failed to enter BACO state!` and left the dGPU
stuck until a restart. That is a separate problem, see [`../hibernation`](../hibernation).

`systemctl hibernate`, power on, let the **default** entry resume. `./verify`, `./wake-test 5`. Twice, then once as suspend → wake → hibernate.

- Pass: the session is back, `./verify` still shows `g5-rebar.efi`'s values, `MODE1 reset` on `03:00.0` in the log.
- `Hibernate inconsistent memory map detected`: the firmware reported different RAM on the two boots. Not caused by this.
- Crash during resume: the session is lost, the next boot is normal. Uninstall.

Afterwards, keep it as a second entry, or make it the default with `default g5-rebar.efi` in `/efi/loader/loader.conf`. Undo that
line before you uninstall.

## The cause

On D3cold wake, `M241` in the firmware's SSDT13 programs the root port 00:01.1 twice through `M371`: first the boot-time window
(buffer `M350`), then the one Linux had (`M354`). Both times in the order 0x24, 0x28 (base upper), 0x2C (limit upper).

| Step, 8 GB BAR | Stock | With `g5rebar.aml` |
|---|---|---|
| 0x24 = c011b001 | 0x101b0000000–0x103c01fffff | same |
| 0x28 = 1f4 | closed | closed |
| 0x2C = 1f4 (0 with the table) | 0x1f4b0000000–0x1f4c01fffff | closed |
| 0x24 = fff1ffe1 | 0x1f4ffe00000–0x1f4ffffffff | closed |
| 0x28 = 101 | **0x101ffe00000–0x1f4ffffffff, covers the iGPU** | closed |
| 0x2C = 103 | 0x101ffe00000–0x103ffffffff | same |

The iGPU's BARs are at 0x1f490000000 and 0x1f4a0000000. With today's 256 MB BAR, Linux keeps the boot-time window, so every write
stores the value that is already there: no hazard.

`g5rebar.aml` sets the limit-upper dword in `M350` to 0. It checks the buffers and the dGPU's PCI ID first and does nothing if
they differ.

Rejected:

- **Replacing SSDT13**, as in the upstream report. That fix is sound: it changes the order only when restoring the window Linux had, which also
  avoids the overlap in a replay with BIOS 1.13.0. Loading it is the problem here. The kernel matches replacements by signature, OEM ID and OEM table ID, first
  come first served (`acpi_table_initrd_override()`), and thirteen tables on BIOS 1.13.0 share `AMD`/`AmdTable`. A single replacement with OEM
  revision 3 replaces SSDT2; with revision 2 nothing happens. SSDT13 also holds addresses that the firmware fills in at boot.
- **Writing 0x2C before 0x28 for every caller.** Unlike the upstream fix, this opens the same hole in the first pass.

## Why the resize survives

| Event | What restores the BAR (kernel 7.3.10-zen1) |
|---|---|
| amdgpu loads | It skips its own resize on this laptop but uses the size it finds: `amdgpu_device_resize_fb_bar()`, `gmc_v10_0_mc_init()` |
| D3cold wake | `pci_pm_runtime_resume()` → `pci_restore_state()`: size from the kernel's resource, then the BARs. The driver does nothing for BOCO |
| S3 | `pci_pm_resume_noirq()` → same. Bridges are written limit first (`pci_restore_config_space()`), so no hole there |
| Hibernation | `pci_pm_restore_noirq()` → same. The hook runs after the `resume` hook, so not at all when an image is resumed |
| MODE1 reset | `amdgpu_device_mode1_reset()` saves and restores the PCI state |

The table must be exactly one page long. `acpi/build.sh` pads it; the reason is in its header.

## If something it relies on changes

Every case below is built to end at 256 MB with a normal boot. The hook's refusals are tested, a real update is not.

| Change | Result |
|---|---|
| BIOS update with other tables or addresses | The table's own checks fail (`_STA` 0) or the hook's checksum of the firmware code does |
| Kernel stops accepting initrd tables | Marker device missing, no resize |
| Kernel drops `resource0_resize` or the 8 GB quirk (the GPU itself only advertises up to 1 GB) | No resize |
| Kernel places the window differently | The hook checks the result and goes back to 256 MB if it could reach the iGPU |
| The entry's image fails to build | Default and fallback are built before it and boot as usual; don't use the old `g5-rebar.efi` with a newer kernel |

Not covered: a later amdgpu that drops its Dell check (commit `5235053f443c`) would resize on the **default** entry too, without the ACPI table. Check
`Detected VRAM RAM=6128M, BAR=256M` in `dmesg` there if freezes ever come back.

## Tests

| Command | Checks |
|---|---|
| `tests/simulate-wake.py` | Runs the laptop's own AML in `acpiexec`, decodes the window after every write (reads the tables with sudo, ~2.5 min). The iGPU's address range is written into it for the 43-bit limit |
| `tests/test-hook.py SSDT13.aml` | Hook under the initramfs's busybox with a fake sysfs, 15 cases. The argument is a copy of `/sys/firmware/acpi/tables/SSDT13` |
| `tests/test-install.sh` | Install and uninstall in a temporary tree |
