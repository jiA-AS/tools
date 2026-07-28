# vivado-ip-mcp

Small MCP-compatible helper for Vivado IP declaration and read-only Vivado
project inspection. It focuses on IP Catalog inspection, GUI-to-`CONFIG.*`
mapping, default probing, configuration validation, Tcl rendering, recipe
promotion, project status checks, and report parsing.

The current implementation covers the P0-P6 route: read-only inspection,
controlled bitstream builds, SRAM-only programming, ILA capture, and IP recipe
promotion. Flash programming is intentionally not supported.

This repository is the current mainline MCP prototype for the broader Vivado
post-code flow. The directory and Python package names stay `vivado-ip-mcp` and
`vivado_ip_mcp` for compatibility; the preferred new tool names use
`vivado_*` / `vivado_ip_*`.

## Install and Register

From this directory:

```powershell
python -m pip install -e .
python vivado_ip_mcp.py --help
```

Codex MCP config entry:

```toml
[mcp_servers."vivado-ip"]
command = "python"
args = ["C:\\Users\\27746\\Documents\\Codex\\2026-04-24\\https-github-com-qingquanyao-xilinx-skill\\vivado-ip-mcp\\vivado_ip_mcp.py", "mcp-stdio"]
```

After changing server code, restart the MCP server. Confirm routing with a
zero-risk report parser call before launching Vivado.

## CLI Examples

```powershell
python vivado_ip_mcp.py ip-find --vivado-root E:\NoSpaceProgram\Xilinx\Vivado\2023.2 --keyword dds

python vivado_ip_mcp.py vivado-ipdef-info --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a75tfgg484-2 --vlnv xilinx.com:ip:xfft:9.1 --out scratch\xfft_ipdef.json

python vivado_ip_mcp.py ip-gui-params --vivado-root E:\NoSpaceProgram\Xilinx\Vivado\2023.2 --ip-name dds_compiler --out scratch\dds_params.json

python vivado_ip_mcp.py ip-probe-defaults --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a100tfgg484-2 --ip-name dds_compiler --out scratch\dds_defaults.json

python vivado_ip_mcp.py ip-validate-config --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a100tfgg484-2 --ip-name dds_compiler --module-name dds_compiler_0 --config scratch\dds_config.json --out scratch\dds_validate.json

python vivado_ip_mcp.py vivado-status --project E:\CODE_storage\FPGA_Xilinx\CPU_Design_xc7a75tfgg484-2\CPU_Design_xc7a75tfgg484_2.xpr --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --out scratch\cpu_status.json

python vivado_ip_mcp.py vivado-report-parse --timing path\to\timing_summary.rpt --utilization path\to\utilization.rpt --drc path\to\drc.rpt --out scratch\reports.json

python vivado_ip_mcp.py vivado-build-bitstream --project E:\CODE_storage\FPGA_Xilinx\CPU_Design_xc7a75tfgg484-2\CPU_Design_xc7a75tfgg484_2.xpr --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --jobs 8 --output-dir E:\CODE_storage\FPGA_Xilinx\CPU_Design_xc7a75tfgg484-2\build --out scratch\build.json

python vivado_ip_mcp.py vivado-program-sram --bitstream path\to\design.bit --ltx path\to\debug.ltx --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --device-filter xc7a75t*

python vivado_ip_mcp.py vivado-capture-ila --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --ltx path\to\debug.ltx --output-dir scratch\ila --sample-count 16

python vivado_ip_mcp.py vivado-ip-recipe-promote --ip-name blk_mem_gen --recipe-name rom_12x256 --module-name rom_12x256 --config scratch\rom_config.json

python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name blk_mem_gen --recipe-name rom_12x256

python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name xfft --recipe-name fixed_1024_stream_16bit_natural_order

python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name fir_compiler --recipe-name hilbert_23tap_16bit_static
```

## MCP Mode

```powershell
python vivado_ip_mcp.py mcp-stdio
```

Codex config entry:

```toml
[mcp_servers."vivado-ip"]
command = "python"
args = ["C:\\Users\\27746\\Documents\\Codex\\2026-04-24\\https-github-com-qingquanyao-xilinx-skill\\vivado-ip-mcp\\vivado_ip_mcp.py", "mcp-stdio"]
```

Exposed tools:

- `ip_find_tool`
- `vivado_ipdef_info_tool`
- `ip_gui_params_tool`
- `ip_probe_defaults_tool`
- `ip_validate_config_tool`
- `ip_generate_tcl_tool`
- `ip_audit_defaults_tool`
- `vivado_status_tool`
- `vivado_report_parse_tool`
- `vivado_build_bitstream_tool`
- `vivado_program_sram_tool`
- `vivado_hw_list_tool`
- `vivado_capture_ila_tool`
- `vivado_ila_list_tool`
- `vivado_decode_ila_csv_tool`
- `vivado_ip_find`
- `vivado_ipdef_info`
- `vivado_ip_gui_params`
- `vivado_ip_probe_defaults`
- `vivado_ip_validate_config`
- `vivado_ip_generate_tcl`
- `vivado_ip_audit_defaults`
- `vivado_ip_recipe_find_tool`
- `vivado_ip_recipe_promote_tool`
- `vivado_ip_recipe_render_tool`
- `vivado_ip_recipe_validate_schema_tool`
- `vivado_vio_list_tool`
- `vivado_vio_read_tool`
- `vivado_vio_write_tool`
- `vivado_vio_pulse_tool`

CLI compatibility:

- Old `ip-*` commands are retained.
- New aliases such as `vivado-ip-find`, `vivado-ip-gui-params`, and
  `vivado-ip-generate-tcl` are preferred for new scripts.

## Result Envelope

New P1/P2 tools return a stable MCP envelope:

```json
{
  "ok": true,
  "tool": "vivado_status",
  "data": {},
  "errors": [],
  "warnings": [],
  "artifacts": {},
  "logs": {}
}
```

The existing IP tools remain backward compatible for now and will be migrated
gradually.

## Safety Notes

- `vivado_program_sram` refuses persistent images such as `.mcs`, `.bin`,
  `.prm`, `.pdi`, `.rbt`, and `.svf`.
- Build outputs are constrained to the project directory by default.
- ILA capture requires an `.ltx` file and writes CSV outputs to an explicit or
  adjacent `mcp_out` folder.
- No tool deletes Vivado run directories or writes configuration memory.

## Documentation

- [Tool contracts](docs/tool_contracts.md)
- [Safety policy](docs/safety.md)
- [IP recipe flow](docs/ip_recipe_flow.md)
- [Agent routing](docs/agent_routing.md)
- [Local regression](docs/regression.md)
- [xFFT and FIR Hilbert probe](ip_analysis_vivado_2023_2/reports/xfft_fir_hilbert_probe.md)

## Local Regression

Smoke tests without hardware:

```powershell
python scripts\local_regression.py
```

Include CPU bitstream build:

```powershell
python scripts\local_regression.py --include-build
```

Hardware programming and ILA capture are opt-in:

```powershell
python scripts\local_regression.py --include-hardware
```
