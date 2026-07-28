from __future__ import annotations

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vivado_ip_mcp.vio_flow import read_vio_file


class VioFlowTests(unittest.TestCase):
    def test_read_vio_file(self) -> None:
        path = Path(__file__).resolve().parent / "fixtures" / "sample_vio.txt"
        parsed = read_vio_file(path)
        self.assertEqual(parsed["vios"][0]["name"], "vio_0")
        self.assertEqual(parsed["probes"][0]["direction"], "OUT")


if __name__ == "__main__":
    unittest.main()
