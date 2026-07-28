# Minimal LED Route

## Purpose

Create a smallest HX7A75A Vivado 2023.2 route proving that the board part, 50 MHz clock, KEY1 reset, and four independent LED constraints are valid.

## Workspace

`E:/CODE_storage/FPGA/HX7A75/Testing/led_min`

## Inputs

- `src/hx7a75a_led_min.v`
- `constraints/hx7a75a_led_min.xdc`
- `scripts/create_project.tcl`

## Expected Behavior

- KEY1 (`key1_n`) is active-low reset.
- Four LEDs toggle together at 1 Hz visible rate from the 50 MHz board clock.

## Pins

- `sys_clk`: `Y18`
- `key1_n`: `E3`
- `led[0]`: `AA6`
- `led[1]`: `V7`
- `led[2]`: `W7`
- `led[3]`: `AB7`

## Validation

- Vivado version: 2023.2.
- Synthesis: complete.
- Implementation and bitstream: complete.
- Bitstream: `E:/CODE_storage/FPGA/HX7A75/Testing/led_min/reports/hx7a75a_led_min.bit`.
- Implemented timing: all user-specified timing constraints met; `sys_clk` WNS 17.064 ns, TNS 0.000 ns.
- Board programming: `program_hw_devices` completed on target `localhost:3121/xilinx_tcf/Xilinx/1234-tulA`, device `xc7a75t_0`.
- Board observation: user confirmed LEDs lit after programming.
