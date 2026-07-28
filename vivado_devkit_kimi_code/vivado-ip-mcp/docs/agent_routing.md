# Agent routing guide

This MCP is a post-code Vivado automation layer. It is for checking, building,
programming SRAM, capturing ILA, parsing reports, and managing IP declarations.
It is not a Verilog generator by itself.

## Default route

1. `vivado_status_tool`
2. `vivado_report_parse_tool`
3. IP tools only if an IP must be declared or audited.
4. `vivado_build_bitstream_tool`
5. `vivado_program_sram_tool`
6. `vivado_hw_list_tool` if hardware state is unclear.
7. `vivado_ila_list_tool` if ILA core/probe names are unknown.
8. `vivado_capture_ila_tool`

## When to stop early

- If status shows `impl_1` complete and reports are clean, do not rebuild unless
  the user asks for a fresh bitstream.
- If reports show timing or DRC errors, stop before programming.
- If no `.ltx` exists, stop before ILA capture and explain that probes are
  missing.
- If multiple devices or ILA cores exist, enumerate first and require an
  explicit selector.
- If the user passes `.mcs` or another persistent image to SRAM programming,
  refuse.

## CPU project route

For the CPU project:

1. Read status.
2. Parse `build/timing_summary.rpt`, `build/utilization.rpt`, `build/drc.rpt`.
3. Build only when RTL/XDC/IP changed.
4. Program SRAM only after bit path and LTX path are known.
5. Capture ILA and inspect `PC`, `IR`, `CAR`, `ACC`, `MR`, `mem_a4`,
   `display_hex` if those probes are present.

## MCP startup check

After changing server code, restart the MCP server. Then call a zero-risk tool:

```json
{
  "tool": "vivado_report_parse_tool",
  "timing": "path/to/timing_summary.rpt"
}
```

If this works, routing is connected. A Vivado-launching tool can still fail if
the server process cannot start `vivado.bat`; in that case inspect the returned
`logs.diagnostics`, `logs.stdout_log`, and try the same command through the CLI.

## VIO route

VIO is only useful if the current bitstream contains VIO IP.

Use:

1. `vivado_vio_list_tool`
2. `vivado_vio_read_tool`
3. `vivado_vio_write_tool` or `vivado_vio_pulse_tool`
4. `vivado_capture_ila_tool` to observe the effect

Do not add VIO to a final student hand-in build unless the assignment allows
debug IP. Prefer a separate debug build.
