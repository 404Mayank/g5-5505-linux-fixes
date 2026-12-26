/*
 * Dell G5 5505 SE: keep the dGPU root port's prefetchable window closed while
 * the firmware restores it on D3cold wake.
 *
 * On wake, \_SB.PCI0.GPP0.M241 programs the root port twice:
 *   M374 -> M371 (.., M350, 2)   boot-time window, from the buffer M350
 *   M377 -> M371 (.., M354, 4)   the window the OS had, saved in M354
 * M371 writes 0x24, 0x28 (base upper), 0x2C (limit upper). With an OS window
 * below the boot-time one, the second pass pairs the new base with the old
 * limit, and the window covers the iGPU's BARs until 0x2C is written.
 *
 * Clearing the limit-upper dword in M350 leaves base > limit from the first
 * pass until the last write of the second one, so no intermediate window exists.
 *
 * This table is added, it replaces nothing. It runs once, at load. It has no
 * methods, strings or buffers on purpose: the memory it is loaded to is not
 * part of a hibernation image, so nothing may refer to it later.
 *
 * _STA of GRB0001 is 0x0B if the change was made and 0 if not.
 */
DefinitionBlock ("", "SSDT", 2, "G5RBAR", "GPP0PREF", 0x00000001)
{
    External (\_SB.PCI0.GPP0.M350, BuffObj)
    External (\_SB.PCI0.GPP0.M353, BuffObj)
    External (\_SB.PCI0.GPP0.M371, MethodObj)
    External (\_SB.PCI0.GPP0.M374, MethodObj)
    External (\_SB.PCI0.GPP0.M377, MethodObj)

    Device (\_SB.GRBR)
    {
        Name (_HID, EisaId ("GRB0001"))
        Name (_STA, Zero)
    }

    If (CondRefOf (\_SB.PCI0.GPP0.M371) && CondRefOf (\_SB.PCI0.GPP0.M374) &&
        CondRefOf (\_SB.PCI0.GPP0.M377) && CondRefOf (\_SB.PCI0.GPP0.M350) &&
        CondRefOf (\_SB.PCI0.GPP0.M353))
    {
        If ((ObjectType (\_SB.PCI0.GPP0.M350) == 3) && (ObjectType (\_SB.PCI0.GPP0.M353) == 3))
        {
            If ((SizeOf (\_SB.PCI0.GPP0.M350) == 0x18) && (SizeOf (\_SB.PCI0.GPP0.M353) == 0x18))
            {
                /*
                 * M353 + 0x10: PCI ID of the dGPU, 1002:731f
                 * M350 + 0x04: root bus 0, secondary bus 1
                 * M350 + 0x0C, + 0x0E: 64-bit prefetchable window
                 * M350 + 0x10, + 0x14: base upper and limit upper, equal and not 0
                 */
                If ((DerefOf (\_SB.PCI0.GPP0.M353 [0x10]) == 0x02) &&
                    (DerefOf (\_SB.PCI0.GPP0.M353 [0x11]) == 0x10) &&
                    (DerefOf (\_SB.PCI0.GPP0.M353 [0x12]) == 0x1F) &&
                    (DerefOf (\_SB.PCI0.GPP0.M353 [0x13]) == 0x73) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x04]) == 0x00) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x05]) == 0x01) &&
                    ((DerefOf (\_SB.PCI0.GPP0.M350 [0x0C]) & 0x0F) == 0x01) &&
                    ((DerefOf (\_SB.PCI0.GPP0.M350 [0x0E]) & 0x0F) == 0x01) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x10]) == DerefOf (\_SB.PCI0.GPP0.M350 [0x14])) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x11]) == DerefOf (\_SB.PCI0.GPP0.M350 [0x15])) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x12]) == DerefOf (\_SB.PCI0.GPP0.M350 [0x16])) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x13]) == DerefOf (\_SB.PCI0.GPP0.M350 [0x17])) &&
                    (DerefOf (\_SB.PCI0.GPP0.M350 [0x14]) || DerefOf (\_SB.PCI0.GPP0.M350 [0x15]) ||
                     DerefOf (\_SB.PCI0.GPP0.M350 [0x16]) || DerefOf (\_SB.PCI0.GPP0.M350 [0x17])))
                {
                    \_SB.PCI0.GPP0.M350 [0x14] = Zero
                    \_SB.PCI0.GPP0.M350 [0x15] = Zero
                    \_SB.PCI0.GPP0.M350 [0x16] = Zero
                    \_SB.PCI0.GPP0.M350 [0x17] = Zero

                    If (!(DerefOf (\_SB.PCI0.GPP0.M350 [0x14]) || DerefOf (\_SB.PCI0.GPP0.M350 [0x15]) ||
                          DerefOf (\_SB.PCI0.GPP0.M350 [0x16]) || DerefOf (\_SB.PCI0.GPP0.M350 [0x17])))
                    {
                        \_SB.GRBR._STA = 0x0B
                    }
                }
            }
        }
    }
}
