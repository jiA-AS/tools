from __future__ import annotations

import os
from pathlib import Path


def resolve_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def as_vivado_path(path: str | Path) -> str:
    return str(path).replace("\\", "/")


def find_vivado(vivado: str | None = None, vivado_root: str | None = None) -> str | None:
    if vivado:
        return str(resolve_path(vivado))

    env_bin = os.environ.get("VIVADO_BIN")
    if env_bin:
        return str(resolve_path(env_bin))

    root = vivado_root or os.environ.get("XILINX_VIVADO")
    if root:
        candidate = resolve_path(root) / "bin" / "vivado.bat"
        if candidate.exists():
            return str(candidate)
        candidate = resolve_path(root) / "bin" / "vivado"
        if candidate.exists():
            return str(candidate)

    return None


def is_within(path: str | Path, root: str | Path) -> bool:
    try:
        resolve_path(path).relative_to(resolve_path(root))
        return True
    except ValueError:
        return False


def safe_output_dir(project: str | Path, output_dir: str | Path | None = None) -> Path:
    project_path = resolve_path(project)
    project_root = project_path.parent if project_path.suffix.lower() == ".xpr" else project_path
    out = resolve_path(output_dir) if output_dir else project_root / "mcp_out"
    if not is_within(out, project_root):
        raise ValueError(f"Output directory must be under project root: {out}")
    out.mkdir(parents=True, exist_ok=True)
    return out
