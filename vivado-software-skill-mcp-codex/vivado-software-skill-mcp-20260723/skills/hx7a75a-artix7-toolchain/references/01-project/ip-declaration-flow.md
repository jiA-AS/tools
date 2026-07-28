# IP Declaration Flow

Use this flow whenever a HX7A75A task mentions IP Catalog, `.xci`, Clocking Wizard, FIFO, Block Memory, ILA, VIO, DDS, MIG, or any other Vivado IP.

1. Identify Vivado path, part, IP keyword, module name, and intended behavior.
2. Use the `vivado-ip` MCP to find the installed IP definition under Vivado 2023.2.
3. Probe actual CONFIG defaults for the part.
4. Write a draft recipe containing only non-default CONFIG values, expected ports, and why each value exists.
5. Validate the draft in a temporary project with `generate_target all`.
6. Promote the recipe only after validation succeeds.
7. Consume the recipe from project Tcl with `create_ip`, `set_property -dict`, and `generate_target`.

Rules:

- Do not guess `CONFIG.*` names.
- Do not hand-edit `.xci`.
- Do not copy old `ip_user_files` or `.runs` output as the source of truth.
- For MIG, preserve `mig_a.prj` and board-level pin/timing evidence before attempting a Vivado 2023.2 regeneration.
- Treat old MIG `.xci`, generated HDL, `.runs`, and `ip_user_files` as migration evidence only. Regenerate under Vivado 2023.2 from an audited recipe.
- The HX7A75A DDR3 evidence route uses `mig_7series` 4.2, `MT41J128M16XX-125`, 16-bit data width, active-low reset, and 200 MHz MIG input clock evidence. Validate these values with `vivado-ip` MCP before promotion.
