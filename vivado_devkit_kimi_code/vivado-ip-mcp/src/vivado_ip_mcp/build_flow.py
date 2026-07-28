from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .models import error_result, ok_result
from .paths import as_vivado_path, find_vivado, resolve_path, safe_output_dir
from .project_status import collect_artifacts, vivado_status
from .report_parser import vivado_report_parse
from .tcl_runner import run_vivado_batch


def build_tcl(project: Path, out_dir: Path, jobs: int, reset_runs: bool, top: str | None) -> str:
    top_block = ""
    if top:
        top_block = f"set_property top {{{top}}} [current_fileset]\n"
    reset_block = ""
    if reset_runs:
        reset_block = """
if {[llength [get_runs synth_1 -quiet]]} { reset_run synth_1 }
if {[llength [get_runs impl_1 -quiet]]} { reset_run impl_1 }
"""
    return f"""
set project_file {{{as_vivado_path(project)}}}
set out_dir {{{as_vivado_path(out_dir)}}}
file mkdir $out_dir
open_project $project_file
{top_block}update_compile_order -fileset sources_1
{reset_block}

set current_step synth
set synth_status [get_property STATUS [get_runs synth_1]]
if {{![string match "*Complete*" $synth_status]}} {{
  launch_runs synth_1 -jobs {jobs}
  wait_on_run synth_1
  set synth_status [get_property STATUS [get_runs synth_1]]
  if {{![string match "*Complete*" $synth_status]}} {{
    error "synth_1 failed or incomplete: $synth_status"
  }}
}}

set current_step impl
set impl_status [get_property STATUS [get_runs impl_1]]
if {{![string match "*Complete*" $impl_status]}} {{
  launch_runs impl_1 -to_step write_bitstream -jobs {jobs}
  wait_on_run impl_1
  set impl_status [get_property STATUS [get_runs impl_1]]
  if {{![string match "*Complete*" $impl_status]}} {{
    error "impl_1 failed or incomplete: $impl_status"
  }}
}}

set current_step reports
open_run impl_1
report_timing_summary -file [file join $out_dir timing_summary.rpt] -quiet
report_utilization -file [file join $out_dir utilization.rpt] -quiet
report_drc -file [file join $out_dir drc.rpt] -quiet

set current_step bitstream
set top_name [get_property top [current_fileset]]
write_bitstream -force [file join $out_dir "${{top_name}}.bit"]

set fp [open [file join $out_dir build_summary.txt] w]
puts $fp "top=$top_name"
puts $fp "synth_status=$synth_status"
puts $fp "impl_status=$impl_status"
close $fp
close_project
"""


def latest_file(root: Path, suffix: str) -> str | None:
    matches = sorted(root.rglob(f"*{suffix}"), key=lambda p: p.stat().st_mtime, reverse=True)
    return str(matches[0]) if matches else None


def vivado_build_bitstream(
    project: str,
    vivado: str | None = None,
    top: str | None = None,
    jobs: int = 8,
    reset_runs: bool = False,
    output_dir: str | None = None,
    timeout: int = 7200,
) -> dict[str, Any]:
    project_path = resolve_path(project)
    if not project_path.exists():
        return error_result("vivado_build_bitstream", f"Project does not exist: {project_path}", "missing_project")
    if project_path.suffix.lower() != ".xpr":
        candidates = sorted(project_path.glob("*.xpr")) if project_path.is_dir() else []
        if len(candidates) != 1:
            return error_result("vivado_build_bitstream", "Expected a .xpr or directory with exactly one .xpr.", "invalid_project")
        project_path = candidates[0]

    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result("vivado_build_bitstream", "Vivado executable not provided/found.", "missing_vivado")
    if jobs < 1:
        return error_result("vivado_build_bitstream", "jobs must be >= 1.", "invalid_jobs")

    try:
        out_dir = safe_output_dir(project_path, output_dir)
    except ValueError as exc:
        return error_result("vivado_build_bitstream", str(exc), "unsafe_output_dir")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = out_dir / f"mcp_build_{stamp}"
    result = run_vivado_batch(vivado_bin, build_tcl(project_path, out_dir, jobs, reset_runs, top), work, "build_bitstream", timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    if result["returncode"] != 0:
        return error_result(
            "vivado_build_bitstream",
            "Vivado build failed.",
            "vivado_failed",
            {"returncode": result["returncode"], "step_hint": infer_failed_step(result["stdout"])},
            logs=logs,
        )

    reports = {
        "timing": str(out_dir / "timing_summary.rpt"),
        "utilization": str(out_dir / "utilization.rpt"),
        "drc": str(out_dir / "drc.rpt"),
    }
    parsed = vivado_report_parse(reports)
    artifacts = collect_artifacts(project_path)
    bitstream = latest_file(out_dir, ".bit") or latest_file(project_path.parent, ".bit")
    ltx = latest_file(project_path.parent, ".ltx")
    data = {
        "project": str(project_path),
        "vivado_used": vivado_bin,
        "output_dir": str(out_dir),
        "bitstream": bitstream,
        "ltx": ltx,
        "reports": reports,
        "report_summary": parsed.get("data", {}),
        "status": vivado_status(str(project_path), vivado_bin, timeout=300).get("data", {}),
    }
    return ok_result("vivado_build_bitstream", data=data, warnings=parsed.get("warnings", []), artifacts=artifacts, logs=logs)


def infer_failed_step(stdout: str) -> str | None:
    lower = stdout.lower()
    if "synth_1 failed" in lower or "current_step synth" in lower:
        return "synth"
    if "impl_1 failed" in lower or "current_step impl" in lower:
        return "impl"
    if "write_bitstream" in lower:
        return "write_bitstream"
    return None
