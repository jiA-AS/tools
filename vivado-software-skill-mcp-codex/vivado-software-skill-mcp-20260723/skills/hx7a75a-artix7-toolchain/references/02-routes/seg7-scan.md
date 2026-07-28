# Seven-Segment Scan Route

## Purpose

Validate the HX7A75A eight-digit seven-segment pins and route-local polarity assumptions with a small Vivado 2023.2 route.

## Workspace

`E:/CODE_storage/FPGA/HX7A75/Testing/seg7_scan`

## Inputs

- `src/hx7a75a_seg7_scan.v`
- `constraints/hx7a75a_seg7_scan.xdc`
- `scripts/create_project.tcl`
- `scripts/build_bitstream.tcl`
- `hardware/fastflow/scripts/50_program.tcl`

## Expected Behavior

- KEY1 on `E3` is active-low reset.
- Holding KEY1 blanks all segment and digit-select outputs.
- After reset release, all eight digits scan at 1 ms per digit.
- The displayed hexadecimal phase advances every 0.5 s.
- Current route assumes active-low segment outputs and active-low digit selects.

## Validation

- Vivado version: 2023.2.
- Synthesis: complete.
- Implementation and bitstream: complete.
- Bitstream: `E:/CODE_storage/FPGA/HX7A75/Testing/seg7_scan/reports/hx7a75a_seg7_scan.bit`.
- Implemented timing is met: WNS 16.783 ns, TNS 0.000 ns.
- Board programming: `program_hw_devices` completed on target `localhost:3121/xilinx_tcf/Xilinx/1234-tulA`, device `xc7a75t_0`.
- Board observation: user observed display normal.
