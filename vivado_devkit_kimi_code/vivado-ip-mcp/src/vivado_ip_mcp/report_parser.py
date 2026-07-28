from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .models import error_result, ok_result


def read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def first_float(patterns: list[str], text: str) -> float | None:
    for pattern in patterns:
        match = re.search(pattern, text, re.I | re.S)
        if match:
            return float(match.group(1))
    return None


def parse_timing_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    wns = first_float([r"\bWNS\(ns\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bWNS\b[^-+\d]*([-+]?\d+(?:\.\d+)?)"], text)
    tns = first_float([r"\bTNS\(ns\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bTNS\b[^-+\d]*([-+]?\d+(?:\.\d+)?)"], text)
    whs = first_float([r"\bWHS\(ns\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bWHS\b[^-+\d]*([-+]?\d+(?:\.\d+)?)"], text)
    ths = first_float([r"\bTHS\(ns\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bTHS\b[^-+\d]*([-+]?\d+(?:\.\d+)?)"], text)
    if wns is None or tns is None or whs is None or ths is None:
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if "WNS(ns)" not in line or "TNS(ns)" not in line or "WHS(ns)" not in line:
                continue
            for candidate in lines[index + 1 : index + 8]:
                numbers = re.findall(r"[-+]?\d+(?:\.\d+)?", candidate)
                if len(numbers) >= 6:
                    wns = float(numbers[0])
                    tns = float(numbers[1])
                    whs = float(numbers[4])
                    ths = float(numbers[5])
                    break
            break
    violated = any(value is not None and value < 0 for value in [wns, tns, whs, ths])
    return {"path": str(Path(path)), "wns": wns, "tns": tns, "whs": whs, "ths": ths, "violated": violated}


def parse_utilization_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    keys = {
        "lut": [r"\|\s*(?:CLB LUTs|Slice LUTs\*?)\s*\|\s*(\d+)"],
        "ff": [r"\|\s*(?:CLB Registers|Slice Registers)\s*\|\s*(\d+)"],
        "dsp": [r"\|\s*(?:DSPs|DSP48E1)\s*\|\s*(\d+)"],
        "bram": [r"\|\s*(?:Block RAM Tile|RAMB36/FIFO\*?)\s*\|\s*(\d+)"],
    }
    parsed: dict[str, int | None] = {}
    for key, patterns in keys.items():
        value = first_float(patterns, text)
        parsed[key] = int(value) if value is not None else None
    return {"path": str(Path(path)), **parsed}


def parse_drc_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    table_counts = {"errors": 0, "critical_warnings": 0, "warnings": 0, "infos": 0}
    for match in re.finditer(r"\|\s*[^|]+\|\s*(Error|Critical Warning|Warning|Info)\s*\|.*?\|\s*(\d+)\s*\|", text, re.I):
        severity, count_text = match.groups()
        count = int(count_text)
        sev = severity.lower()
        if sev == "error":
            table_counts["errors"] += count
        elif sev == "critical warning":
            table_counts["critical_warnings"] += count
        elif sev == "warning":
            table_counts["warnings"] += count
        elif sev == "info":
            table_counts["infos"] += count

    if not any(table_counts.values()):
        table_counts = {
            "errors": len(re.findall(r"\bERROR\b", text)),
            "critical_warnings": len(re.findall(r"\bCRITICAL WARNING\b", text)),
            "warnings": len(re.findall(r"\bWARNING\b", text)) - len(re.findall(r"\bCRITICAL WARNING\b", text)),
            "infos": len(re.findall(r"\bINFO\b", text)),
        }

    return {"path": str(Path(path)), **table_counts, "violated": table_counts["errors"] > 0}


def parse_power_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    total = first_float([r"\bTotal On-Chip Power \(W\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bTotal On-Chip Power.*?([-+]?\d+(?:\.\d+)?)\s*W"], text)
    dynamic = first_float([r"\bDynamic \(W\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bDynamic.*?([-+]?\d+(?:\.\d+)?)\s*W"], text)
    static = first_float([r"\bDevice Static \(W\)\s*\|\s*([-+]?\d+(?:\.\d+)?)", r"\bDevice Static.*?([-+]?\d+(?:\.\d+)?)\s*W"], text)
    return {"path": str(Path(path)), "total_on_chip_w": total, "dynamic_w": dynamic, "static_w": static}


def parse_severity_table(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    counts = {"errors": 0, "critical_warnings": 0, "warnings": 0, "infos": 0}
    for match in re.finditer(r"\b(Error|Critical Warning|Warning|Info)\b", text, re.I):
        sev = match.group(1).lower()
        if sev == "error":
            counts["errors"] += 1
        elif sev == "critical warning":
            counts["critical_warnings"] += 1
        elif sev == "warning":
            counts["warnings"] += 1
        elif sev == "info":
            counts["infos"] += 1
    return {"path": str(Path(path)), **counts, "violated": counts["errors"] > 0}


def parse_route_status_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    unrouted = first_float([r"\bUnrouted\s+Nets\s*[:|]\s*(\d+)", r"\bNets with Routing Errors\s*[:|]\s*(\d+)"], text)
    status = "unknown"
    if re.search(r"\bfully routed\b|\brouting complete\b", text, re.I):
        status = "routed"
    if unrouted and unrouted > 0:
        status = "unrouted"
    return {"path": str(Path(path)), "status": status, "unrouted_nets": int(unrouted) if unrouted is not None else None}


def parse_clock_interaction_report(path: str | Path) -> dict[str, Any]:
    text = read_text(path)
    unsafe = len(re.findall(r"\bUnsafe\b", text, re.I))
    partial = len(re.findall(r"\bPartial\b", text, re.I))
    no_path = len(re.findall(r"\bNo Path\b", text, re.I))
    return {"path": str(Path(path)), "unsafe": unsafe, "partial": partial, "no_path": no_path, "violated": unsafe > 0}


def parse_failed_timing_paths(path: str | Path, limit: int = 5) -> dict[str, Any]:
    text = read_text(path)
    paths = []
    for block in re.split(r"\n(?=Slack \()", text):
        slack_match = re.search(r"Slack \((?:VIOLATED|MET)\)\s*:\s*([-+]?\d+(?:\.\d+)?)ns", block)
        if not slack_match:
            continue
        slack = float(slack_match.group(1))
        if slack >= 0:
            continue
        source = re.search(r"Source:\s*(.+)", block)
        dest = re.search(r"Destination:\s*(.+)", block)
        paths.append({"slack_ns": slack, "source": source.group(1).strip() if source else None, "destination": dest.group(1).strip() if dest else None})
        if len(paths) >= limit:
            break
    return {"path": str(Path(path)), "failed_path_count_returned": len(paths), "failed_paths": paths}


def vivado_report_parse(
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
    inputs = dict(reports or {})
    if timing:
        inputs["timing"] = timing
    if utilization:
        inputs["utilization"] = utilization
    if drc:
        inputs["drc"] = drc
    if power:
        inputs["power"] = power
    if methodology:
        inputs["methodology"] = methodology
    if cdc:
        inputs["cdc"] = cdc
    if route_status:
        inputs["route_status"] = route_status
    if clock_interaction:
        inputs["clock_interaction"] = clock_interaction
    if not inputs:
        return error_result("vivado_report_parse", "No report paths were provided.", "missing_reports")

    data: dict[str, Any] = {}
    warnings: list[str] = []
    for kind, path_text in inputs.items():
        path = Path(path_text)
        if not path.exists():
            warnings.append(f"{kind} report does not exist: {path}")
            continue
        if kind == "timing":
            data[kind] = parse_timing_report(path)
        elif kind == "utilization":
            data[kind] = parse_utilization_report(path)
        elif kind == "drc":
            data[kind] = parse_drc_report(path)
        elif kind == "power":
            data[kind] = parse_power_report(path)
        elif kind in {"methodology", "cdc"}:
            data[kind] = parse_severity_table(path)
        elif kind == "route_status":
            data[kind] = parse_route_status_report(path)
        elif kind == "clock_interaction":
            data[kind] = parse_clock_interaction_report(path)
        elif kind in {"failed_timing", "timing_paths"}:
            data[kind] = parse_failed_timing_paths(path)
        else:
            data[kind] = {"path": str(path), "bytes": path.stat().st_size}

    return ok_result("vivado_report_parse", data=data, warnings=warnings, artifacts={"reports": inputs})
