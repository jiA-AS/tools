#!/usr/bin/env python3
"""Render Vivado fastflow Tcl scripts from a hardware handoff manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from string import Template


ROUTES = {
    "env_check": "00_env_check.tcl",
    "simulate": "10_simulate.tcl",
    "synth": "20_synth.tcl",
    "impl": "30_impl.tcl",
    "bitstream": "40_bitstream.tcl",
    "program": "50_program.tcl",
    "capture_ila": "60_capture_ila.tcl",
}


def as_posix_path(value: str) -> str:
    return str(value).replace("\\", "/")


def first_existing(values: list[str]) -> str:
    for value in values:
        if value:
            return value
    return ""


def load_context(handoff_path: Path, jobs: int) -> dict[str, str]:
    data = json.loads(handoff_path.read_text(encoding="utf-8"))
    project = data.get("project", {})
    flows = data.get("flows", {})
    simulation = flows.get("simulation", {})
    synthesis = flows.get("synthesis", {})
    implementation = flows.get("implementation", {})
    bitstream = flows.get("bitstream", {})
    program = flows.get("program", {})
    debug = flows.get("debug", {})

    project_path = project.get("path", "")
    if not project_path:
        raise SystemExit("handoff project.path is required")

    project_root = Path(project_path).resolve().parent
    fastflow_root = project_root / "hardware" / "fastflow"
    bit_path = bitstream.get("path", "")
    if not bit_path:
        project_name = project.get("name") or Path(project_path).stem
        bit_path = project_root / f"{project_name}.runs" / "impl_1" / f"{project.get('top', project_name)}.bit"

    tops = simulation.get("tops", [])
    sim_top = tops[0] if tops else ""

    return {
        "project_path": as_posix_path(str(Path(project_path).resolve())),
        "sim_top": sim_top,
        "synth_run": synthesis.get("run", "synth_1"),
        "impl_run": implementation.get("run", "impl_1"),
        "report_dir": as_posix_path(str(fastflow_root / "reports")),
        "capture_dir": as_posix_path(str(fastflow_root / "captures")),
        "bit_path": as_posix_path(str(bit_path)),
        "ltx_path": as_posix_path(first_existing([debug.get("ltx", "")])),
        "device_filter": str(program.get("device_filter", "")),
        "jobs": str(jobs),
    }


def render(route: str, handoff: Path, out_dir: Path, jobs: int) -> Path:
    skill_root = Path(__file__).resolve().parents[1]
    template_name = ROUTES[route]
    template_path = skill_root / "templates" / template_name
    context = load_context(handoff, jobs)
    rendered = Template(template_path.read_text(encoding="utf-8")).safe_substitute(context)

    scripts_dir = out_dir / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    output_path = scripts_dir / template_name
    output_path.write_text(rendered, encoding="utf-8", newline="\n")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--handoff", required=True, type=Path)
    parser.add_argument("--route", required=True, choices=sorted(ROUTES))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()

    output = render(args.route, args.handoff, args.out, args.jobs)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
