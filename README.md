# mhxx-decomp

[![Discord](https://img.shields.io/badge/Discord-Monster%20Hunter%20Decompilers-5865F2?logo=discord&logoColor=white)](https://discord.gg/Qe9FjRCTgR)
[![ByteMatch](https://img.shields.io/badge/ByteMatch-Progress-10b981)](https://bytematch.dev/LESISTIUS-MH/mhxx-decomp)

An open-source, clean-room **matching C++ decompilation** project for **Monster Hunter XX (Double Cross)** on Nintendo 3DS (`CTR-P-AGQJ`, Update **v1.4.0**, title codename `Rabbit_R`).

> **Legal / Clean-Room Policy:** This repository contains **zero** copyrighted Capcom assets, game binaries (`code.bin`), ROMs, or proprietary compiler binaries (`armcc`). Contributors must supply their own legally dumped MHXX v1.4.0 `code.bin` and toolchain locally.

## Target Binary (Verified)

| Field | Value |
|---|---|
| **Game** | Monster Hunter XX (Nintendo 3DS, JP, Update v1.4.0) |
| **Title ID** | `0004000000197100` (Update `0004000E00197100`) |
| **ExHeader Codename** | `Rabbit_R` |
| **Nintendo SDK** | `CTR_SDK-11_5` (ARM11 / ARMCC 4.1) |
| **`code.bin` Size** | `13,045,760` bytes (`12.44 MiB`) |
| **`code.bin` SHA-256** | `6e1216036c60548394f1a9b8f8eecdb80f23948c604f180b05b0249e7997fa7b` |

### Section Layout (`ExHeader`)

| Section | Virtual Address | Size | Pages |
|---|---:|---:|---:|
| `.text` | `0x00100000` | `0x00AF2438` (`11,478,072 B`) | `2,803` |
| `.rodata` | `0x00BF3000` | `0x0013EF64` (`1,306,468 B`) | `319` |
| `.data` | `0x00D32000` | `0x0003ECA8` (`257,192 B`) | `63` |
| `.bss` | `0x00D71000` | `0x00072624` (`468,516 B`) | — |

## Quick Start

1. Place your dumped MHXX v1.4.0 `code.bin` at:
   ```text
   orig/mhxx_v14/code.bin
   ```
2. Split `code.bin` into target ARM32 ELF `.o` units and generate `objdiff.json`:
   ```bash
   python tools/split_code.py --config config/mhxx_v14/config.json --code orig/mhxx_v14/code.bin
   ```
3. *(Optional, for compiling & matching)* Place ARMCC 4.1 (`armcc`) in `tools/armcc/` (or on `PATH`), compile your `.cpp` units into `build/mhxx_v14/src/*.o`, and inspect diffs with [`objdiff`](https://github.com/encounter/objdiff):
   ```bash
   objdiff-cli report generate -o build/mhxx_v14/report.json
   ```

## Progress Tracking (`bytematch.dev`)

This repository is structured for [`objdiff`](https://github.com/encounter/objdiff) and [`bytematch.dev`](https://bytematch.dev) (drop-in successor to `decomp.dev`).

- Connect this GitHub repository on `bytematch.dev`.
- Upload `build/mhxx_v14/report.json` (via `bytematch.dev` upload API or committed progress report, matching how proprietary-compiler 3DS decomps like `mhvuze/mh4u-decomp` publish progress).

## Related Projects

- **MH4U (3DS):** [`mhvuze/mh4u-decomp`](https://bytematch.dev/mhvuze/mh4u-decomp)
- **MH2 Dos (PS2):** `Batenkaitos-dev/mh2-decomp`
- **MHTri (Wii):** `InusualZ/mhtri-decomp`

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, symbol naming conventions, and clean-room rules.
