from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_cmd(args: list[str], timeout: int = 300) -> dict[str, object]:
    proc = subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return {"args": args, "returncode": proc.returncode, "stdout_tail": "\n".join(proc.stdout.splitlines()[-60:])}


def main() -> int:
    parser = argparse.ArgumentParser(description="Local Vivado MCP regression runner.")
    parser.add_argument("--vivado", default="E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat")
    parser.add_argument("--cpu-project", default="E:/CODE_storage/FPGA_Xilinx/CPU_Design_xc7a75tfgg484-2/CPU_Design_xc7a75tfgg484_2.xpr")
    parser.add_argument("--cpu-build-dir", default="E:/CODE_storage/FPGA_Xilinx/CPU_Design_xc7a75tfgg484-2/build")
    parser.add_argument("--vivado-root", default="E:/NoSpaceProgram/Xilinx/Vivado/2023.2")
    parser.add_argument("--include-build", action="store_true", help="Run controlled CPU bitstream build.")
    parser.add_argument("--include-hardware", action="store_true", help="Run SRAM programming and ILA capture. Requires connected board.")
    parser.add_argument("--out", default="scratch/local_regression.json")
    args = parser.parse_args()

    py = sys.executable
    cli = str(ROOT / "vivado_ip_mcp.py")
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    steps: list[dict[str, object]] = []
    steps.append(run_cmd([py, cli, "vivado-status", "--project", args.cpu_project, "--vivado", args.vivado, "--out", "scratch/reg_status.json"]))
    steps.append(
        run_cmd(
            [
                py,
                cli,
                "vivado-report-parse",
                "--timing",
                str(Path(args.cpu_build_dir) / "timing_summary.rpt"),
                "--utilization",
                str(Path(args.cpu_build_dir) / "utilization.rpt"),
                "--drc",
                str(Path(args.cpu_build_dir) / "drc.rpt"),
                "--out",
                "scratch/reg_reports.json",
            ]
        )
    )
    steps.append(run_cmd([py, cli, "vivado-ip-find", "--vivado-root", args.vivado_root, "--keyword", "clk_wiz", "--out", "scratch/reg_ip_clk_wiz.json"]))
    steps.append(run_cmd([py, cli, "vivado-ip-find", "--vivado-root", args.vivado_root, "--keyword", "ila", "--out", "scratch/reg_ip_ila.json"]))
    steps.append(run_cmd([py, cli, "vivado-ip-find", "--vivado-root", args.vivado_root, "--keyword", "blk_mem_gen", "--out", "scratch/reg_ip_blk_mem_gen.json"]))
    steps.append(run_cmd([py, cli, "vivado-ip-recipe-render", "--ip-name", "blk_mem_gen", "--recipe-name", "rom_12x256", "--out", "scratch/reg_builtin_recipe_render.json"]))
    steps.append(run_cmd([py, cli, "vivado-ip-recipe-validate-schema", "--out", "scratch/reg_recipe_schema.json"]))
    steps.append(
        run_cmd(
            [
                py,
                cli,
                "vivado-ip-recipe-promote",
                "--ip-name",
                "blk_mem_gen",
                "--recipe-name",
                "reg_rom",
                "--module-name",
                "reg_rom",
                "--config",
                "tests/fixtures/rom_config.json",
                "--root",
                "scratch/reg_recipe",
                "--overwrite",
                "--out",
                "scratch/reg_recipe_promote.json",
            ]
        )
    )
    steps.append(run_cmd([py, cli, "vivado-ip-recipe-render", "--ip-name", "blk_mem_gen", "--recipe-name", "reg_rom", "--root", "scratch/reg_recipe", "--out", "scratch/reg_recipe_render.json"]))
    steps.append(run_cmd([py, cli, "vivado-decode-ila-csv", "--csv-file", "tests/fixtures/sample_ila.csv", "--sample-count", "2", "--out", "scratch/reg_decode_ila.json"]))
    steps.append(run_cmd([py, cli, "vivado-program-sram", "--bitstream", str(Path(args.cpu_build_dir) / "refuse.mcs"), "--out", "scratch/reg_program_refuse.json"]))

    if args.include_build:
        steps.append(
            run_cmd(
                [
                    py,
                    cli,
                    "vivado-build-bitstream",
                    "--project",
                    args.cpu_project,
                    "--vivado",
                    args.vivado,
                    "--jobs",
                    "8",
                    "--output-dir",
                    args.cpu_build_dir,
                    "--timeout",
                    "7200",
                    "--out",
                    "scratch/reg_build.json",
                ],
                timeout=7200,
            )
        )

    if args.include_hardware:
        bitstream = str(Path(args.cpu_build_dir) / "cpu_board_top_hx7a75a.bit")
        ltx = str(Path(args.cpu_project).parent / "CPU_Design_xc7a75tfgg484_2.runs" / "impl_1" / "cpu_board_top_hx7a75a.ltx")
        steps.append(run_cmd([py, cli, "vivado-program-sram", "--bitstream", bitstream, "--ltx", ltx, "--vivado", args.vivado, "--out", "scratch/reg_program.json"], timeout=600))
        steps.append(run_cmd([py, cli, "vivado-capture-ila", "--vivado", args.vivado, "--ltx", ltx, "--output-dir", "scratch/reg_ila", "--out", "scratch/reg_capture.json"], timeout=600))

    result = {"ok": all(step["returncode"] == 0 for step in steps), "steps": steps}
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
