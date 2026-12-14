# Contributing to `mhxx-decomp`

Welcome! Whether you are matching ARM11 C++ functions, naming MT Framework classes/globals, or improving our splitter/build scripts, every verified contribution helps.

## 1. Strict Legal & Clean-Room Rules
- **Never** commit or share ROMs, `.cia`/`.3ds`/`.cxi` files, `code.bin`, extracted game assets, encryption keys, or proprietary `armcc` / Nintendo SDK files.
- **Never** copy-paste decompiler output from leaked proprietary SDKs. Write clean-room C++ based strictly on the retail disassembly.
- Every symbol address or struct offset in `config/mhxx_v14/symbols.txt` must be verified against MHXX v1.4.0 (`SHA-256 6e1216036c60548394f1a9b8f8eecdb80f23948c604f180b05b0249e7997fa7b`).

## 2. How to Match Your First Function
1. Dump your own MHXX v1.4.0 `code.bin` to `orig/mhxx_v14/code.bin`.
2. Run the splitter:
   ```bash
   python tools/split_code.py --config config/mhxx_v14/config.json --code orig/mhxx_v14/code.bin
   ```
3. Open the repo in **objdiff** (GUI) — it reads `objdiff.json` automatically.
4. Pick an unmatched unit or small leaf function in `config/mhxx_v14/symbols.txt`.
5. Write matching C++ under `src/<category>/<unit>.cpp`, compile with `armcc` 4.1 (`--cpu=MPCore --apcs=/interwork -O3 -Otime --cpp`), and verify 100% instruction match in `objdiff`.
6. Regenerate the progress report:
   ```bash
   objdiff-cli report generate -o build/mhxx_v14/report.json
   ```

## 3. Naming Conventions (MT Framework Mobile)
MHXX follows Capcom's standard MT Framework naming prefixes (verified from 2,547 embedded RTTI strings in `.rodata`):
- `Mt*` — Core MT Framework engine classes (`MtObject`, `MtAllocator`, `MtArray`, `MtCollision*`)
- `s*` — Singletons / managers (`sVillage`, `sFlagChecker`, `sEnemy`, `sLobby`)
- `u*` — Game units / actors (`uModel`, `uBaseModel`, `uFestActorModel`)
- `r*` — Resources (`rModel`, `rTexture`, `rMotionList`)
- `c*` — Components / helpers
- `nn::*` — Nintendo CTR SDK (`CTR_SDK-11_5`)
