from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from .hardware_flow import vivado_program_sram
from .models import error_result, ok_result
from .paths import as_vivado_path, find_vivado, resolve_path
from .tcl_runner import run_vivado_batch
from .diagnostics import classify_vivado_failure


def ila_select_tcl(ila_core: str | None) -> str:
    if ila_core:
        return f"""
set ila_matches [get_hw_ilas {{{ila_core}}}]
if {{[llength $ila_matches] < 1}} {{ error "ILA core not found: {ila_core}" }}
set ila [lindex $ila_matches 0]
"""
    return """
set ilas [get_hw_ilas]
if {[llength $ilas] < 1} { error "No ILA cores found" }
set ila [lindex $ilas 0]
"""


def ila_common_connect_tcl(ltx: Path | None = None, cable: str | None = None, device_filter: str | None = None) -> str:
    target_block = f"open_hw_target {{{cable}}}\n" if cable else "open_hw_target\n"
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
    ltx_block = f"set_property PROBES.FILE {{{as_vivado_path(ltx)}}} $dev\n" if ltx else ""
    return f"""
open_hw_manager
connect_hw_server
{target_block}
set devices [get_hw_devices]
{filter_block}
if {{[llength $devices] < 1}} {{ error "No hardware device matched" }}
set dev [lindex $devices 0]
current_hw_device $dev
{ltx_block}refresh_hw_device $dev
"""


def list_ila_tcl(ltx: Path | None, cable: str | None, device_filter: str | None) -> str:
    return f"""
set sep "\\x1f"
{ila_common_connect_tcl(ltx, cable, device_filter)}
set fp [open [file join [pwd] ila_list.txt] w]
foreach ila [get_hw_ilas] {{
  puts $fp "ila${{sep}}[get_property NAME $ila]"
  foreach probe [get_hw_probes -of_objects $ila] {{
    puts $fp "probe${{sep}}[get_property NAME $ila]${{sep}}[get_property NAME $probe]${{sep}}[get_property WIDTH $probe]"
  }}
}}
close $fp
close_hw_manager
"""


def capture_tcl(
    ltx: Path,
    csv_path: Path,
    trigger_probe: str | None,
    trigger_value: str | None,
    ila_core: str | None,
    sample_depth: int | None,
    cable: str | None,
    device_filter: str | None,
) -> str:
    trigger_block = "run_hw_ila $ila\nwait_on_hw_ila $ila\n"
    if trigger_probe and trigger_value is not None:
        trigger_block = f"""
set probe [get_hw_probes -of_objects $ila {{{trigger_probe}}}]
if {{[llength $probe] < 1}} {{ error "Probe not found: {trigger_probe}" }}
set_property TRIGGER_COMPARE_VALUE {{{trigger_value}}} $probe
run_hw_ila $ila
wait_on_hw_ila $ila
"""
    depth_block = f"set_property CONTROL.DATA_DEPTH {sample_depth} $ila\n" if sample_depth else ""
    return f"""
set ltx_file {{{as_vivado_path(ltx)}}}
set csv_file {{{as_vivado_path(csv_path)}}}
{ila_common_connect_tcl(ltx, cable, device_filter)}
{ila_select_tcl(ila_core)}
current_hw_ila $ila
{depth_block}
{trigger_block}
set ila_data [upload_hw_ila_data $ila]
write_hw_ila_data -force -csv_file $csv_file $ila_data
close_hw_manager
"""


def read_ila_list(path: Path) -> dict[str, Any]:
    ilas: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return {"ilas": []}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\x1f")
        if parts[0] == "ila" and len(parts) >= 2:
            ilas.setdefault(parts[1], {"name": parts[1], "probes": []})
        elif parts[0] == "probe" and len(parts) >= 4:
            ilas.setdefault(parts[1], {"name": parts[1], "probes": []})["probes"].append({"name": parts[2], "width": parts[3]})
    return {"ilas": list(ilas.values())}


def decode_ila_csv(csv_file: str, sample_count: int = 16) -> dict[str, Any]:
    path = resolve_path(csv_file)
    if not path.exists():
        return error_result("vivado_decode_ila_csv", f"CSV file does not exist: {path}", "missing_csv")
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({key: value for key, value in row.items() if key is not None})
            if len(rows) >= sample_count:
                break
    return ok_result("vivado_decode_ila_csv", data={"csv": str(path), "sample_count": len(rows), "samples": rows})


def vivado_capture_ila(
    vivado: str | None = None,
    bitstream: str | None = None,
    ltx: str | None = None,
    output_dir: str | None = None,
    download: bool = False,
    trigger_probe: str | None = None,
    trigger_value: str | None = None,
    ila_core: str | None = None,
    sample_depth: int | None = None,
    cable: str | None = None,
    device_filter: str | None = None,
    sample_count: int = 16,
    timeout: int = 300,
) -> dict[str, Any]:
    if not ltx:
        return error_result("vivado_capture_ila", "LTX file is required for ILA capture.", "missing_ltx")
    ltx_path = resolve_path(ltx)
    if not ltx_path.exists():
        return error_result("vivado_capture_ila", f"LTX file does not exist: {ltx_path}", "missing_ltx")
    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result("vivado_capture_ila", "Vivado executable not provided/found.", "missing_vivado")

    if download:
        if not bitstream:
            return error_result("vivado_capture_ila", "bitstream is required when download=true.", "missing_bitstream")
        programmed = vivado_program_sram(bitstream, vivado_bin, str(ltx_path), timeout=timeout)
        if not programmed.get("ok"):
            return programmed

    out_dir = resolve_path(output_dir) if output_dir else ltx_path.parent / "mcp_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"ila_capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    work = out_dir / f"ila_capture_work_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    result = run_vivado_batch(vivado_bin, capture_tcl(ltx_path, csv_path, trigger_probe, trigger_value, ila_core, sample_depth, cable, device_filter), work, "capture_ila", timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    failure_code = classify_vivado_failure(result["stdout"])
    if result["returncode"] != 0 or failure_code == "vivado_crash":
        return error_result("vivado_capture_ila", "Vivado ILA capture failed.", failure_code, {"returncode": result["returncode"]}, logs=logs)
    decoded = decode_ila_csv(str(csv_path), sample_count)
    return ok_result(
        "vivado_capture_ila",
        data={"csv": str(csv_path), "decoded": decoded.get("data", {})},
        warnings=decoded.get("warnings", []),
        artifacts={"csv": str(csv_path)},
        logs=logs,
    )


def vivado_ila_list(
    vivado: str | None = None,
    ltx: str | None = None,
    cable: str | None = None,
    device_filter: str | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result("vivado_ila_list", "Vivado executable not provided/found.", "missing_vivado")
    ltx_path = resolve_path(ltx) if ltx else None
    if ltx_path and not ltx_path.exists():
        return error_result("vivado_ila_list", f"LTX file does not exist: {ltx_path}", "missing_ltx")
    work = (ltx_path.parent if ltx_path else Path.cwd()) / "mcp_out" / f"ila_list_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    result = run_vivado_batch(vivado_bin, list_ila_tcl(ltx_path, cable, device_filter), work, "ila_list", timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    failure_code = classify_vivado_failure(result["stdout"])
    if result["returncode"] != 0 or failure_code == "vivado_crash":
        return error_result("vivado_ila_list", "Vivado ILA list failed.", failure_code, {"returncode": result["returncode"]}, logs=logs)
    return ok_result("vivado_ila_list", data=read_ila_list(work / "ila_list.txt"), logs=logs)
