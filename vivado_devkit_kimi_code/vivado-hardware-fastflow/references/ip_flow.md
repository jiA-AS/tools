# IP Flow

This branch handles Vivado IP after design intent exists. It does not design the surrounding RTL. Treat every recipe as a checked engineering note, not an eternal fact.

## Rule

Do not assume IP parameters from memory. Use one of these sources:

1. Existing validated recipe in `ip_recipes/`.
2. Local installed Vivado IP metadata: `data/ip/xilinx/<ip>/<version>/xgui/*.tcl` and `component.xml`.
3. A temporary Vivado IP Catalog probe with `create_ip`, `list_property`, and `get_property CONFIG.*`.
4. Existing `.xci` from a known-good project, as an audit reference only unless the user explicitly permits reuse.
5. Official AMD docs for semantic explanation and Tcl command legality.

The local installed metadata is the primary GUI-to-Tcl map because it matches the Vivado version on the machine. Official product guides may explain what an option does, but they often do not list every generated `CONFIG.*` key for every IP release.

## Known IP Route

Use when an existing recipe matches the requested IP and configuration class.

```text
read recipe -> render create_ip Tcl -> run Vivado validation -> generate target -> report instance template
```

The recipe must state the tested Vivado version, VLNV or wildcard VLNV, exposed intent fields, `CONFIG.*` mapping, validation command, and expected generated files.

Recipe status values:

- `validated`: Vivado accepted `create_ip`, `set_property -dict`, and `generate_target all`; generated ports/files were audited.
- `candidate`: useful draft or template, but not yet proven for the current Vivado/part/config branch.
- `broken`: known to fail or produce a wrong interface; preserve the failure note so the same mistake is not repeated.

Use `validated` recipes directly only when the requested intent is inside the recipe contract. Re-validate `candidate` recipes before project use. Never render `broken` recipes into a project without first fixing and re-promoting them.

## Validated Recipes

Current locally promoted recipes:

- `blk_mem_gen.single_port_rom`: native single-port ROM baseline.
- `clk_wiz.lab1_dual_output_50m_100m_180`: 50 MHz input, 50 MHz logic output, 100 MHz 180-degree DAC output.
- `dds_compiler.lab1_programmable_sine_12bit`: 50 MHz programmable sine DDS, 26-bit phase word, 12-bit sine output, no phase output.
- `selectio_wiz.dac5662_ddr_clock_forward`: 12-bit DDR output for DAC5662-style single-bus interface with forwarded clock.
- `ila.native_2probe_12bit_1024`: native ILA with two 12-bit probes and 1024 sample depth.

Use these only when the requested intent matches the recipe contract; otherwise follow the unknown-IP route and promote a new recipe after local validation.

## Unknown IP Route

Use when the IP has never been used or no matching recipe exists.

```text
locate xgui/component.xml -> get_ipdefs -> create temporary IP -> snapshot defaults -> set intended CONFIG.* -> snapshot final CONFIG.* -> generate target -> port/XCI audit -> draft recipe -> validate -> promote
```

Never promote an unknown-IP recipe before `create_ip`, `set_property`, and `generate_target` have succeeded locally.

## GUI-to-Tcl Mapping Route

Use this route before writing the first Tcl declaration for an unfamiliar IP.

1. Locate the installed IP directory:

   ```text
   <Vivado>/data/ip/xilinx/<ip_name>_<major_minor>/
   ```

2. Read `xgui/*.tcl` for GUI parameter names, display labels, tooltips, and enablement callbacks. The Tcl key used by automation is normally the `-name <PARAM>` passed to `ipgui::add_param`, then addressed as `CONFIG.<PARAM>` on the IP object.
3. Read `component.xml` for canonical parameters, defaults, bus interfaces, file sets, and sometimes generated port semantics.
4. Create a temporary IP in Vivado and dump all properties. Treat this dump as the final source of truth for parameter spelling accepted by the installed version.
5. If the design handoff already contains GUI-derived IP intent, map each explicit field to one `CONFIG.*` key and write down unmapped fields explicitly.
6. If a known-good `.xci` exists, compare it only as a check. Do not copy it when the task requires hand-filled IP parameters.

Useful local searches:

```powershell
rg "ipgui::add_param.*-name <PARAM_OR_KEYWORD>" "<Vivado>\data\ip\xilinx\<ip_dir>\xgui"
rg "<PARAM_OR_KEYWORD>" "<Vivado>\data\ip\xilinx\<ip_dir>\component.xml"
```

Useful Vivado Tcl:

```tcl
create_project -in_memory -part <part>
create_ip -vlnv xilinx.com:ip:<ip_name>:* -module_name probe_<ip_name>
set ip_obj [get_ips probe_<ip_name>]
foreach prop [lsort [list_property $ip_obj]] {
  if {[string match CONFIG.* $prop]} {
    puts "$prop=[get_property $prop $ip_obj]"
  }
}
```

## Default Audit Gate

Every unfamiliar IP must pass a default audit before it is used in a project.

1. Snapshot bare defaults immediately after `create_ip`.
2. Apply only the intended `CONFIG.*` overrides.
3. Snapshot final `CONFIG.*` values after `set_property`.
4. Classify every important default as one of:
   - `intentional`: explicitly set because the design depends on it.
   - `accepted`: left at default and documented as harmless.
   - `irrelevant`: disabled by another option or not exposed in generated ports.
   - `hazard`: must be overridden or the generated RTL interface changes.
5. Run `generate_target all`.
6. Inspect generated stubs/templates and confirm the expected ports and only the expected ports exist.
7. Inspect the generated `.xci` for `value_src="user"` on must-set options when Vivado records it.
8. Treat synthesis warnings about width, constant pins, black boxes, missing generated files, or surprise ports as failures until explained.

Example hazards from the Lab1 project:

- `dds_compiler`: `CONFIG.Has_Phase_Out` had to be set to `false`; leaving the default enabled generated unexpected `m_axis_phase_*` ports.
- `clk_wiz`: output port keys are `CONFIG.CLK_OUT1_PORT` and `CONFIG.CLK_OUT2_PORT` in Vivado 2023.2; `CLKOUT1_PORT` is not accepted.
- `selectio_wiz`: `CONFIG_CLK_FWD` only matters when `CLK_FWD` is enabled. Disabled or internally gated GUI fields may remain at defaults without affecting generated ports.

## Local Catalog Commands

```tcl
create_project -in_memory -part <part>
get_ipdefs -all
get_ipdefs -all -filter "NAME == <ip_name>"
create_ip -vlnv xilinx.com:ip:<ip_name>:* -module_name <module_name>
list_property [get_ips <module_name>]
get_property CONFIG.<param> [get_ips <module_name>]
set_property -dict [list CONFIG.<param> {value}] [get_ips <module_name>]
generate_target all [get_ips <module_name>]
```

Use wildcard VLNV for new recipes unless the project explicitly requires a version pin. `get_ipdefs -all` may list historical versions that cannot be created directly.

## Promotion Criteria

Promote a recipe when:

- The Tcl creates the IP on the target Vivado version.
- The intended `CONFIG.*` values are visible after `set_property`.
- The default audit has no unresolved hazards.
- `generate_target all` succeeds.
- Generated stubs/templates expose the expected interface and no surprise interface.
- The `.xci` file is created.
- The recipe includes limits and known pitfalls.

## Notes And Correction Flywheel

For every unfamiliar IP, write notes while validating:

- which GUI intent mapped to which `CONFIG.*` key;
- which defaults were accepted and why;
- which defaults were hazards;
- which branch-disabled fields Vivado ignored or derived;
- which ports appeared or disappeared;
- which warnings were harmless and which were blockers.

When later evidence shows a recipe was wrong, do not silently patch from memory. Downgrade the old note to `broken` or `candidate`, add the failure evidence, run the unknown-IP route again, then promote a corrected recipe version.

Do not commit bulk generated IP outputs. Commit only recipes, renderer changes, route Tcl, and deliberate `.xci` project sources.
