from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .build_flow import vivado_build_bitstream
from .core import (
    audit_defaults,
    dump_json,
    ip_find,
    ip_generate_tcl,
    ip_gui_params,
    ip_probe_defaults,
    ip_validate_config,
    vivado_ipdef_info as core_vivado_ipdef_info,
)
from .hardware_flow import vivado_hw_list, vivado_program_sram
from .ila_flow import decode_ila_csv, vivado_capture_ila, vivado_ila_list
from .ip_recipe import vivado_ip_recipe_find, vivado_ip_recipe_promote, vivado_ip_recipe_render, vivado_ip_recipe_validate_schema
from .project_status import vivado_status
from .report_parser import vivado_report_parse
from .vio_flow import vivado_vio_list, vivado_vio_pulse, vivado_vio_read, vivado_vio_write


mcp = FastMCP("vivado-ip-mcp", instructions="Audited Vivado IP declaration helper.")


def mcp_cli_worker(command: str, args: list[str], timeout: int) -> dict[str, Any]:
    root = Path(__file__).resolve().parents[2]
    entry = root / "vivado_ip_mcp.py"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out = Path(tempfile.gettempdir()) / "vivado_mcp" / f"{command.replace('-', '_')}_{stamp}_worker.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(entry), command, *args, "--out", str(out)]
    result = subprocess.run(
        cmd,
        cwd=root,
        text=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout + 60,
    )
    if out.exists():
        data = json.loads(out.read_text(encoding="utf-8"))
        data.setdefault("logs", {})
        data["logs"]["worker"] = {"args": cmd, "returncode": result.returncode, "stdout_tail": "\n".join((result.stdout or "").splitlines()[-40:])}
        return data
    return {
        "ok": False,
        "tool": command,
        "data": {},
        "errors": [{"code": "worker_failed", "message": "CLI worker did not produce output JSON.", "details": {"returncode": result.returncode}}],
        "warnings": [],
        "artifacts": {},
        "logs": {"worker": {"args": cmd, "returncode": result.returncode, "stdout_tail": "\n".join((result.stdout or "").splitlines()[-80:])}},
    }


def opt(name: str, value: Any) -> list[str]:
    return [name, str(value)] if value is not None else []


@mcp.tool()
def ip_find_tool(vivado_root: str, keyword: str) -> dict[str, Any]:
    """Find installed Xilinx IP definitions under a Vivado root."""
    return ip_find(vivado_root, keyword)


@mcp.tool()
def vivado_ipdef_info_tool(
    vivado: str,
    part: str,
    vlnv: str | None = None,
    ip_name: str | None = None,
    version: str | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    """Use Vivado get_ipdefs to locate VLNV, Product Guide, and component.xml."""
    return core_vivado_ipdef_info(vivado, part, vlnv, ip_name, version, timeout)


@mcp.tool()
def ip_gui_params_tool(vivado_root: str, ip_name: str) -> dict[str, Any]:
    """Extract GUI-facing CONFIG keys from local xgui Tcl and component.xml."""
    return ip_gui_params(vivado_root, ip_name)


@mcp.tool()
def ip_probe_defaults_tool(vivado: str, part: str, ip_name: str, module_name: str | None = None, timeout: int = 900) -> dict[str, Any]:
    """Create a temporary IP and return actual Vivado CONFIG defaults."""
    return ip_probe_defaults(vivado, part, ip_name, module_name, timeout)


@mcp.tool()
def ip_validate_config_tool(
    vivado: str,
    part: str,
    ip_name: str,
    module_name: str,
    config: dict[str, Any],
    defaults: dict[str, Any] | None = None,
    expected_absent_ports: list[str] | None = None,
    timeout: int = 900,
) -> dict[str, Any]:
    """Apply CONFIG values to a temporary IP, generate targets, and audit outputs."""
    return ip_validate_config(vivado, part, ip_name, module_name, config, defaults, expected_absent_ports, timeout)


@mcp.tool()
def ip_audit_defaults_tool(
    defaults: dict[str, Any],
    final: dict[str, Any],
    expected_absent_ports: list[str] | None = None,
    ports: list[str] | None = None,
) -> dict[str, Any]:
    """Compare default and final CONFIG values and flag surprise generated ports."""
    return audit_defaults(defaults, final, expected_absent_ports, ports)


@mcp.tool()
def ip_generate_tcl_tool(ip_name: str, module_name: str, config: dict[str, Any], version: str | None = None) -> dict[str, str]:
    """Render create_ip/set_property/generate_target Tcl for a validated IP config."""
    return ip_generate_tcl(ip_name, module_name, config, version)


@mcp.tool()
def vivado_ip_find(vivado_root: str, keyword: str) -> dict[str, Any]:
    """Find installed Xilinx IP definitions under a Vivado root."""
    return ip_find(vivado_root, keyword)


@mcp.tool()
def vivado_ipdef_info(
    vivado: str,
    part: str,
    vlnv: str | None = None,
    ip_name: str | None = None,
    version: str | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    """Use Vivado get_ipdefs to locate VLNV, Product Guide, and component.xml."""
    return core_vivado_ipdef_info(vivado, part, vlnv, ip_name, version, timeout)


@mcp.tool()
def vivado_ip_gui_params(vivado_root: str, ip_name: str) -> dict[str, Any]:
    """Extract GUI-facing CONFIG keys from local xgui Tcl and component.xml."""
    return ip_gui_params(vivado_root, ip_name)


@mcp.tool()
def vivado_ip_probe_defaults(vivado: str, part: str, ip_name: str, module_name: str | None = None, timeout: int = 900) -> dict[str, Any]:
    """Create a temporary IP and return actual Vivado CONFIG defaults."""
    return ip_probe_defaults(vivado, part, ip_name, module_name, timeout)


@mcp.tool()
def vivado_ip_validate_config(
    vivado: str,
    part: str,
    ip_name: str,
    module_name: str,
    config: dict[str, Any],
    defaults: dict[str, Any] | None = None,
    expected_absent_ports: list[str] | None = None,
    timeout: int = 900,
) -> dict[str, Any]:
    """Apply CONFIG values to a temporary IP, generate targets, and audit outputs."""
    return ip_validate_config(vivado, part, ip_name, module_name, config, defaults, expected_absent_ports, timeout)


@mcp.tool()
def vivado_ip_audit_defaults(
    defaults: dict[str, Any],
    final: dict[str, Any],
    expected_absent_ports: list[str] | None = None,
    ports: list[str] | None = None,
) -> dict[str, Any]:
    """Compare default and final CONFIG values and flag surprise generated ports."""
    return audit_defaults(defaults, final, expected_absent_ports, ports)


@mcp.tool()
def vivado_ip_generate_tcl(ip_name: str, module_name: str, config: dict[str, Any], version: str | None = None) -> dict[str, str]:
    """Render create_ip/set_property/generate_target Tcl for a validated IP config."""
    return ip_generate_tcl(ip_name, module_name, config, version)


@mcp.tool()
def vivado_status_tool(project: str, vivado: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """Inspect a Vivado project without launching runs or changing hardware."""
    return vivado_status(project, vivado, timeout)


@mcp.tool()
def vivado_report_parse_tool(
    reports: dict[str, str] | None = None,
    timing: str | None = None,
    utilization: str | None = None,
    drc: str | None = None,
    power: str | None = None,
    methodology: str | None = None,
    cdc: str | None = None,
    route_status: str | None = None,
    clock_interaction: str | None = None,
) -> dict[str, Any]:
    """Parse Vivado timing, utilization, and DRC reports."""
    return vivado_report_parse(reports, timing, utilization, drc, power, methodology, cdc, route_status, clock_interaction)


@mcp.tool()
def vivado_build_bitstream_tool(
    project: str,
    vivado: str | None = None,
    top: str | None = None,
    jobs: int = 8,
    reset_runs: bool = False,
    output_dir: str | None = None,
    timeout: int = 7200,
) -> dict[str, Any]:
    """Run controlled project-mode synth/impl/write_bitstream."""
    return vivado_build_bitstream(project, vivado, top, jobs, reset_runs, output_dir, timeout)


@mcp.tool()
def vivado_program_sram_tool(
    bitstream: str,
    vivado: str | None = None,
    ltx: str | None = None,
    device_filter: str | None = None,
    cable: str | None = None,
    timeout: int = 300,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Program FPGA volatile SRAM only; persistent images are refused."""
    args = ["--bitstream", bitstream, *opt("--vivado", vivado), *opt("--ltx", ltx), *opt("--device-filter", device_filter), *opt("--cable", cable), "--timeout", str(timeout)]
    if dry_run:
        args.append("--dry-run")
    return mcp_cli_worker("vivado-program-sram", args, timeout)


@mcp.tool()
def vivado_hw_list_tool(vivado: str | None = None, cable: str | None = None, timeout: int = 120) -> dict[str, Any]:
    """List Hardware Manager targets and devices."""
    return mcp_cli_worker("vivado-hw-list", [*opt("--vivado", vivado), *opt("--cable", cable), "--timeout", str(timeout)], timeout)


@mcp.tool()
def vivado_capture_ila_tool(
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
    """Capture ILA data to CSV, optionally after SRAM download."""
    args = [
        *opt("--vivado", vivado),
        *opt("--bitstream", bitstream),
        *opt("--ltx", ltx),
        *opt("--output-dir", output_dir),
        *opt("--trigger-probe", trigger_probe),
        *opt("--trigger-value", trigger_value),
        *opt("--ila-core", ila_core),
        *opt("--sample-depth", sample_depth),
        *opt("--cable", cable),
        *opt("--device-filter", device_filter),
        "--sample-count", str(sample_count),
        "--timeout", str(timeout),
    ]
    if download:
        args.append("--download")
    return mcp_cli_worker("vivado-capture-ila", args, timeout)


@mcp.tool()
def vivado_ila_list_tool(
    vivado: str | None = None,
    ltx: str | None = None,
    cable: str | None = None,
    device_filter: str | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    """List ILA cores and probes visible over Hardware Manager."""
    return mcp_cli_worker("vivado-ila-list", [*opt("--vivado", vivado), *opt("--ltx", ltx), *opt("--cable", cable), *opt("--device-filter", device_filter), "--timeout", str(timeout)], timeout)


@mcp.tool()
def vivado_decode_ila_csv_tool(csv_file: str, sample_count: int = 16) -> dict[str, Any]:
    """Decode the first rows of a Vivado ILA CSV export."""
    return decode_ila_csv(csv_file, sample_count)


@mcp.tool()
def vivado_ip_recipe_find_tool(ip_name: str | None = None, root: str | None = None) -> dict[str, Any]:
    """Find promoted IP recipes."""
    return vivado_ip_recipe_find(ip_name, root)


@mcp.tool()
def vivado_ip_recipe_promote_tool(
    ip_name: str,
    recipe_name: str,
    module_name: str,
    config: dict[str, Any],
    defaults: dict[str, Any] | None = None,
    final: dict[str, Any] | None = None,
    ports: list[str] | None = None,
    generated_files: list[str] | None = None,
    version: str | None = None,
    root: str | None = None,
    overwrite: bool = False,
    status: str = "validated",
    notes: list[str] | None = None,
    evidence: list[str] | None = None,
) -> dict[str, Any]:
    """Promote a validated IP declaration to a versioned local recipe."""
    return vivado_ip_recipe_promote(ip_name, recipe_name, module_name, config, defaults, final, ports, generated_files, version, root, overwrite, status, notes, evidence)


@mcp.tool()
def vivado_ip_recipe_render_tool(ip_name: str, recipe_name: str, root: str | None = None) -> dict[str, Any]:
    """Render Tcl from a promoted IP recipe."""
    return vivado_ip_recipe_render(ip_name, recipe_name, root)


@mcp.tool()
def vivado_ip_recipe_validate_schema_tool(ip_name: str | None = None, root: str | None = None) -> dict[str, Any]:
    """Validate local IP recipe JSON schema fields."""
    return vivado_ip_recipe_validate_schema(ip_name, root)


@mcp.tool()
def vivado_vio_list_tool(vivado: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """List VIO cores and probes visible over Hardware Manager."""
    return vivado_vio_list(vivado, cable, device_filter, timeout)


@mcp.tool()
def vivado_vio_read_tool(vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """Read VIO probe values."""
    return vivado_vio_read(vivado, vio_core, cable, device_filter, timeout)


@mcp.tool()
def vivado_vio_write_tool(probe: str, value: str, vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """Write one VIO output probe."""
    return vivado_vio_write(probe, value, vivado, vio_core, cable, device_filter, timeout)


@mcp.tool()
def vivado_vio_pulse_tool(probe: str, value: str = "1", vivado: str | None = None, vio_core: str | None = None, cable: str | None = None, device_filter: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """Pulse one VIO output probe and then return it to 0."""
    return vivado_vio_pulse(probe, value, vivado, vio_core, cable, device_filter, timeout)


def load_json_arg(value: str) -> dict[str, Any]:
    path = Path(value)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ip-find", aliases=["vivado-ip-find"])
    p.add_argument("--vivado-root", required=True)
    p.add_argument("--keyword", required=True)
    p.add_argument("--out")

    p = sub.add_parser("vivado-ipdef-info")
    p.add_argument("--vivado", required=True)
    p.add_argument("--part", required=True)
    p.add_argument("--vlnv")
    p.add_argument("--ip-name")
    p.add_argument("--version")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("ip-gui-params", aliases=["vivado-ip-gui-params"])
    p.add_argument("--vivado-root", required=True)
    p.add_argument("--ip-name", required=True)
    p.add_argument("--out")

    p = sub.add_parser("ip-probe-defaults", aliases=["vivado-ip-probe-defaults"])
    p.add_argument("--vivado", required=True)
    p.add_argument("--part", required=True)
    p.add_argument("--ip-name", required=True)
    p.add_argument("--module-name")
    p.add_argument("--out")

    p = sub.add_parser("ip-validate-config", aliases=["vivado-ip-validate-config"])
    p.add_argument("--vivado", required=True)
    p.add_argument("--part", required=True)
    p.add_argument("--ip-name", required=True)
    p.add_argument("--module-name", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--defaults")
    p.add_argument("--expected-absent-port", action="append", default=[])
    p.add_argument("--out")

    p = sub.add_parser("ip-generate-tcl", aliases=["vivado-ip-generate-tcl"])
    p.add_argument("--ip-name", required=True)
    p.add_argument("--module-name", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--version")
    p.add_argument("--out")

    p = sub.add_parser("vivado-status")
    p.add_argument("--project", required=True)
    p.add_argument("--vivado")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-report-parse")
    p.add_argument("--timing")
    p.add_argument("--utilization")
    p.add_argument("--drc")
    p.add_argument("--power")
    p.add_argument("--methodology")
    p.add_argument("--cdc")
    p.add_argument("--route-status")
    p.add_argument("--clock-interaction")
    p.add_argument("--report", action="append", default=[], help="Additional report as kind=path")
    p.add_argument("--out")

    p = sub.add_parser("vivado-build-bitstream")
    p.add_argument("--project", required=True)
    p.add_argument("--vivado")
    p.add_argument("--top")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--reset-runs", action="store_true")
    p.add_argument("--output-dir")
    p.add_argument("--timeout", type=int, default=7200)
    p.add_argument("--out")

    p = sub.add_parser("vivado-program-sram")
    p.add_argument("--bitstream", required=True)
    p.add_argument("--vivado")
    p.add_argument("--ltx")
    p.add_argument("--device-filter")
    p.add_argument("--cable")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--out")

    p = sub.add_parser("vivado-hw-list")
    p.add_argument("--vivado")
    p.add_argument("--cable")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--out")

    p = sub.add_parser("vivado-capture-ila")
    p.add_argument("--vivado")
    p.add_argument("--bitstream")
    p.add_argument("--ltx", required=True)
    p.add_argument("--output-dir")
    p.add_argument("--download", action="store_true")
    p.add_argument("--trigger-probe")
    p.add_argument("--trigger-value")
    p.add_argument("--ila-core")
    p.add_argument("--sample-depth", type=int)
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--sample-count", type=int, default=16)
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-ila-list")
    p.add_argument("--vivado")
    p.add_argument("--ltx")
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-decode-ila-csv")
    p.add_argument("--csv-file", required=True)
    p.add_argument("--sample-count", type=int, default=16)
    p.add_argument("--out")

    p = sub.add_parser("vivado-ip-recipe-find")
    p.add_argument("--ip-name")
    p.add_argument("--root")
    p.add_argument("--out")

    p = sub.add_parser("vivado-ip-recipe-promote")
    p.add_argument("--ip-name", required=True)
    p.add_argument("--recipe-name", required=True)
    p.add_argument("--module-name", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--defaults")
    p.add_argument("--final")
    p.add_argument("--ports")
    p.add_argument("--generated-files")
    p.add_argument("--version")
    p.add_argument("--root")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--status", choices=["validated", "candidate", "broken"], default="validated")
    p.add_argument("--note", action="append", default=[])
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--out")

    p = sub.add_parser("vivado-ip-recipe-render")
    p.add_argument("--ip-name", required=True)
    p.add_argument("--recipe-name", required=True)
    p.add_argument("--root")
    p.add_argument("--out")

    p = sub.add_parser("vivado-ip-recipe-validate-schema")
    p.add_argument("--ip-name")
    p.add_argument("--root")
    p.add_argument("--out")

    p = sub.add_parser("vivado-vio-list")
    p.add_argument("--vivado")
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-vio-read")
    p.add_argument("--vivado")
    p.add_argument("--vio-core")
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-vio-write")
    p.add_argument("--vivado")
    p.add_argument("--vio-core")
    p.add_argument("--probe", required=True)
    p.add_argument("--value", required=True)
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    p = sub.add_parser("vivado-vio-pulse")
    p.add_argument("--vivado")
    p.add_argument("--vio-core")
    p.add_argument("--probe", required=True)
    p.add_argument("--value", default="1")
    p.add_argument("--cable")
    p.add_argument("--device-filter")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out")

    sub.add_parser("mcp-stdio")
    args = parser.parse_args()

    if args.cmd in {"ip-find", "vivado-ip-find"}:
        dump_json(ip_find(args.vivado_root, args.keyword), args.out)
    elif args.cmd == "vivado-ipdef-info":
        dump_json(core_vivado_ipdef_info(args.vivado, args.part, args.vlnv, args.ip_name, args.version, args.timeout), args.out)
    elif args.cmd in {"ip-gui-params", "vivado-ip-gui-params"}:
        dump_json(ip_gui_params(args.vivado_root, args.ip_name), args.out)
    elif args.cmd in {"ip-probe-defaults", "vivado-ip-probe-defaults"}:
        dump_json(ip_probe_defaults(args.vivado, args.part, args.ip_name, args.module_name), args.out)
    elif args.cmd in {"ip-validate-config", "vivado-ip-validate-config"}:
        defaults = load_json_arg(args.defaults).get("properties", {}) if args.defaults else None
        dump_json(
            ip_validate_config(
                args.vivado,
                args.part,
                args.ip_name,
                args.module_name,
                load_json_arg(args.config),
                defaults,
                args.expected_absent_port,
            ),
            args.out,
        )
    elif args.cmd in {"ip-generate-tcl", "vivado-ip-generate-tcl"}:
        result = ip_generate_tcl(args.ip_name, args.module_name, load_json_arg(args.config), args.version)
        if args.out:
            path = Path(args.out)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(result["tcl"], encoding="utf-8", newline="\n")
        print(result["tcl"])
    elif args.cmd == "vivado-status":
        dump_json(vivado_status(args.project, args.vivado, args.timeout), args.out)
    elif args.cmd == "vivado-report-parse":
        reports = {}
        for item in args.report:
            key, value = item.split("=", 1)
            reports[key] = value
        dump_json(vivado_report_parse(reports, args.timing, args.utilization, args.drc, args.power, args.methodology, args.cdc, args.route_status, args.clock_interaction), args.out)
    elif args.cmd == "vivado-build-bitstream":
        dump_json(vivado_build_bitstream(args.project, args.vivado, args.top, args.jobs, args.reset_runs, args.output_dir, args.timeout), args.out)
    elif args.cmd == "vivado-program-sram":
        dump_json(vivado_program_sram(args.bitstream, args.vivado, args.ltx, args.device_filter, args.cable, args.timeout, args.dry_run), args.out)
    elif args.cmd == "vivado-hw-list":
        dump_json(vivado_hw_list(args.vivado, args.cable, args.timeout), args.out)
    elif args.cmd == "vivado-capture-ila":
        dump_json(
            vivado_capture_ila(
                args.vivado,
                args.bitstream,
                args.ltx,
                args.output_dir,
                args.download,
                args.trigger_probe,
                args.trigger_value,
                args.ila_core,
                args.sample_depth,
                args.cable,
                args.device_filter,
                args.sample_count,
                args.timeout,
            ),
            args.out,
        )
    elif args.cmd == "vivado-ila-list":
        dump_json(vivado_ila_list(args.vivado, args.ltx, args.cable, args.device_filter, args.timeout), args.out)
    elif args.cmd == "vivado-decode-ila-csv":
        dump_json(decode_ila_csv(args.csv_file, args.sample_count), args.out)
    elif args.cmd == "vivado-ip-recipe-find":
        dump_json(vivado_ip_recipe_find(args.ip_name, args.root), args.out)
    elif args.cmd == "vivado-ip-recipe-promote":
        dump_json(
            vivado_ip_recipe_promote(
                args.ip_name,
                args.recipe_name,
                args.module_name,
                load_json_arg(args.config),
                load_json_arg(args.defaults) if args.defaults else None,
                load_json_arg(args.final) if args.final else None,
                list(load_json_arg(args.ports)) if args.ports else None,
                list(load_json_arg(args.generated_files)) if args.generated_files else None,
                args.version,
                args.root,
                args.overwrite,
                args.status,
                args.note,
                args.evidence,
            ),
            args.out,
        )
    elif args.cmd == "vivado-ip-recipe-render":
        dump_json(vivado_ip_recipe_render(args.ip_name, args.recipe_name, args.root), args.out)
    elif args.cmd == "vivado-ip-recipe-validate-schema":
        dump_json(vivado_ip_recipe_validate_schema(args.ip_name, args.root), args.out)
    elif args.cmd == "vivado-vio-list":
        dump_json(vivado_vio_list(args.vivado, args.cable, args.device_filter, args.timeout), args.out)
    elif args.cmd == "vivado-vio-read":
        dump_json(vivado_vio_read(args.vivado, args.vio_core, args.cable, args.device_filter, args.timeout), args.out)
    elif args.cmd == "vivado-vio-write":
        dump_json(vivado_vio_write(args.probe, args.value, args.vivado, args.vio_core, args.cable, args.device_filter, args.timeout), args.out)
    elif args.cmd == "vivado-vio-pulse":
        dump_json(vivado_vio_pulse(args.probe, args.value, args.vivado, args.vio_core, args.cable, args.device_filter, args.timeout), args.out)
    elif args.cmd == "mcp-stdio":
        mcp.run("stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
