# Project Discipline

Use this reference when creating, reorganizing, or debugging a Vivado project after design intent exists.

## Fresh Project Rule

Prefer a fresh native Vivado project over copying an old project shell.

Recommended layout:

```text
project/
  src/
  constraints/
  sim/
  ip/
  scripts/
  hardware/
  reports/
```

Copy only deliberate sources:

- RTL and headers: `.v`, `.sv`, `.vh`
- Constraints: `.xdc`
- IP declarations: `.xci`, `.coe`, recipe-rendered Tcl when intended
- Simulation sources and golden vectors when relevant

Do not migrate generated state:

- `.runs/`
- `.sim/`
- `.cache/`
- `.hw/`
- stale `.ltx`
- stale `.jou` / `.log`
- absolute-path project debris

Use short ASCII paths for Vivado debug-heavy projects. On Windows, a temporary `subst` path is acceptable for build/debug routes when long paths cause generated-file or debug-hub issues.

## Ownership Rule

Prefer source-owned RTL for simple, explainable logic:

- counters
- muxes
- small state machines
- simple register bridges
- simple CPU memory for teaching projects when IP is not required
- display scanning and button synchronization

Prefer managed IP when the primitive has meaningful tool-specific behavior:

- `clk_wiz`
- `ila`
- `vio`
- `dds_compiler`
- `fir_compiler`
- `xfft`
- `blk_mem_gen` when initialization, true dual-port behavior, or block RAM inference must be controlled
- large FIFOs or AXI infrastructure

If an IP is used only to avoid writing a trivial register or adder, reconsider. If an IP affects timing, clocking, memory initialization, AXI, debug, or DSP correctness, use a recipe and validate it.

## Debug Bring-Up

For ILA/VIO debug, prove the board and clocks are alive before probing business logic:

```text
clock/reset alive -> PLL locked -> domain alive counters -> synchronized inputs -> core state -> output mapping
```

Suggested first ILA probes:

- board clock counter bits
- reset after synchronizer
- clock wizard `locked`
- one alive counter per generated clock domain
- key/switch values after synchronization

Only after those are valid should the route move to CPU registers, DSP samples, AXI handshakes, display data, or ADC/DAC paths.

## Migration Checklist

When rebuilding from an older Vivado project:

1. List the old project's explicit sources and constraints.
2. Copy only the needed source files into the new layout.
3. Recreate IP through recipes or checked `.xci` files.
4. Regenerate IP targets in the new project.
5. Recreate ILA/VIO debug intentionally; do not trust old `.ltx`.
6. Run status, simulation if available, build, report parse, and only then program SRAM.

## Notes Flywheel

Every unusual finding should become a note:

- path-length workaround
- polarity mismatch
- ILA probe name mismatch
- IP branch-disabled parameter
- generated port surprise
- board display digit order

Every note should include how to check it again. If a later run disproves the note, update the note and keep the failed assumption as a pitfall.
