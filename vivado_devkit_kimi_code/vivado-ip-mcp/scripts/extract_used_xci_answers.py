from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


EXCLUDE_PARTS = ("Rubbish bin", ".cache", ".gen", "vivado_probe_artifacts")


def read_xci(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    inst = data.get("ip_inst", {})
    params = inst.get("parameters", {}).get("component_parameters", {})
    flat_params: dict[str, Any] = {}
    for key, value in params.items():
        if isinstance(value, list) and value:
            item = value[0]
            flat_params[key] = {
                "value": item.get("value"),
                "value_src": item.get("value_src"),
                "resolve_type": item.get("resolve_type"),
                "format": item.get("format"),
            }
    return {
        "xci_name": inst.get("xci_name"),
        "component_reference": inst.get("component_reference"),
        "ip_revision": inst.get("ip_revision"),
        "gen_directory": inst.get("gen_directory"),
        "parameter_count": len(flat_params),
        "parameters": flat_params,
    }


def is_excluded(path: Path) -> bool:
    text = str(path)
    return any(part in text for part in EXCLUDE_PARTS)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract known-good XCI configurations for IP workflow validation.")
    parser.add_argument("--root", default=r"E:\CODE_storage\FPGA_Xilinx")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    root = Path(args.root)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    failures: list[dict[str, str]] = []
    for path in root.rglob("*.xci"):
        if is_excluded(path):
            continue
        try:
            item = read_xci(path)
            ref = item.get("component_reference") or "unknown"
            item["path"] = str(path)
            grouped[ref].append(item)
        except Exception as exc:  # Keep extraction auditable instead of silently skipping.
            failures.append({"path": str(path), "error": str(exc)})

    output = {
        "source_root": str(root),
        "exclude_parts": list(EXCLUDE_PARTS),
        "ip_count": len(grouped),
        "instance_count": sum(len(items) for items in grouped.values()),
        "ips": dict(sorted(grouped.items())),
        "failures": failures,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    print(f"ip_count={output['ip_count']} instance_count={output['instance_count']} failures={len(failures)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
