# Handoff Schema

Preferred path:

```text
hardware/handoff.json
```

Minimal schema:

```json
{
  "project": {
    "path": "",
    "name": "",
    "tool": "vivado",
    "vivado_version": "",
    "part": "",
    "board": "",
    "top": "",
    "language": "verilog"
  },
  "sources": {
    "rtl": [],
    "headers": [],
    "constraints": [],
    "testbenches": [],
    "mem_init": []
  },
  "flows": {
    "simulation": {"enabled": true, "tops": []},
    "synthesis": {"enabled": true, "run": "synth_1"},
    "implementation": {"enabled": true, "run": "impl_1"},
    "bitstream": {"enabled": true, "path": ""},
    "program": {"enabled": false, "hardware_target": "auto", "device_filter": ""},
    "debug": {"enabled": false, "ltx": "", "ila": [], "vio": []},
    "patch": {"enabled": false, "type": "", "inputs": []},
    "incremental": {"enabled": false, "checkpoint": ""}
  },
  "observability": {
    "signals": [],
    "expected_outputs": [],
    "capture_depth": 1024,
    "trigger": ""
  },
  "metadata": {
    "label": "",
    "notes": ""
  },
  "ip": {
    "enabled": false,
    "repos": [],
    "xci": [],
    "bd": [],
    "policy": "manual"
  }
}
```

`metadata` is optional and must not drive Tcl control flow. Use it only for report wording and observation hints.

If the manifest is missing, infer only:

- project path
- project name
- synthesis run name
- implementation run name
- obvious `.bit` and `.ltx` artifact paths

Do not infer board behavior from a design name.
