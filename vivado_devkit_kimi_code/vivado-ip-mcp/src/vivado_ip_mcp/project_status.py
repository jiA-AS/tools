from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .core import SEP, read_files
from .models import error_result, ok_result
from .paths import as_vivado_path, find_vivado, resolve_path
from .tcl_runner import run_vivado_batch


def status_tcl(project: Path, out_dir: Path) -> str:
    project_v = as_vivado_path(project)
    out_v = as_vivado_path(out_dir)
    return f"""
set project_file {{{project_v}}}
set out_dir {{{out_v}}}
set sep "\\x1f"
file mkdir $out_dir
open_project $project_file

set fp [open [file join $out_dir properties.txt] w]
puts $fp "name${{sep}}[get_property NAME [current_project]]"
puts $fp "directory${{sep}}[get_property DIRECTORY [current_project]]"
puts $fp "part${{sep}}[get_property PART [current_project]]"
puts $fp "board_part${{sep}}[get_property BOARD_PART [current_project]]"
puts $fp "top${{sep}}[get_property top [current_fileset]]"
close $fp

set fp [open [file join $out_dir files.txt] w]
foreach fs [lsort [get_filesets]] {{
  foreach f [lsort [get_files -quiet -of_objects [get_filesets $fs]]] {{
    puts $fp "${{fs}}${{sep}}${{f}}"
  }}
}}
close $fp

set fp [open [file join $out_dir runs.txt] w]
foreach r [lsort [get_runs]] {{
  set status [get_property STATUS [get_runs $r]]
  set progress [get_property PROGRESS [get_runs $r]]
  set needs_refresh [get_property NEEDS_REFRESH [get_runs $r]]
  puts $fp "${{r}}${{sep}}${{status}}${{sep}}${{progress}}${{sep}}${{needs_refresh}}"
}}
close $fp

close_project
"""


def read_kv(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.exists():
        return data
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if SEP in line:
            key, value = line.split(SEP, 1)
            data[key] = value
    return data


def read_project_files(path: Path) -> dict[str, list[str]]:
    files: dict[str, list[str]] = {}
    for line in read_files(path):
        if SEP not in line:
            continue
        fileset, file_name = line.split(SEP, 1)
        files.setdefault(fileset, []).append(file_name)
    return {key: sorted(value) for key, value in sorted(files.items())}


def read_runs(path: Path) -> dict[str, dict[str, str]]:
    runs: dict[str, dict[str, str]] = {}
    for line in read_files(path):
        parts = line.split(SEP)
        if len(parts) >= 4:
            runs[parts[0]] = {"status": parts[1], "progress": parts[2], "needs_refresh": parts[3]}
    return runs


def collect_artifacts(project: Path) -> dict[str, list[str]]:
    root = project.parent if project.suffix.lower() == ".xpr" else project
    suffix_map = {"bitstreams": ".bit", "ltx": ".ltx", "reports": ".rpt"}
    artifacts: dict[str, list[str]] = {}
    for key, suffix in suffix_map.items():
        paths = sorted(root.rglob(f"*{suffix}"), key=lambda p: p.stat().st_mtime, reverse=True)
        artifacts[key] = [str(path) for path in paths[:50]]
    return artifacts


def vivado_status(project: str, vivado: str | None = None, timeout: int = 300) -> dict[str, Any]:
    project_path = resolve_path(project)
    if not project_path.exists():
        return error_result("vivado_status", f"Project does not exist: {project_path}", "missing_project")
    if project_path.suffix.lower() != ".xpr":
        candidates = sorted(project_path.glob("*.xpr")) if project_path.is_dir() else []
        if len(candidates) == 1:
            project_path = candidates[0]
        else:
            return error_result("vivado_status", f"Expected a .xpr or a directory with exactly one .xpr: {project_path}", "invalid_project")

    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        data = {"project": str(project_path), "vivado_used": None, "properties": {}, "filesets": {}, "runs": {}}
        return ok_result(
            "vivado_status",
            data=data,
            warnings=["Vivado executable not provided/found; returned filesystem artifacts only."],
            artifacts=collect_artifacts(project_path),
        )

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = project_path.parent / "mcp_out" / f"vivado_status_{stamp}"
    result = run_vivado_batch(vivado_bin, status_tcl(project_path, work), work, "status", timeout)
    try:
        logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
        if result["returncode"] != 0:
            return error_result(
                "vivado_status",
                "Vivado status Tcl failed.",
                "vivado_failed",
                {"returncode": result["returncode"]},
                logs=logs,
            )
        data = {
            "project": str(project_path),
            "vivado_used": vivado_bin,
            "properties": read_kv(work / "properties.txt"),
            "filesets": read_project_files(work / "files.txt"),
            "runs": read_runs(work / "runs.txt"),
        }
        return ok_result("vivado_status", data=data, artifacts=collect_artifacts(project_path), logs=logs)
    except Exception as exc:
        return error_result("vivado_status", f"Failed to parse Vivado status outputs: {exc}", "parse_failed")
