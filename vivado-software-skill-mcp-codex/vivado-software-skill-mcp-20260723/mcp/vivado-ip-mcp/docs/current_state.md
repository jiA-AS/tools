# P0 current state audit

Date: 2026-05-21

This note records the current state before expanding `vivado-ip-mcp` into a
general Vivado post-code MCP. It is intentionally read-only: no files were
deleted, moved, or rewritten as part of this audit.

## Repository layout

- `vivado-ip-mcp/` is the active local git repository.
- `vivado-ip-mcp/src/vivado_ip_mcp/` contains the current MCP implementation.
- `vivado-ip-mcp/Rubbish bin/` exists and is the only acceptable destination
  for future cleanup moves.
- The parent workspace is not a git repository. The parent `AGENTS.md` is the
  route/design document for the broader MCP refactor.

## Current implemented tools

The current MCP is focused on Vivado IP declaration:

- `ip_find_tool`: search installed Xilinx IP directories.
- `ip_gui_params_tool`: extract GUI-facing parameters from `xgui/*.tcl` and
  `component.xml`.
- `ip_probe_defaults_tool`: create a temporary Vivado project and read actual
  default `CONFIG.*` values.
- `ip_validate_config_tool`: apply a proposed IP config, generate targets, and
  audit generated properties/files/ports.
- `ip_audit_defaults_tool`: compare defaults, final config, and unexpected
  generated ports.
- `ip_generate_tcl_tool`: render reviewed `create_ip` / `set_property` Tcl.

The previous public `vivado-mcp` experiment is not treated as trusted source
code. This repository keeps the known-good IP work and grows it gradually.

## Scratch assets worth keeping

The parent `scratch/mcp_test/` directory contains useful captured fixtures:

- `ip_find_dds.json`
- `dds_gui_params.json`
- `dds_defaults_vivado.json`
- `dds_validate.json`
- `ila_validate.json`
- `clk_wiz_validate.json`
- `DAC_DDR_validate.json`
- `config_*.json`

These are useful as regression inputs when formal tests are added. They should
not be deleted. If future cleanup is needed, move obsolete scratch folders into
`Rubbish bin/` and add a manifest describing source, destination, time, and
reason.

## Gap against the target design

Missing before P1/P2:

- Unified MCP result envelope: `ok`, `errors`, `warnings`, `artifacts`, `logs`.
- Shared path helpers for Windows/Vivado path normalization.
- Shared Vivado batch runner that preserves Tcl/log locations.
- Read-only project status inspection.
- Report parsing for timing/utilization/DRC outputs.

Deferred beyond P2:

- Synthesis/implementation/bitstream generation.
- SRAM programming.
- ILA capture.
- IP recipe persistence and migration.
- Any cleanup or destructive project maintenance.
