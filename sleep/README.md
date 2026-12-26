# Sleep: instant wake when the dGPU is on

**Symptom:** the laptop suspends and wakes again after 0.6–1.5 s if the dGPU was on. With the dGPU already off, it sleeps normally.
The firmware reports a power button press as the wake source, though nobody touched it. Another G5 SE owner described the same instant wake in 2022.

This is a workaround. A pause between the GPU driver suspending and the laptop entering S3 stops the false wake, but what needs that time is unknown.

## Install

> [!IMPORTANT]
> Written for one laptop. Read the scripts and check that they fit your system before you run them.

Needs systemd, S3 sleep (`cat /sys/power/mem_sleep` shows `[deep]`) and a kernel with `CONFIG_ACPI_CONFIGFS`. Kernel lockdown, which many
distros turn on with Secure Boot, blocks loading ACPI tables.

If `deep` is missing, S3 is still off in the BIOS. Turn it on first with the two sleep settings in [`../bios`](../bios). If it is listed
without brackets, add `mem_sleep_default=deep` to the kernel command line.

```
./install.sh
systemctl status g5-sleep-fix.service
```

Then start something on the dGPU and run `systemctl suspend`. Save your work first.

Undo with `./install.sh remove`.

## What it does

- `g5sleep.aml` adds the ACPI method `\_SI._SST`, which Linux calls right before S3 and this firmware lacks. It waits 2 s. Every suspend takes 2 s
  longer, with the screen black and the fans still on.
- `g5-dgpu-hold` is a systemd sleep hook. It keeps a dGPU that is on powered until after the wake. Without it, frozen programs make the card
  look idle, and it can lose power with work pending. It expects the dGPU at `0000:03:00.0` (`lspci`) and sets its power control back to `auto` after the wake.

## Test results

A pause of 0.4 s was too short, 1 s was enough. With the fix:

| dGPU | Result |
|---|---|
| On, idle | Slept 22 s, until the timer |
| 3D program at 99 % | Slept 21 s, program continued |
| llama.cpp writing, 93–96 % | Four sleeps of 20–22 s, same text as without sleeping |
| llama.cpp writing, lid closed | Slept 30 s, until the lid was opened |

Sleeps longer than 30 s with a busy dGPU are not tested, nor is the timed switch of suspend-then-hibernate.

These didn't cause it: GPU load, BAR size, PCIe wake permissions, SmartShift, PCIe speed.

To rebuild the table: `iasl g5sleep.asl`.
