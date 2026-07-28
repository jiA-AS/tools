#!/usr/bin/env python3
"""Render Vivado create_ip Tcl from a validated JSON recipe and intent JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def tcl_quote(value: object) -> str:
    if isinstance(value, bool):
        value = "true" if value else "false"
    text = str(value).replace("\\", "/")
    return "{" + text.replace("}", "\\}") + "}"


def render(recipe: dict, intent: dict, module_name: str) -> str:
    values = dict(recipe.get("defaults", {}))
    values.update(intent)
    lines = [
        f"create_ip -vlnv {tcl_quote(recipe['vlnv'])} -module_name {tcl_quote(module_name)}",
        "set ip_obj [get_ips " + tcl_quote(module_name) + "]",
        "set_property -dict [list \\",
    ]
    for config_key, value in recipe.get("fixed_config", {}).items():
        lines.append(f"  {config_key} {tcl_quote(value)} \\")
    for intent_key, config_key in recipe["config_map"].items():
        if intent_key in values:
            lines.append(f"  {config_key} {tcl_quote(values[intent_key])} \\")
    lines.append("] $ip_obj")
    lines.append("generate_target all $ip_obj")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipe", required=True, type=Path)
    parser.add_argument("--intent", required=True, type=Path)
    parser.add_argument("--module-name", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    recipe = json.loads(args.recipe.read_text(encoding="utf-8"))
    intent = json.loads(args.intent.read_text(encoding="utf-8"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(recipe, intent, args.module_name), encoding="utf-8", newline="\n")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
