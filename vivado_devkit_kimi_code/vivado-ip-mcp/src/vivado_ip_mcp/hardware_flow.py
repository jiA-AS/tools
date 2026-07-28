from __future__ import annotations

from datetime import datetime
import tempfile
from pathlib import Path
from typing import Any

from .models import error_result, ok_result
from .paths import as_vivado_path, find_vivado, resolve_path
from .tcl_runner import run_vivado_batch
from .diagnostics import classify_vivado_failure


PERSISTENT_SUFFIXES = {".mcs", ".bin", ".prm", ".pdi", ".rbt", ".svf"}


def hardware_work_dir(prefix: str) -> Path:
    root = Path(tempfile.gettempdir()) / "vivado_mcp"
    return root / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"


def hw_list_tcl(cable: str | None = None) -> str:
    target_block = f"open_hw_target {{{cable}}}\n" if cable else """
set targets [get_hw_targets]
if {[llength $targets] > 0} {
  open_hw_target [lindex $targets 0]
}
"""
    return f"""
set sep "\\x1f"
open_hw_manager
connect_hw_server
set fp [open [file join [pwd] hw_list.txt] w]
foreach t [get_hw_targets] {{
  puts $fp "target${{sep}}[get_property NAME $t]${{sep}}[get_property IS_OPENED $t]"
}}
{target_block}
foreach d [get_hw_devices] {{
  set name [get_property NAME $d]
  set part [get_property PART $d]
  set idcode [get_property IDCODE $d]
  puts $fp "device${{sep}}$name${{sep}}$part${{sep}}$idcode"
}}
close $fp
close_hw_manager
"""


def reject_persistent_image(bitstream: Path) -> dict[str, Any] | None:
    if bitstream.suffix.lower() in PERSISTENT_SUFFIXES:
        return error_result(
            "vivado_program_sram",
            f"Refusing persistent/programming image for SRAM-only tool: {bitstream}",
            "persistent_image_refused",
        )
    if bitstream.suffix.lower() != ".bit":
        return error_result("vivado_program_sram", f"Expected a .bit file: {bitstream}", "invalid_bitstream")
    return None


def program_tcl(bitstream: Path, ltx: Path | None, device_filter: str | None, cable: str | None, dry_run: bool) -> str:
    ltx_block = f"set_property PROBES.FILE {{{as_vivado_path(ltx)}}} $dev\n" if ltx else ""
    filter_block = ""
    if device_filter:
        filter_block = f"""
set matched [list]
foreach d $devices {{
  if {{[string match {{{device_filter}}} [get_property PART $d]] || [string match {{{device_filter}}} [get_property NAME $d]]}} {{
    lappend matched $d
  }}
}}
set devices $matched
"""
    cable_block = f"open_hw_target {{{cable}}}\n" if cable else "open_hw_target\n"
    program_block = "puts $fp \"programmed\\x1fDRY_RUN\"\n" if dry_run else "program_hw_devices $dev\nrefresh_hw_device $dev\nputs $fp \"programmed\\x1ftrue\"\n"
    return f"""
set out_dir [pwd]
set sep "\\x1f"
open_hw_manager
connect_hw_server
{cable_block}
set devices [get_hw_devices]
{filter_block}
if {{[llength $devices] < 1}} {{
  error "No hardware device matched"
}}
set dev [lindex $devices 0]
current_hw_device $dev
refresh_hw_device $dev
set_property PROGRAM.FILE {{{as_vivado_path(bitstream)}}} $dev
{ltx_block}
set fp [open [file join $out_dir program_result.txt] w]
puts $fp "device${{sep}}[get_property NAME $dev]"
puts $fp "part${{sep}}[get_property PART $dev]"
puts $fp "cable${{sep}}[get_property NAME [current_hw_target]]"
{program_block}close $fp
close_hw_manager
"""


def read_result(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.exists():
        return data
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "\x1f" in line:
            key, value = line.split("\x1f", 1)
            data[key] = value
    return data


def read_hw_list(path: Path) -> dict[str, list[dict[str, str]]]:
    data = {"targets": [], "devices": []}
    if not path.exists():
        return data
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\x1f")
        if not parts:
            continue
        if parts[0] == "target" and len(parts) >= 3:
            data["targets"].append({"name": parts[1], "is_opened": parts[2]})
        elif parts[0] == "device" and len(parts) >= 4:
            data["devices"].append({"name": parts[1], "part": parts[2], "idcode": parts[3]})
    return data


def vivado_hw_list(
    vivado: str | None = None,
    cable: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result("vivado_hw_list", "Vivado executable not provided/found.", "missing_vivado")
    work = hardware_work_dir("hw_list")
    result = run_vivado_batch(vivado_bin, hw_list_tcl(cable), work, "hw_list", timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    failure_code = classify_vivado_failure(result["stdout"])
    if result["returncode"] != 0 or failure_code == "vivado_crash":
        return error_result(
            "vivado_hw_list",
            "Vivado hardware enumeration failed.",
            failure_code,
            {"returncode": result["returncode"]},
            logs=logs,
        )
    data = read_hw_list(work / "hw_list.txt")
    if not data["targets"] and not data["devices"]:
        return error_result(
            "vivado_hw_list",
            "Vivado hardware enumeration produced no targets/devices.",
            "empty_hardware_list",
            {"returncode": result["returncode"]},
            logs=logs,
        )
    return ok_result("vivado_hw_list", data=data, logs=logs)


def vivado_program_sram(
    bitstream: str,
    vivado: str | None = None,
    ltx: str | None = None,
    device_filter: str | None = None,
    cable: str | None = None,
    timeout: int = 300,
    dry_run: bool = False,
) -> dict[str, Any]:
    bit_path = resolve_path(bitstream)
    refused = reject_persistent_image(bit_path)
    if refused:
        return refused
    if not bit_path.exists():
        return error_result("vivado_program_sram", f"Bitstream does not exist: {bit_path}", "missing_bitstream")
    ltx_path = resolve_path(ltx) if ltx else None
    if ltx_path and not ltx_path.exists():
        return error_result("vivado_program_sram", f"LTX file does not exist: {ltx_path}", "missing_ltx")
    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result("vivado_program_sram", "Vivado executable not provided/found.", "missing_vivado")

    work = bit_path.parent / "mcp_out" / f"program_sram_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    result = run_vivado_batch(vivado_bin, program_tcl(bit_path, ltx_path, device_filter, cable, dry_run), work, "program_sram", timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    failure_code = classify_vivado_failure(result["stdout"])
    if result["returncode"] != 0 or failure_code == "vivado_crash":
        return error_result(
            "vivado_program_sram",
            "Vivado SRAM programming failed.",
            failure_code,
            {"returncode": result["returncode"]},
            logs=logs,
        )
    data = read_result(work / "program_result.txt")
    return ok_result("vivado_program_sram", data={**data, "mode": "sram", "dry_run": dry_run}, logs=logs)
