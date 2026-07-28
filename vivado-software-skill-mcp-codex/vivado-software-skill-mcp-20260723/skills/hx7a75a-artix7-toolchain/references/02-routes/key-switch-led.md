# Key/Switch LED Route

## Purpose

Validate KEY1..KEY4, SW1..SW4, and LED1..LED4 with a small pure-RTL Vivado 2023.2 route.

## Workspace

`E:/CODE_storage/FPGA/HX7A75/Testing/key_switch_led`

## Inputs

- `src/hx7a75a_key_switch_led.v`
- `constraints/hx7a75a_key_switch_led.xdc`
- `scripts/create_project.tcl`
- `scripts/build_bitstream.tcl`
- `hardware/fastflow/scripts/50_program.tcl`

## Expected Behavior

- With no key pressed, LEDs mirror SW1..SW4.
- Holding KEYi blinks LEDi at about 2 Hz.
- Keys are active low and synchronized into the 50 MHz clock domain.
- Debounce is intentionally not included because keys are used as visible level overrides.

## Validation

- Vivado version: 2023.2.
- Synthesis: complete.
- Implementation and bitstream: complete.
- Bitstream: `E:/CODE_storage/FPGA/HX7A75/Testing/key_switch_led/reports/hx7a75a_key_switch_led.bit`.
- Implemented timing is met: WNS 16.903 ns, TNS 0.000 ns.
- DRC violations: 0.
- Board programming: `program_hw_devices` completed on target `localhost:3121/xilinx_tcf/Xilinx/1234-tulA`, device `xc7a75t_0`.
- Board observation: user observed switches/buttons normal.
