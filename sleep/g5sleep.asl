/*
 * Dell G5 5505 SE: pause before S3 so that the laptop does not wake itself when the dGPU was running.
 *
 * Linux calls \_SI._SST (3) right after \_PTS when it enters S1-S3: all drivers are suspended and the
 * dGPU has been reset by then. This firmware has no _SST. Every other call (working, waking, S4) does nothing.
 */
DefinitionBlock ("", "SSDT", 2, "G5FIX", "G5SLEEP", 0x00000001)
{
    Scope (\_SI)
    {
        Method (_SST, 1, Serialized)
        {
            If ((Arg0 == 0x03))
            {
                Sleep (0x07D0)
            }
        }
    }
}
