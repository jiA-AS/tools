# VIO online debug

VIO is Vivado's Virtual Input/Output debug IP. It exposes FPGA-internal control
and observation probes through JTAG.

## What VIO is good for

- Virtual reset/run/step controls.
- Selecting debug modes without physical switches.
- Poking algorithm parameters while observing ILA.
- Separating board button problems from RTL state-machine problems.

## What VIO is not

- It is not automatically present in a design.
- It is not a replacement for ILA waveform capture.
- It changes the debug build by adding IP and routing.

## MCP support

The MCP currently supports Hardware Manager side VIO operations:

- `vivado_vio_list_tool`
- `vivado_vio_read_tool`
- `vivado_vio_write_tool`
- `vivado_vio_pulse_tool`

These tools assume a bitstream with VIO already programmed. They do not insert
VIO IP into RTL or regenerate a project.

## Recommended CPU debug use

For a debug-only CPU build, candidate VIO outputs are:

- `cpu_reset`
- `run_enable`
- `single_step`
- `debug_select`

Candidate VIO inputs are:

- `pc`
- `ir`
- `acc`
- `display_hex`

Keep the student submission build free of debug-only VIO unless the assignment
allows it.
