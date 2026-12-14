import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import split_code  # noqa: E402


class TestSplitCode(unittest.TestCase):
    def test_config_and_symbols_valid(self) -> None:
        cfg = json.loads((ROOT / "config/mhxx_v14/config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["code_size"], 13045760)
        self.assertEqual(len(cfg["code_sha256"]), 64)
        self.assertGreaterEqual(len(cfg["units"]), 4)

        syms = split_code.parse_symbols(ROOT / "config/mhxx_v14/symbols.txt")
        names = {s["name"] for s in syms}
        self.assertIn("sFlagChecker__checkFlag", names)
        self.assertIn("sVillage__initVillage", names)

    def test_arm_elf_emitter_structure(self) -> None:
        fake_text = struct.pack("<II", 0xE92D4010, 0xE8BD8010)
        syms = [
            {
                "name": "sFlagChecker__checkFlag",
                "section": ".text",
                "vaddr": 0x00B00458,
                "type": "function",
                "size": 8,
            }
        ]
        elf = split_code.build_arm_relocatable_elf(fake_text, 0x00B00458, syms)
        self.assertEqual(elf[:4], b"\x7fELF")
        self.assertEqual(elf[4], 1)  # ELFCLASS32
        self.assertEqual(elf[5], 1)  # ELFDATA2LSB
        e_type, e_machine = struct.unpack_from("<HH", elf, 16)
        self.assertEqual(e_type, 1)    # ET_REL
        self.assertEqual(e_machine, 40)  # EM_ARM
        self.assertIn(b"sFlagChecker__checkFlag\x00", elf)
        self.assertIn(b"$a\x00", elf)


if __name__ == "__main__":
    unittest.main()
