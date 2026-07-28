# Tool contracts

All new tools return the same envelope:

```json
{
  "ok": true,
  "tool": "tool_name",
  "data": {},
  "errors": [],
  "warnings": [],
  "artifacts": {},
  "logs": {}
}
```

When `ok=false`, `errors[0].code` is intended for agent routing and
`errors[0].message` is intended for humans.

## Project and report tools

### `vivado_status_tool`

Inputs:

- `project`: `.xpr` path or directory containing exactly one `.xpr`.
- `vivado`: optional Vivado executable path.
- `timeout`: seconds.

Behavior:

- Opens the project and reads properties, filesets, runs, bitstreams, LTX files,
  and reports.
- Does not launch, reset, implement, program, or modify user RTL.

### `vivado_report_parse_tool`

Inputs:

- `timing`: optional timing summary report path.
- `utilization`: optional utilization report path.
- `drc`: optional DRC report path.
- `power`: optional power report path.
- `methodology`: optional methodology report path.
- `cdc`: optional CDC report path.
- `route_status`: optional route status report path.
- `clock_interaction`: optional clock interaction report path.
- `reports`: optional map of extra report kinds to paths.

Outputs:

- timing: `wns`, `tns`, `whs`, `ths`, `violated`.
- utilization: `lut`, `ff`, `dsp`, `bram`.
- drc: `errors`, `critical_warnings`, `warnings`, `infos`, `violated`.
- power: total/dynamic/static power when present.
- methodology/cdc: severity counts.
- route_status: routed/unrouted status.
- clock_interaction: unsafe/partial/no-path counts.

## Build tool

### `vivado_build_bitstream_tool`

Inputs:

- `project`, `vivado`, optional `top`.
- `jobs`, `reset_runs`, `output_dir`, `timeout`.

Behavior:

- Project-mode synth/impl/write_bitstream.
- If `reset_runs=false`, completed runs are reused and not reset.
- Generates timing/utilization/DRC reports and parses them.
- Does not program hardware.

## Hardware tools

### `vivado_program_sram_tool`

Inputs:

- `bitstream`: must be `.bit`.
- Optional `ltx`, `device_filter`, `cable`, `timeout`, `dry_run`.

Behavior:

- Opens Hardware Manager and programs volatile FPGA SRAM.
- Refuses persistent image formats: `.mcs`, `.bin`, `.prm`, `.pdi`, `.rbt`,
  `.svf`.
- Never calls `write_cfgmem`.

### `vivado_hw_list_tool`

Inputs:

- Optional `vivado`, `cable`, `timeout`.

Behavior:

- Opens Hardware Manager.
- Lists targets and devices.
- Does not program or modify hardware.

### `vivado_capture_ila_tool`

Inputs:

- Required `ltx`.
- Optional `bitstream` with `download=true`.
- Optional `trigger_probe`, `trigger_value`, `sample_count`, `output_dir`.
- Optional `ila_core`, `sample_depth`, `cable`, `device_filter`.

Behavior:

- Can SRAM-download first, then capture.
- Can capture without downloading if hardware already has the matching bit/LTX.
- Exports CSV and decodes first samples.

### `vivado_ila_list_tool`

Inputs:

- Optional `vivado`, `ltx`, `cable`, `device_filter`, `timeout`.

Behavior:

- Lists ILA cores and probes visible over Hardware Manager.
- Uses `.ltx` if provided.

### `vivado_decode_ila_csv_tool`

Inputs:

- `csv_file`, `sample_count`.

Behavior:

- Parses a previously exported Vivado ILA CSV.
- Does not call Vivado.

## IP tools

Old MCP names are retained:

- `ip_find_tool`
- `vivado_ipdef_info_tool`
- `ip_gui_params_tool`
- `ip_probe_defaults_tool`
- `ip_validate_config_tool`
- `ip_generate_tcl_tool`
- `ip_audit_defaults_tool`

Preferred names:

- `vivado_ip_find`
- `vivado_ipdef_info`
- `vivado_ip_gui_params`
- `vivado_ip_probe_defaults`
- `vivado_ip_validate_config`
- `vivado_ip_generate_tcl`
- `vivado_ip_audit_defaults`

### `vivado_ipdef_info` / `vivado_ipdef_info_tool`

Inputs:

- `vivado`: Vivado executable path.
- `part`: part used only to create a lightweight project context.
- Either `vlnv`, or both `ip_name` and `version`.
- Optional `timeout`.

Behavior:

- Calls Vivado `get_ipdefs` in a temporary project.
- Returns catalog metadata: `VLNV`, `NAME`, `DISPLAY_NAME`, `VERSION`,
  `PRODUCT_GUIDE`, `XML_FILE_NAME`, supported families and supported parts.
- Does not instantiate IP.
- Does not return `CONFIG.*`; use `vivado_ip_gui_params` and
  `vivado_ip_probe_defaults` for parameter schema and instance defaults.

Recipe tools:

- `vivado_ip_recipe_find_tool`
- `vivado_ip_recipe_promote_tool`
- `vivado_ip_recipe_render_tool`
- `vivado_ip_recipe_validate_schema_tool`

## VIO tools

These tools operate only when the bitstream already contains a VIO IP.

- `vivado_vio_list_tool`: list VIO cores and probes.
- `vivado_vio_read_tool`: read current probe values.
- `vivado_vio_write_tool`: write one output probe.
- `vivado_vio_pulse_tool`: write one output probe and return it to 0.

They do not add VIO IP to a project. Adding VIO changes RTL/IP/debug topology
and must be a separate project change.
