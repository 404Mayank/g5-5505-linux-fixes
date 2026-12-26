# Hibernation: "Failed to enter BACO state!"

**Symptom:** `systemctl hibernate` aborts and the dGPU is stuck until a restart. The kernel log shows:

```
amdgpu 0000:03:00.0: BACO reset
amdgpu 0000:03:00.0: Failed to enter BACO state!
amdgpu 0000:03:00.0: PM: pci_pm_freeze(): amdgpu_pmops_freeze [amdgpu] returns -5
```

## Cause

1. amdgpu resets the dGPU before hibernating. It uses BACO if it thinks the card supports it, and MODE1, a full reset, otherwise.
2. The VBIOS advertises MACO, a related feature, and the driver counts that as BACO support.
3. The GPU's firmware has BACO disabled (`pp_features` shows `BACO : disabled`), so the reset fails. MODE1 works on this card.

Normal sleep isn't affected, because the driver doesn't use BACO there. Dell's original VBIOS images have the same flags. The proper
fix belongs in amdgpu, which shouldn't pick BACO when the firmware doesn't run it.

`amdgpu.reset_method=2` is not a way out: it also applies to the iGPU, which came back broken from hibernation.

## What fixed it here

Clearing the MACO flag in the VBIOS, so that the driver picks MODE1 for the dGPU. It is bit 0x10 of `platform_caps` in the PowerPlay table
(0x15 → 0x05), plus the image checksum: two bytes in total.

There is no VBIOS file or flashing guide here. The change needs a modified VBIOS, and **a bad flash can leave the GPU dead** until its chip is
rewritten with an external programmer. Without it, use normal sleep.
