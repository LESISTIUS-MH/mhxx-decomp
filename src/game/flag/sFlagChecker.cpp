#include "types.h"

// Verified target: sFlagChecker::checkFlag @ 0x00B00458 (size 0x28, 40 bytes)
// MHXX v1.4.0 (CTR-P-AGQJ, Rabbit_R)
// Disassembly:
//   push  {r4, lr}
//   mov   r4, r0
//   mov   r2, #0
//   bl    sFlagChecker__validateIndex
//   ldrb  r2, [r4, r0, lsr #3]
//   and   r0, r0, #7
//   mov   r1, #1
//   ands  r0, r2, r1, lsl r0
//   movne r0, #1
//   pop   {r4, pc}
extern "C" u32 sFlagChecker__validateIndex(u8* self, u32 flag_id, u32 mode);

extern "C" bool sFlagChecker__checkFlag(u8* self, u32 flag_id) {
    u32 idx = sFlagChecker__validateIndex(self, flag_id, 0);
    return (self[idx >> 3] & (1u << (idx & 7))) != 0;
}
