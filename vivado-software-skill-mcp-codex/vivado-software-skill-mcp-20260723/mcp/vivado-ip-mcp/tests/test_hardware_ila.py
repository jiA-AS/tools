from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vivado_ip_mcp.hardware_flow import vivado_program_sram
from vivado_ip_mcp.ila_flow import decode_ila_csv


class HardwareIlaTests(unittest.TestCase):
    def test_program_sram_rejects_persistent_images_before_exist_check(self) -> None:
        result = vivado_program_sram("C:/does/not/exist/persistent.mcs")
        self.assertFalse(result["ok"])
        self.assertEqual(result["errors"][0]["code"], "persistent_image_refused")

    def test_decode_ila_csv_first_samples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ila.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["Sample", "display_hex", "acc"])
                writer.writeheader()
                writer.writerow({"Sample": "0", "display_hex": "000C0738", "acc": "0738"})
                writer.writerow({"Sample": "1", "display_hex": "000013BA", "acc": "13BA"})
            result = decode_ila_csv(str(path), sample_count=1)
            self.assertTrue(result["ok"])
            self.assertEqual(result["data"]["sample_count"], 1)
            self.assertEqual(result["data"]["samples"][0]["display_hex"], "000C0738")


if __name__ == "__main__":
    unittest.main()
