from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vivado_ip_mcp.ip_recipe import vivado_ip_recipe_find, vivado_ip_recipe_promote, vivado_ip_recipe_render


class IpRecipeTests(unittest.TestCase):
    def test_promote_find_render(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            promoted = vivado_ip_recipe_promote(
                ip_name="blk_mem_gen",
                recipe_name="rom_12x256",
                module_name="rom_12x256",
                config={"Memory_Type": "Single_Port_ROM", "Write_Width_A": 12},
                root=tmp,
            )
            self.assertTrue(promoted["ok"])
            self.assertTrue(Path(promoted["data"]["path"]).exists())

            found = vivado_ip_recipe_find("blk_mem_gen", tmp)
            self.assertTrue(found["ok"])
            self.assertEqual(len(found["data"]["recipes"]), 1)

            rendered = vivado_ip_recipe_render("blk_mem_gen", "rom_12x256", tmp)
            self.assertTrue(rendered["ok"])
            self.assertIn("create_ip", rendered["data"]["tcl"])
            self.assertIn("CONFIG.Memory_Type", rendered["data"]["tcl"])

    def test_promote_without_overwrite_versions_existing_recipe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = vivado_ip_recipe_promote("ila", "debug", "ila_debug", {"C_NUM_OF_PROBES": 1}, root=tmp)
            second = vivado_ip_recipe_promote("ila", "debug", "ila_debug", {"C_NUM_OF_PROBES": 2}, root=tmp)
            self.assertTrue(first["ok"])
            self.assertTrue(second["ok"])
            self.assertNotEqual(first["data"]["path"], second["data"]["path"])


if __name__ == "__main__":
    unittest.main()
