from __future__ import annotations

from typing import Any


def ok_result(
    tool: str,
    data: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    artifacts: dict[str, Any] | None = None,
    logs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "ok": True,
        "tool": tool,
        "data": data or {},
        "errors": [],
        "warnings": warnings or [],
        "artifacts": artifacts or {},
        "logs": logs or {},
    }


def error_result(
    tool: str,
    message: str,
    code: str = "error",
    details: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    logs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "ok": False,
        "tool": tool,
        "data": {},
        "errors": [{"code": code, "message": message, "details": details or {}}],
        "warnings": warnings or [],
        "artifacts": {},
        "logs": logs or {},
    }
