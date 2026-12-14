#!/usr/bin/env python3
"""Split a legally dumped MHXX v1.4.0 code.bin into ARM32 ELF .o target units and generate objdiff.json.

Pure-Python ELF32 (EM_ARM / EABI5) emitter — requires no external binutils or copyrighted binaries.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from typing import Any

# ELF32 constants (ARM little-endian, EABI5)
EI_MAG = b"\x7fELF"
ELFCLASS32 = 1
ELFDATA2LSB = 1
EV_CURRENT = 1
ET_REL = 1
EM_ARM = 40
EF_ARM_EABI_VER5 = 0x05000000

SHT_NULL = 0
SHT_PROGBITS = 1
SHT_SYMTAB = 2
SHT_STRTAB = 3

SHF_ALLOC = 0x2
SHF_EXECINSTR = 0x4

STB_LOCAL = 0
STB_GLOBAL = 1
STT_NOTYPE = 0
STT_OBJECT = 1
STT_FUNC = 2
STT_SECTION = 3


def _hex(val: str | int) -> int:
    return int(val, 16) if isinstance(val, str) else int(val)


def parse_symbols(sym_path: Path) -> list[dict[str, Any]]:
    """Parse symbols.txt lines of the form:
    name = .text:0x00B00458; // type:function size:0x28
    """
    syms: list[dict[str, Any]] = []
    if not sym_path.is_file():
        return syms
    pat = re.compile(
        r"^\s*([A-Za-z0-9_:$@]+)\s*=\s*(\.[a-z]+):(0x[0-9A-Fa-f]+)\s*;\s*(?://\s*(.*))?$"
    )
    for raw in sym_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = pat.match(line)
        if not m:
            continue
        name, sec, addr_s, meta = m.group(1), m.group(2), m.group(3), m.group(4) or ""
        sym_type = "function" if "type:function" in meta else "object"
        sz_m = re.search(r"size:(0x[0-9A-Fa-f]+|\d+)", meta)
        size = int(sz_m.group(1), 0) if sz_m else 0
        syms.append(
            {
                "name": name,
                "section": sec,
                "vaddr": int(addr_s, 16),
                "type": sym_type,
                "size": size,
            }
        )
    return syms


def build_arm_relocatable_elf(text_bytes: bytes, unit_vaddr: int, unit_syms: list[dict[str, Any]]) -> bytes:
    """Build a minimal valid ARM32 ELF32 ET_REL (.o) containing .text, .symtab, .strtab, .shstrtab."""
    # Section indices:
    # 0: NULL
    # 1: .text
    # 2: .symtab
    # 3: .strtab
    # 4: .shstrtab
    shstrtab = bytearray(b"\x00")
    def add_shstr(s: str) -> int:
        off = len(shstrtab)
        shstrtab.extend(s.encode("ascii") + b"\x00")
        return off

    sh_name_text = add_shstr(".text")
    sh_name_symtab = add_shstr(".symtab")
    sh_name_strtab = add_shstr(".strtab")
    sh_name_shstrtab = add_shstr(".shstrtab")

    strtab = bytearray(b"\x00")
    def add_str(s: str) -> int:
        off = len(strtab)
        strtab.extend(s.encode("ascii") + b"\x00")
        return off

    # Local symbols first (required by ELF spec: sh_info = index of first non-local symbol)
    # 0: NULL symbol
    # 1: .text section symbol (local)
    # 2: $a mapping symbol at offset 0 (local ARM mapping symbol for objdiff/disassemblers)
    local_entries: list[bytes] = [
        struct.pack("<IIIBBH", 0, 0, 0, 0, 0, 0),
        struct.pack("<IIIBBH", 0, 0, 0, (STB_LOCAL << 4) | STT_SECTION, 0, 1),
        struct.pack("<IIIBBH", add_str("$a"), 0, 0, (STB_LOCAL << 4) | STT_NOTYPE, 0, 1),
    ]
    first_global = len(local_entries)

    global_entries: list[bytes] = []
    if not unit_syms:
        # Emit a default function symbol covering the unit if no explicit symbols match
        sym_name = f"fn_{unit_vaddr:08X}"
        global_entries.append(
            struct.pack(
                "<IIIBBH",
                add_str(sym_name),
                0,
                len(text_bytes),
                (STB_GLOBAL << 4) | STT_FUNC,
                0,
                1,
            )
        )
    else:
        for s in sorted(unit_syms, key=lambda x: x["vaddr"]):
            rel_off = s["vaddr"] - unit_vaddr
            sz = s["size"] if s["size"] > 0 else max(0, len(text_bytes) - rel_off)
            stt = STT_FUNC if s["type"] == "function" else STT_OBJECT
            global_entries.append(
                struct.pack(
                    "<IIIBBH",
                    add_str(s["name"]),
                    rel_off,
                    sz,
                    (STB_GLOBAL << 4) | stt,
                    0,
                    1,
                )
            )

    symtab = b"".join(local_entries + global_entries)

    def pad4(buf: bytes) -> bytes:
        rem = len(buf) % 4
        return buf if rem == 0 else buf + (b"\x00" * (4 - rem))

    ehdr_size = 52
    off_text = ehdr_size
    text_padded = pad4(text_bytes)

    off_symtab = off_text + len(text_padded)
    symtab_padded = pad4(symtab)

    off_strtab = off_symtab + len(symtab_padded)
    strtab_padded = pad4(bytes(strtab))

    off_shstrtab = off_strtab + len(strtab_padded)
    shstrtab_padded = pad4(bytes(shstrtab))

    off_shdr = off_shstrtab + len(shstrtab_padded)

    # ELF32 header
    e_ident = struct.pack(
        "<4sBBBBB7s",
        EI_MAG,
        ELFCLASS32,
        ELFDATA2LSB,
        EV_CURRENT,
        0,  # ELFOSABI_NONE
        0,
        b"\x00" * 7,
    )
    ehdr = e_ident + struct.pack(
        "<HHIIIIIHHHHHH",
        ET_REL,
        EM_ARM,
        EV_CURRENT,
        0,                 # e_entry
        0,                 # e_phoff
        off_shdr,          # e_shoff
        EF_ARM_EABI_VER5,  # e_flags
        ehdr_size,         # e_ehsize
        0,                 # e_phentsize
        0,                 # e_phnum
        40,                # e_shentsize
        5,                 # e_shnum
        4,                 # e_shstrndx
    )

    shdrs = b"".join(
        [
            # 0: NULL
            struct.pack("<IIIIIIIIII", 0, SHT_NULL, 0, 0, 0, 0, 0, 0, 0, 0),
            # 1: .text
            struct.pack(
                "<IIIIIIIIII",
                sh_name_text,
                SHT_PROGBITS,
                SHF_ALLOC | SHF_EXECINSTR,
                0,
                off_text,
                len(text_bytes),
                0,
                0,
                4,
                0,
            ),
            # 2: .symtab (sh_link=3 .strtab, sh_info=first_global)
            struct.pack(
                "<IIIIIIIIII",
                sh_name_symtab,
                SHT_SYMTAB,
                0,
                0,
                off_symtab,
                len(symtab),
                3,
                first_global,
                4,
                16,
            ),
            # 3: .strtab
            struct.pack(
                "<IIIIIIIIII",
                sh_name_strtab,
                SHT_STRTAB,
                0,
                0,
                off_strtab,
                len(strtab),
                0,
                0,
                1,
                0,
            ),
            # 4: .shstrtab
            struct.pack(
                "<IIIIIIIIII",
                sh_name_shstrtab,
                SHT_STRTAB,
                0,
                0,
                off_shstrtab,
                len(shstrtab),
                0,
                0,
                1,
                0,
            ),
        ]
    )

    return ehdr + text_padded + symtab_padded + strtab_padded + shstrtab_padded + shdrs


def main() -> int:
    ap = argparse.ArgumentParser(description="Split MHXX code.bin into target .o units and generate objdiff.json")
    ap.add_argument("--config", type=Path, default=Path("config/mhxx_v14/config.json"))
    ap.add_argument("--symbols", type=Path, default=Path("config/mhxx_v14/symbols.txt"))
    ap.add_argument("--code", type=Path, default=Path("orig/mhxx_v14/code.bin"))
    ap.add_argument("--out-dir", type=Path, default=Path("build/mhxx_v14"))
    ap.add_argument("--objdiff-out", type=Path, default=Path("objdiff.json"))
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    if not args.code.is_file():
        raise SystemExit(f"ERROR: Missing code.bin at {args.code}. Supply your own legally dumped MHXX v1.4.0 code.bin.")

    code_bytes = args.code.read_bytes()
    actual_sha = hashlib.sha256(code_bytes).hexdigest()
    expected_sha = cfg["code_sha256"].lower()
    if actual_sha != expected_sha:
        raise SystemExit(
            f"ERROR: code.bin SHA-256 mismatch!\n  expected: {expected_sha}\n  actual:   {actual_sha}"
        )

    text_sec = cfg["sections"][".text"]
    text_vaddr = _hex(text_sec["vaddr"])
    text_foff = _hex(text_sec["file_offset"])
    syms = parse_symbols(args.symbols)

    target_root = args.out_dir / "target"
    src_obj_root = args.out_dir / "src"
    target_root.mkdir(parents=True, exist_ok=True)
    src_obj_root.mkdir(parents=True, exist_ok=True)

    objdiff_units: list[dict[str, Any]] = []
    for unit in cfg["units"]:
        name = unit["name"]
        u_start = _hex(unit["text_start"])
        u_end = _hex(unit["text_end"])
        if u_end <= u_start or u_start < text_vaddr:
            raise SystemExit(f"ERROR: Invalid text range for unit {name}: 0x{u_start:08X}..0x{u_end:08X}")

        foff_start = text_foff + (u_start - text_vaddr)
        foff_end = text_foff + (u_end - text_vaddr)
        slice_bytes = code_bytes[foff_start:foff_end]

        unit_syms = [
            s
            for s in syms
            if s["section"] == ".text" and u_start <= s["vaddr"] < u_end
        ]
        elf_bytes = build_arm_relocatable_elf(slice_bytes, u_start, unit_syms)

        target_obj = target_root / f"{name}.o"
        target_obj.parent.mkdir(parents=True, exist_ok=True)
        target_obj.write_bytes(elf_bytes)

        base_obj = src_obj_root / f"{name}.o"
        entry: dict[str, Any] = {
            "name": name,
            "target_path": target_obj.as_posix(),
            "metadata": {
                "progress_categories": [unit.get("category", "game")],
                "source_path": unit.get("src"),
            },
        }
        if base_obj.is_file():
            entry["base_path"] = base_obj.as_posix()
        objdiff_units.append(entry)
        print(
            f"  [OK] {name:30s} | 0x{u_start:08X}..0x{u_end:08X} ({len(slice_bytes):4d} B) "
            f"| syms={len(unit_syms)} -> {target_obj.as_posix()}"
        )

    objdiff_doc = {
        "$schema": "https://raw.githubusercontent.com/encounter/objdiff/main/config.schema.json",
        "min_version": "2.0.0",
        "build_target": False,
        "build_base": False,
        "progress_categories": cfg.get("progress_categories", []),
        "units": objdiff_units,
    }
    args.objdiff_out.write_text(json.dumps(objdiff_doc, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {args.objdiff_out.as_posix()} ({len(objdiff_units)} units).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
