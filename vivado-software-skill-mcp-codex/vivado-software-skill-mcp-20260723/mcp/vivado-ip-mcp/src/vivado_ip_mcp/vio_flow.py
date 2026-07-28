from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .models import error_result, ok_result
from .paths import find_vivado
from .tcl_runner import run_vivado_batch
from .diagnostics import classify_vivado_failure


def vio_connect_tcl(cable: str | None = None, device_filter: str | None = None) -> str:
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
    return f"""
open_hw_manager
connect_hw_server
{target_block}
set devices [get_hw_devices]
{filter_block}
if {{[llength $devices] < 1}} {{ error "No hardware device matched" }}
set dev [lindex $devices 0]
current_hw_device $dev
refresh_hw_device $dev
"""


def vio_select_tcl(vio_core: str | None = None) -> str:
    if vio_core:
        return f"""
set vio_matches [get_hw_vios {{{vio_core}}}]
if {{[llength $vio_matches] < 1}} {{ error "VIO core not found: {vio_core}" }}
set vio [lindex $vio_matches 0]
"""
    return """
set vios [get_hw_vios]
if {[llength $vios] < 1} { error "No VIO cores found" }
set vio [lindex $vios 0]
"""


def vio_list_tcl(cable: str | None = None, device_filter: str | None = None) -> str:
    return f"""
set sep "\\x1f"
{vio_connect_tcl(cable, device_filter)}
set fp [open [file join [pwd] vio_list.txt] w]
foreach vio [get_hw_vios] {{
  puts $fp "vio${{sep}}[get_property NAME $vio]"
  foreach probe [get_hw_probes -of_objects $vio] {{
    puts $fp "probe${{sep}}[get_property NAME $vio]${{sep}}[get_property NAME $probe]${{sep}}[get_property WIDTH $probe]${{sep}}[get_property DIRECTION $probe]"
  }}
}}
close $fp
close_hw_manager
"""


def vio_rw_tcl(action: str, vio_core: str | None, probe: str | None = None, value: str | None = None, cable: str | None = None, device_filter: str | None = None) -> str:
    probe_block = ""
    if probe:
        probe_block = f"""
set p [get_hw_probes -of_objects $vio {{{probe}}}]
if {{[llength $p] < 1}} {{ error "VIO probe not found: {probe}" }}
"""
    write_block = ""
    if action in {"write", "pulse"}:
        write_block = f"""
set_property OUTPUT_VALUE {{{value}}} $p
commit_hw_vio $p
"""
    pulse_block = ""
    if action == "pulse":
        pulse_block = """
set_property OUTPUT_VALUE {0} $p
commit_hw_vio $p
"""
    return f"""
set sep "\\x1f"
{vio_connect_tcl(cable, device_filter)}
{vio_select_tcl(vio_core)}
{probe_block}
{write_block}
refresh_hw_vio $vio
{pulse_block}
set fp [open [file join [pwd] vio_result.txt] w]
puts $fp "vio${{sep}}[get_property NAME $vio]"
foreach item [get_hw_probes -of_objects $vio] {{
  puts $fp "probe${{sep}}[get_property NAME $item]${{sep}}[get_property WIDTH $item]${{sep}}[get_property DIRECTION $item]${{sep}}[get_property INPUT_VALUE $item]${{sep}}[get_property OUTPUT_VALUE $item]"
}}
close $fp
close_hw_manager
"""


def read_vio_file(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = {"vios": [], "probes": []}
    if not path.exists():
        return data
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\x1f")
        if parts[0] == "vio" and len(parts) >= 2:
            data["vios"].append({"name": parts[1]})
        elif parts[0] == "probe" and len(parts) >= 5:
            item = {"name": parts[1], "width": parts[2], "direction": parts[3]}
            if len(parts) >= 6:
                item["input_value"] = parts[4]
                item["output_value"] = parts[5]
            data["probes"].append(item)
    return data


def run_vio_tool(tool: str, vivado: str | None, tcl: str, timeout: int) -> dict[str, Any]:
    vivado_bin = find_vivado(vivado)
    if not vivado_bin:
        return error_result(tool, "Vivado executable not provided/found.", "missing_vivado")
    work = Path.cwd() / "scratch" / f"{tool}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    result = run_vivado_batch(vivado_bin, tcl, work, tool, timeout)
    logs = {"tcl": result["tcl"], "stdout_log": result["stdout_log"], "stdout_tail": result["stdout_tail"], "diagnostics": result.get("diagnostics", {})}
    failure_code = classify_vivado_failure(result["stdout"])
    if result["returncode"] != 0 or failure_code == "vivado_crash":
        return error_result(tool, "Vivado VIO command failed.", failure_code, {"returncode": result["returncode"]}, logs=logs)
    output = work / ("vio_list.txt" if tool == "vivado_vio_list" else "vio_result.txt")
    return ok_result(tool, data=read_vio_file(output), logs=logs)


def vivado_vio_list(vivado: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    return run_vio_tool("vivado_vio_list", vivado, vio_list_tcl(cable, device_filter), timeout)


def vivado_vio_read(vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    return run_vio_tool("vivado_vio_read", vivado, vio_rw_tcl("read", vio_core, cable=cable, device_filter=device_filter), timeout)


def vivado_vio_write(probe: str, value: str, vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    return run_vio_tool("vivado_vio_write", vivado, vio_rw_tcl("write", vio_core, probe, value, cable, device_filter), timeout)


def vivado_vio_pulse(probe: str, value: str = "1", vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    return run_vio_tool("vivado_vio_pulse", vivado, vio_rw_tcl("pulse", vio_core, probe, value, cable, device_filter), timeout)
