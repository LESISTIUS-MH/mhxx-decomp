#include "types.h"

// Verified target: sFlagChecker::checkFlag @ 0x00B00458 (size 0x28, 40 bytes)
// MHXX v1.4.0 (CTR-P-AGQJ, Rabbit_R)
// TODO: Match against ARMCC 4.1 disassembly in objdiff.
extern "C" bool sFlagChecker__checkFlag(void* self, u32 flag_id);
