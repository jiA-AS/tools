# IP recipe flow

Use recipes when an IP configuration has been validated once and should be
reused without re-reading every GUI option. A recipe is a checked note: it must
record evidence, limits, and pitfalls so it can be corrected when later proof
shows it was incomplete.

## Contract

The MCP owns IP declaration mechanics, not lab-level design decisions. The
design layer must provide the intended IP function and visible configuration
intent; MCP tools then discover, validate, render, and promote the exact Vivado
declaration.

The required route is:

```text
vivado_ip_find
  -> vivado_ipdef_info
  -> vivado_ip_gui_params
  -> vivado_ip_probe_defaults
  -> vivado_ip_validate_config
  -> vivado_ip_recipe_promote
```

Rendered Tcl must use:

```tcl
create_ip ...
set_property -dict [list CONFIG.<key> {value} ...] [get_ips <module>]
generate_target all [get_ips <module>]
```

Do not simulate GUI tab order. If Vivado accepts the one-shot dictionary and
`generate_target all` succeeds, the declaration is valid. If Vivado derives or
ignores a branch-disabled parameter, preserve the final property in the recipe
and avoid forcing that key next time.

## Recipe status and notes

Use lightweight status values:

- `validated`: `create_ip`, `set_property -dict`, `generate_target all`, and interface audit passed.
- `candidate`: a useful template or draft that still needs validation for this Vivado/part/config branch.
- `broken`: a known bad note kept to prevent repeated mistakes.

Every promoted recipe should include notes about:

- GUI intent to `CONFIG.*` mapping;
- accepted defaults and hazardous defaults;
- branch-disabled or derived parameters;
- expected ports and absent ports;
- warnings that are harmless or blocking;
- evidence path or command used for validation;
- how to re-check it later.

When later evidence contradicts a recipe, downgrade the old note to `broken` or
`candidate`, add the failure evidence, re-run the unknown-IP route, and promote
a corrected version. Do not silently patch `CONFIG.*` from memory.

## Unknown IP

1. Find local IP definitions:

```powershell
python vivado_ip_mcp.py vivado-ip-find --vivado-root E:\NoSpaceProgram\Xilinx\Vivado\2023.2 --keyword blk_mem
```

2. Confirm the exact Vivado IP definition with `get_ipdefs`:

```powershell
python vivado_ip_mcp.py vivado-ipdef-info --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a75tfgg484-2 --vlnv xilinx.com:ip:blk_mem_gen:8.4 --out scratch\blk_mem_ipdef.json
```

This step returns catalog metadata such as `VLNV`, `PRODUCT_GUIDE`, and
`XML_FILE_NAME`. It does not return `CONFIG.*`; use the next steps for that.

3. Read GUI-facing parameters:

```powershell
python vivado_ip_mcp.py vivado-ip-gui-params --vivado-root E:\NoSpaceProgram\Xilinx\Vivado\2023.2 --ip-name blk_mem_gen --out scratch\blk_mem_params.json
```

4. Probe actual Vivado defaults:

```powershell
python vivado_ip_mcp.py vivado-ip-probe-defaults --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a75tfgg484-2 --ip-name blk_mem_gen --out scratch\blk_mem_defaults.json
```

5. Validate a proposed config:

```powershell
python vivado_ip_mcp.py vivado-ip-validate-config --vivado E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat --part xc7a75tfgg484-2 --ip-name blk_mem_gen --module-name rom_12x256 --config scratch\rom_config.json --defaults scratch\blk_mem_defaults.json --out scratch\rom_validate.json
```

6. Promote the validated config:

```powershell
python vivado_ip_mcp.py vivado-ip-recipe-promote --ip-name blk_mem_gen --recipe-name rom_12x256 --module-name rom_12x256 --config scratch\rom_config.json
```

## Known IP

Render recipe Tcl directly:

```powershell
python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name blk_mem_gen --recipe-name rom_12x256
```

The rendered Tcl contains only:

- `create_ip`
- `set_property -dict [list CONFIG.* ...]`
- `generate_target all`

This keeps the Agent from guessing `CONFIG.*` keys from memory.

## Validated DSP Examples

The following recipes were validated on Vivado 2023.2 with `xc7a75tfgg484-2`.
They are version-bound IP recipes, not board-bound recipes.

| IP | Recipe | Meaning |
|---|---|---|
| `xfft 9.1` | `fixed_1024_stream_16bit_natural_order` | 1024-point fixed-point streaming FFT, 16-bit input, natural output order |
| `fir_compiler 7.2` | `hilbert_23tap_16bit_static` | Static 23-tap Hilbert FIR branch using vector coefficients |

Render them with:

```powershell
python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name xfft --recipe-name fixed_1024_stream_16bit_natural_order
python vivado_ip_mcp.py vivado-ip-recipe-render --ip-name fir_compiler --recipe-name hilbert_23tap_16bit_static
```

The Hilbert case is represented by FIR Compiler, not a standalone Vivado IP:

```tcl
CONFIG.Filter_Type {Hilbert}
```

In the validated Hilbert branch, Vivado derives `CONFIG.Output_Width=25`.
Do not force `Output_Width` unless the selected rounding/precision branch makes
that field editable; capture the final property after validation.
