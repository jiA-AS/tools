from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

RUNNER_VERSION = "runner-env-v5"


USER_HOME = Path.home()

WINDOWS_ENV_DEFAULTS = {
    "SystemRoot": r"C:\Windows",
    "WINDIR": r"C:\Windows",
    "COMSPEC": r"C:\Windows\System32\cmd.exe",
    "PROCESSOR_ARCHITECTURE": "AMD64",
    "HOMEDRIVE": USER_HOME.drive or r"C:",
    "HOMEPATH": str(USER_HOME)[len(USER_HOME.drive) :] if USER_HOME.drive else str(USER_HOME),
    "USERPROFILE": str(USER_HOME),
    "APPDATA": str(USER_HOME / "AppData" / "Roaming"),
    "LOCALAPPDATA": str(USER_HOME / "AppData" / "Local"),
    "PROGRAMDATA": r"C:\ProgramData",
    "TEMP": str(USER_HOME / "AppData" / "Local" / "Temp"),
    "TMP": str(USER_HOME / "AppData" / "Local" / "Temp"),
}


def write_tcl(work_dir: str | Path, label: str, tcl: str) -> Path:
    work = Path(work_dir)
    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    path = logs / f"{label}.tcl"
    path.write_text(tcl, encoding="utf-8", newline="\n")
    return path


def vivado_args(vivado: str, tcl_path: Path, fallback: bool = False) -> list[str]:
    args = [vivado, "-mode", "batch", "-nojournal", "-nolog", "-source", str(tcl_path)]
    if Path(vivado).suffix.lower() in {".bat", ".cmd"}:
        if fallback:
            return ["cmd.exe", "/s", "/c", f'call "{vivado}" -mode batch -nojournal -nolog -source "{tcl_path}"']
        return ["cmd.exe", "/d", "/c", "call", *args]
    return args


def write_vivado_wrapper(work_dir: str | Path, label: str, vivado: str, tcl_path: Path) -> Path:
    logs = Path(work_dir) / "logs"
    path = logs / f"{label}.cmd"
    wrapper_log = logs / f"{label}.wrapper.log"
    # A wrapper avoids fragile cmd.exe quoting when MCP launches vivado.bat.
    path.write_text(
        "\n".join(
            [
                "@echo off",
                f'set "MCP_WRAPPER_LOG={wrapper_log}"',
                'echo wrapper-start > "%MCP_WRAPPER_LOG%"',
                'echo cwd=%CD% >> "%MCP_WRAPPER_LOG%"',
                'echo path=%PATH% >> "%MCP_WRAPPER_LOG%"',
                'echo comspec=%COMSPEC% >> "%MCP_WRAPPER_LOG%"',
                'echo systemroot=%SystemRoot% >> "%MCP_WRAPPER_LOG%"',
                'echo processor_architecture=%PROCESSOR_ARCHITECTURE% >> "%MCP_WRAPPER_LOG%"',
                'echo processor_architew6432=%PROCESSOR_ARCHITEW6432% >> "%MCP_WRAPPER_LOG%"',
                f'echo vivado={vivado} >> "%MCP_WRAPPER_LOG%"',
                f'echo tcl={tcl_path} >> "%MCP_WRAPPER_LOG%"',
                f'if not exist "{vivado}" (',
                '  echo vivado-missing >> "%MCP_WRAPPER_LOG%"',
                '  type "%MCP_WRAPPER_LOG%"',
                "  exit /b 9009",
                ")",
                f'call "{vivado}" -mode batch -nojournal -nolog -source "{tcl_path}" >> "%MCP_WRAPPER_LOG%" 2>&1',
                "set MCP_RC=%ERRORLEVEL%",
                'echo wrapper-return=%MCP_RC% >> "%MCP_WRAPPER_LOG%"',
                'type "%MCP_WRAPPER_LOG%"',
                "exit /b %MCP_RC%",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\r\n",
    )
    return path


def vivado_subprocess_env(vivado: str) -> dict[str, str]:
    env = dict(os.environ)
    vivado_bin = str(Path(vivado).resolve().parent)
    path = env.get("PATH", "")
    if vivado_bin.lower() not in path.lower():
        env["PATH"] = vivado_bin + (";" + path if path else "")
    for key, value in WINDOWS_ENV_DEFAULTS.items():
        env.setdefault(key, value)
    env["PATHEXT"] = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD")
    return env


def run_process(args: list[str], work: Path, timeout: int, vivado: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=work,
        text=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=vivado_subprocess_env(vivado),
        creationflags=0,
        timeout=timeout,
    )


def attempt_summary(args: list[str], result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    stdout = result.stdout or ""
    return {
        "args": args,
        "returncode": result.returncode,
        "stdout_len": len(stdout),
        "stdout_tail": "\n".join(stdout.splitlines()[-12:]),
    }


def run_vivado_batch(vivado: str, tcl: str, work_dir: str | Path, label: str, timeout: int) -> dict[str, Any]:
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    tcl_path = write_tcl(work, label, tcl)
    stdout_path = work / "logs" / f"{label}.stdout.log"
    wrapper_path = None
    if Path(vivado).suffix.lower() in {".bat", ".cmd"}:
        wrapper_path = write_vivado_wrapper(work, label, vivado, tcl_path)
        args = ["cmd.exe", "/d", "/c", str(wrapper_path)]
    else:
        args = vivado_args(vivado, tcl_path)
    result = run_process(args, work, timeout, vivado)
    attempts = [attempt_summary(args, result)]
    if result.returncode != 0 and not (result.stdout or "").strip() and Path(vivado).suffix.lower() not in {".bat", ".cmd"}:
        fallback_args = vivado_args(vivado, tcl_path, fallback=True)
        result = run_process(fallback_args, work, timeout, vivado)
        attempts.append(attempt_summary(fallback_args, result))
    stdout = result.stdout or ""
    wrapper_log_path = work / "logs" / f"{label}.wrapper.log"
    if not stdout.strip() and wrapper_log_path.exists():
        stdout = wrapper_log_path.read_text(encoding="utf-8", errors="replace")
    stdout_path.write_text(stdout, encoding="utf-8", errors="replace", newline="\n")
    diagnostics = {
        "runner_version": RUNNER_VERSION,
        "runner_module": __file__,
        "cwd": str(work),
        "vivado": vivado,
        "vivado_exists": Path(vivado).exists(),
        "comspec": os.environ.get("COMSPEC"),
        "systemroot": os.environ.get("SystemRoot"),
        "userprofile": os.environ.get("USERPROFILE"),
        "temp": os.environ.get("TEMP"),
        "path_head": os.environ.get("PATH", "")[:500],
        "child_env_path": vivado_subprocess_env(vivado).get("PATH", ""),
        "child_env_arch": vivado_subprocess_env(vivado).get("PROCESSOR_ARCHITECTURE", ""),
        "wrapper": str(wrapper_path) if wrapper_path else None,
        "wrapper_log": str(wrapper_log_path) if wrapper_log_path.exists() else None,
        "attempts": attempts,
    }
    return {
        "returncode": result.returncode,
        "stdout": stdout,
        "stdout_tail": "\n".join(stdout.splitlines()[-80:]),
        "tcl": str(tcl_path),
        "stdout_log": str(stdout_path),
        "diagnostics": diagnostics,
    }
