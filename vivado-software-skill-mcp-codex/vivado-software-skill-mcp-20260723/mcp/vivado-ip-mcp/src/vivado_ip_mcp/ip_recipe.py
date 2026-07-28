from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .core import audit_defaults, ip_generate_tcl
from .models import error_result, ok_result


SCHEMA_VERSION = "vivado-ip-recipe/v1"
BUILTIN_RECIPES: dict[str, dict[str, dict[str, Any]]] = {
    "ila": {
        "debug_basic": {
            "schema": SCHEMA_VERSION,
            "ip_name": "ila",
            "recipe_name": "debug_basic",
            "module_name": "ila_debug",
            "version": None,
            "status": "candidate",
            "config": {"C_NUM_OF_PROBES": 1, "C_PROBE0_WIDTH": 32},
            "notes": "Minimal one-probe ILA; validate widths before promoting to a project recipe.",
        }
    },
    "blk_mem_gen": {
        "rom_12x256": {
            "schema": SCHEMA_VERSION,
            "ip_name": "blk_mem_gen",
            "recipe_name": "rom_12x256",
            "module_name": "rom_12x256",
            "version": None,
            "status": "candidate",
            "config": {"Memory_Type": "Single_Port_ROM", "Write_Width_A": 12, "Write_Depth_A": 256},
            "notes": "Template ROM recipe. Must still be validated against Vivado defaults for the target part.",
        }
    },
    "clk_wiz": {
        "single_output_template": {
            "schema": SCHEMA_VERSION,
            "ip_name": "clk_wiz",
            "recipe_name": "single_output_template",
            "module_name": "clk_wiz_0",
            "version": None,
            "status": "candidate",
            "config": {"PRIM_IN_FREQ": 100.0, "CLKOUT1_REQUESTED_OUT_FREQ": 100.0},
            "notes": "Clocking Wizard template; validate exact CONFIG keys against local Vivado.",
        }
    },
    "dds_compiler": {
        "phase_generator_template": {
            "schema": SCHEMA_VERSION,
            "ip_name": "dds_compiler",
            "recipe_name": "phase_generator_template",
            "module_name": "dds_compiler_0",
            "version": None,
            "status": "candidate",
            "config": {},
            "notes": "Placeholder template. Use gui/default/validate before project use.",
        }
    },
    "fifo_generator": {
        "sync_fifo_template": {
            "schema": SCHEMA_VERSION,
            "ip_name": "fifo_generator",
            "recipe_name": "sync_fifo_template",
            "module_name": "fifo_generator_0",
            "version": None,
            "status": "candidate",
            "config": {},
            "notes": "Placeholder template. Use gui/default/validate before project use.",
        }
    },
}


def recipes_root(root: str | None = None) -> Path:
    base = Path(root) if root else Path(__file__).resolve().parents[2]
    path = base / "recipes" / "ip"
    path.mkdir(parents=True, exist_ok=True)
    return path


def recipe_path(ip_name: str, recipe_name: str, root: str | None = None) -> Path:
    return recipes_root(root) / ip_name / f"{recipe_name}.json"


def vivado_ip_recipe_find(ip_name: str | None = None, root: str | None = None) -> dict[str, Any]:
    base = recipes_root(root)
    recipes = []
    builtin = []
    for builtin_ip, items in BUILTIN_RECIPES.items():
        if ip_name and builtin_ip != ip_name:
            continue
        for name, data in sorted(items.items()):
            builtin.append(
                {
                    "ip_name": builtin_ip,
                    "recipe_name": name,
                    "path": "<builtin>",
                    "module_name": data.get("module_name"),
                    "version": data.get("version"),
                    "status": data.get("status", "candidate"),
                    "created_at": None,
                    "notes": data.get("notes"),
                }
            )
    pattern = f"{ip_name}/*.json" if ip_name else "*/*.json"
    for path in sorted(base.glob(pattern)):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        recipes.append(
            {
                "ip_name": path.parent.name,
                "recipe_name": path.stem,
                "path": str(path),
                "module_name": data.get("module_name"),
                "version": data.get("version"),
                "status": data.get("status", "candidate"),
                "created_at": data.get("created_at"),
            }
        )
    return ok_result("vivado_ip_recipe_find", data={"root": str(base), "recipes": recipes, "builtin_recipes": builtin})


def vivado_ip_recipe_promote(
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
    if status not in {"validated", "candidate", "broken"}:
        return error_result("vivado_ip_recipe_promote", f"Invalid recipe status: {status}", "invalid_status")
    path = recipe_path(ip_name, recipe_name, root)
    if path.exists() and not overwrite:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = recipe_path(ip_name, f"{recipe_name}_{stamp}", root)
    path.parent.mkdir(parents=True, exist_ok=True)
    audit = audit_defaults(defaults or {}, final or config, ports=ports)
    data = {
        "schema": SCHEMA_VERSION,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "ip_name": ip_name,
        "recipe_name": path.stem,
        "module_name": module_name,
        "version": version,
        "status": status,
        "config": config,
        "defaults": defaults or {},
        "final": final or {},
        "ports": ports or [],
        "generated_files": generated_files or [],
        "audit": audit,
        "notes": notes or [],
        "evidence": evidence or [],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return ok_result("vivado_ip_recipe_promote", data={"path": str(path), "recipe": data}, artifacts={"recipe": str(path)})


def vivado_ip_recipe_render(ip_name: str, recipe_name: str, root: str | None = None) -> dict[str, Any]:
    path = recipe_path(ip_name, recipe_name, root)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        source = str(path)
    elif ip_name in BUILTIN_RECIPES and recipe_name in BUILTIN_RECIPES[ip_name]:
        data = BUILTIN_RECIPES[ip_name][recipe_name]
        source = "<builtin>"
    else:
        return error_result("vivado_ip_recipe_render", f"Recipe does not exist: {path}", "missing_recipe")
    rendered = ip_generate_tcl(data["ip_name"], data["module_name"], data.get("config", {}), data.get("version"))
    return ok_result("vivado_ip_recipe_render", data={"recipe": data, "tcl": rendered["tcl"]}, artifacts={"recipe": source})


def vivado_ip_recipe_validate_schema(ip_name: str | None = None, root: str | None = None) -> dict[str, Any]:
    found = vivado_ip_recipe_find(ip_name, root).get("data", {})
    errors = []
    checked = []
    for item in found.get("recipes", []):
        path = Path(item["path"])
        data = json.loads(path.read_text(encoding="utf-8"))
        checked.append(str(path))
        for key in ["schema", "ip_name", "recipe_name", "module_name", "config"]:
            if key not in data:
                errors.append({"path": str(path), "missing": key})
        if data.get("schema") != SCHEMA_VERSION:
            errors.append({"path": str(path), "schema": data.get("schema"), "expected": SCHEMA_VERSION})
        status = data.get("status", "candidate")
        if status not in {"validated", "candidate", "broken"}:
            errors.append({"path": str(path), "status": status, "expected": ["validated", "candidate", "broken"]})
    return ok_result("vivado_ip_recipe_validate_schema", data={"checked": checked, "schema_errors": errors, "valid": not errors})
