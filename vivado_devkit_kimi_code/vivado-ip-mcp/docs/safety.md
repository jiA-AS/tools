# Safety policy

## Filesystem

- Do not directly delete files.
- If cleanup is required, move files into `Rubbish bin/` and record a manifest.
- Build outputs default to project-local folders.
- `vivado_build_bitstream` rejects output directories outside the project root.

## Vivado project safety

- `vivado_status` is read-only.
- `vivado_build_bitstream` may reset runs only when `reset_runs=true`.
- No tool edits RTL source files.
- No tool deletes Vivado run directories.

## Hardware safety

- `vivado_program_sram` only programs volatile SRAM.
- Persistent programming formats are refused by default: `.mcs`, `.bin`,
  `.prm`, `.pdi`, `.rbt`, `.svf`.
- Flash programming is not implemented in this MCP.
- A future flash tool must be separate and require an explicit high-risk flag.

## Agent behavior

Agents should follow the lightest valid route:

```text
status -> report_parse -> ip_probe/ip_validate -> build -> program_sram -> capture_ila
```

Do not build when existing status and reports are enough. Do not program when a
bitstream has not been reviewed. Do not capture ILA without an LTX file.
