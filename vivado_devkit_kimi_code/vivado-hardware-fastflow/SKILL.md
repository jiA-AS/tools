---
name: vivado-hardware-fastflow
description: >
  Vivado Hardware Fastflow. Use for post-code Vivado workflows on existing
  projects: inspect .xpr state, run the lightest valid Tcl route, synthesize,
  implement, generate bitstreams, program boards through Hardware Manager,
  capture ILA data, parse reports, and prepare artifacts. This skill is for
  after RTL/HLS/IP/project code already exists; it must not implement CPU,
  DSP, communication, or other design logic. 中文触发词：综合、实现、比特流、
  烧录、上板、ILA抓取。
---

# Vivado Hardware Fastflow

Use this skill only after design code and a Vivado project or equivalent handoff already exist. Treat it as a post-code execution layer for fast hardware iteration.

Do not generate or refactor RTL because this skill triggered. Route to a code-generation or design skill first when source logic is missing or broken.

## Core Rule

Choose the lightest route that can answer the user's request:

```text
inspect -> simulate -> synthesize -> implement -> bitstream -> program -> capture debug
```

Do not run implementation or bitstream generation when synthesis answers the question. Do not claim hardware validity from simulation alone.

## Required Context

Before generating scripts or running Vivado, determine:

- Vivado version or executable path, if discoverable.
- Project path (`.xpr`) or handoff manifest path.
- Target part/board from project properties or handoff.
- Top module and active runs.
- Whether hardware programming/debug is requested.
- Whether `.ltx`, ILA, or VIO artifacts exist for hardware capture.

If an existing `hardware/handoff.json` exists, use it. If not, inspect the `.xpr` and create route-specific scripts with conservative defaults.

## Route Selection

Read [references/routing.md](references/routing.md) before deciding a route when the user asks for a build, board test, or hardware-debug action.

Read [references/handoff_schema.md](references/handoff_schema.md) before creating or consuming `hardware/handoff.json`.

Read [references/tcl_feasibility.md](references/tcl_feasibility.md) before generating Tcl for a route you have not used in the current thread.

Read [references/artifacts.md](references/artifacts.md) when deciding output locations, logs, reports, and user-facing summaries.

Read [references/ip_flow.md](references/ip_flow.md) when the request mentions Vivado IP, IP Catalog, `.xci`, Block Memory Generator, Clocking Wizard, FIFO Generator, ILA, VIO, DDS Compiler, or any other reusable IP core.

Read [references/board_profiles.md](references/board_profiles.md) when a task mentions a physical board, XDC constraints, keys, switches, LEDs, seven-segment displays, ADC/DAC headers, programming mode, or board-level wiring.

Read [references/project_discipline.md](references/project_discipline.md) before creating or reorganizing a Vivado project, migrating from an older project, adding debug probes, or deciding whether logic should be handwritten RTL or managed IP.

Read [references/kimi-work-lessons.md](references/kimi-work-lessons.md) when running hardware flows under Kimi Work (probe visibility after programming, VIO/ILA runtime sequences, vivado.bat launch issues, long-build detached pattern).

## Tcl Generation

Prefer project-mode Tcl for student, board, and contest projects:

```text
open_project
launch_simulation
launch_runs
wait_on_run
open_hw_manager
connect_hw_server
program_hw_devices
run_hw_ila
wait_on_hw_ila
upload_hw_ila_data
write_hw_ila_data
```

Use non-project mode only when the handoff explicitly requests it or no `.xpr` exists.

Use `scripts/render_templates.py` to generate route scripts from `hardware/handoff.json`:

```powershell
python <skill>/scripts/render_templates.py --handoff <project>/hardware/handoff.json --route bitstream --out <project>/hardware/fastflow
```

Available routes in the renderer:

```text
env_check
simulate
synth
impl
bitstream
program
capture_ila
```

## Hardware Safety

Hardware Manager automation must be explicit and observable:

- Report the selected cable, target, and device when possible.
- Do not erase or program persistent flash unless the user explicitly asks.
- Default to volatile FPGA programming with `.bit`.
- Require `.ltx` or existing debug probes before ILA capture.
- If hardware is not connected, stop at the programming/debug route and report the missing hardware state.
- 烧录（program）与 ILA 捕获（capture_ila）属于硬件写操作：执行前必须向用户确认目标硬件已正确连接，并让用户确认所选 cable/target/device，避免在多 cable 环境下烧错板。未经用户确认不得执行 `program_hw_devices` 或 `run_hw_ila`。

## IP Core Handling

Use IP recipes and notes instead of memory when declaring IP configuration.

If a matching recipe exists under `ip_recipes/`, load it and render Tcl from the recipe. Do not re-discover the IP unless the Vivado version, part family, or requested configuration exceeds the recipe contract.

If no recipe exists:

1. Probe local Vivado IP Catalog with `get_ipdefs`.
2. Create a temporary instance with `create_ip -vlnv <vlnv-or-wildcard>`.
3. Export `CONFIG.*` properties and generated `.xci`.
4. Produce a draft recipe.
5. Generate Tcl from the draft recipe.
6. Verify with Vivado `create_ip`, `set_property`, and `generate_target`.
7. Promote the recipe only after validation.

Do not guess `CONFIG.*` names. Prefer local Vivado property extraction, existing `.xci` files, or official docs.

Treat recipes as living engineering notes: record why each non-default value exists, what Vivado accepted, what generated ports appeared, what failed before, and how to re-check it. If later hardware, simulation, or generation evidence contradicts a recipe, downgrade its status, add the failure note, re-run validation, and promote a corrected version instead of silently editing from memory.

## Domain Boundary

This skill is domain-agnostic. CPU, math pipeline, communication modem, data capture, and generic RTL projects are all just completed Vivado designs at this stage.

Optional metadata may name probes, expected observations, trigger hints, or report wording. It must not affect the core Tcl route.

## Reporting

Always report:

- Route chosen and why.
- Tcl files generated or executed.
- Key output artifacts (`.bit`, `.ltx`, `.dcp`, `.rpt`, `.wdb`, `.csv`).
- Build status and the first meaningful failure if any.
- Whether the result is simulation-only, implemented, bitstream-generated, programmed, or hardware-captured.

Never present a simulated waveform as board validation.
