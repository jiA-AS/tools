from __future__ import annotations

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vivado_ip_mcp.ip_recipe import vivado_ip_recipe_find, vivado_ip_recipe_render
from vivado_ip_mcp.tcl_runner import vivado_args, vivado_subprocess_env, write_vivado_wrapper
from vivado_ip_mcp.diagnostics import classify_vivado_failure


class RunnerAndRecipeTests(unittest.TestCase):
    def test_bat_args_use_cmd_call(self) -> None:
        args = vivado_args("E:/Xilinx/Vivado/2023.2/bin/vivado.bat", Path("run.tcl"))
        self.assertEqual(args[:4], ["cmd.exe", "/d", "/c", "call"])
        fallback = vivado_args("E:/Xilinx/Vivado/2023.2/bin/vivado.bat", Path("run.tcl"), fallback=True)
        self.assertEqual(fallback[:3], ["cmd.exe", "/s", "/c"])

    def test_wrapper_contains_quoted_call(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "logs").mkdir()
            wrapper = write_vivado_wrapper(tmp, "status", "E:/Xilinx/Vivado/2023.2/bin/vivado.bat", Path("run.tcl"))
            text = wrapper.read_text(encoding="utf-8")
            self.assertIn('call "E:/Xilinx/Vivado/2023.2/bin/vivado.bat"', text)

    def test_vivado_env_fills_windows_shell_defaults(self) -> None:
        env = vivado_subprocess_env("E:/Xilinx/Vivado/2023.2/bin/vivado.bat")
        self.assertEqual(env["COMSPEC"].lower(), r"c:\windows\system32\cmd.exe")
        self.assertEqual(env["PROCESSOR_ARCHITECTURE"], "AMD64")
        self.assertIn("E:\\Xilinx\\Vivado\\2023.2\\bin", env["PATH"])

    def test_builtin_recipe_render(self) -> None:
        found = vivado_ip_recipe_find("blk_mem_gen")
        self.assertTrue(found["ok"])
        self.assertTrue(found["data"]["builtin_recipes"])
        rendered = vivado_ip_recipe_render("blk_mem_gen", "rom_12x256")
        self.assertTrue(rendered["ok"])
        self.assertIn("CONFIG.Memory_Type", rendered["data"]["tcl"])

    def test_failure_classification(self) -> None:
        self.assertEqual(classify_vivado_failure("No ILA cores found"), "no_ila")
        self.assertEqual(classify_vivado_failure("Probe not found: acc"), "probe_not_found")
        self.assertEqual(classify_vivado_failure("Abnormal program termination (EXCEPTION_ACCESS_VIOLATION)"), "vivado_crash")
        self.assertEqual(classify_vivado_failure(""), "empty_stdout")


if __name__ == "__main__":
    unittest.main()
