from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vivado_ip_mcp.report_parser import (
    parse_clock_interaction_report,
    parse_drc_report,
    parse_failed_timing_paths,
    parse_power_report,
    parse_route_status_report,
    parse_timing_report,
    parse_utilization_report,
)


class ReportParserTests(unittest.TestCase):
    def test_timing_summary_spacing_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "timing_summary.rpt"
            path.write_text(
                """
    WNS(ns)      TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints      WHS(ns)      THS(ns)
    -------      -------  ---------------------  -------------------      -------      -------
     10.154        0.000                      0                 6336        0.039        0.000
""",
                encoding="utf-8",
            )
            parsed = parse_timing_report(path)
            self.assertEqual(parsed["wns"], 10.154)
            self.assertEqual(parsed["tns"], 0.0)
            self.assertEqual(parsed["whs"], 0.039)
            self.assertFalse(parsed["violated"])

    def test_utilization_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "utilization.rpt"
            path.write_text(
                """
| CLB LUTs        | 2128 |
| CLB Registers   | 2930 |
| DSPs            | 1    |
| Block RAM Tile  | 4    |
""",
                encoding="utf-8",
            )
            parsed = parse_utilization_report(path)
            self.assertEqual(parsed["lut"], 2128)
            self.assertEqual(parsed["ff"], 2930)
            self.assertEqual(parsed["dsp"], 1)
            self.assertEqual(parsed["bram"], 4)

    def test_drc_table_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "drc.rpt"
            path.write_text(
                """
| Rule | Severity         | Description | Count |
| DPOP | Warning          | example     | 6     |
| NSTD | Critical Warning | example     | 1     |
""",
                encoding="utf-8",
            )
            parsed = parse_drc_report(path)
            self.assertEqual(parsed["warnings"], 6)
            self.assertEqual(parsed["critical_warnings"], 1)
            self.assertEqual(parsed["errors"], 0)

    def test_extended_report_parsers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            power = root / "power.rpt"
            power.write_text("Total On-Chip Power (W) | 0.321\nDynamic (W) | 0.123\nDevice Static (W) | 0.198\n", encoding="utf-8")
            self.assertEqual(parse_power_report(power)["total_on_chip_w"], 0.321)

            route = root / "route.rpt"
            route.write_text("Unrouted Nets: 0\nThe design is fully routed\n", encoding="utf-8")
            self.assertEqual(parse_route_status_report(route)["status"], "routed")

            clocks = root / "clock_interaction.rpt"
            clocks.write_text("Safe\nUnsafe\nNo Path\n", encoding="utf-8")
            self.assertTrue(parse_clock_interaction_report(clocks)["violated"])

            timing = root / "failed_timing.rpt"
            timing.write_text("Slack (VIOLATED) : -0.125ns\nSource: a_reg/C\nDestination: b_reg/D\n", encoding="utf-8")
            self.assertEqual(parse_failed_timing_paths(timing)["failed_paths"][0]["slack_ns"], -0.125)


if __name__ == "__main__":
    unittest.main()
