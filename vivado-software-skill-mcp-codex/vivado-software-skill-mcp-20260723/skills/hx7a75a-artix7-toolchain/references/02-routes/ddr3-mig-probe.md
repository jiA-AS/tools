# DDR3/MIG Probe Route

## Purpose

Maintain the Vivado 2023.2 route for checking onboard DDR3 calibration and basic write/read behavior without dragging in HDMI, SD, camera, or AD/DA demos.

## Workspace

`E:/CODE_storage/FPGA/HX7A75/Testing/ddr3_mig_probe`

## Evidence Inputs

- `I:/.../HX7A75/HX7A75A` board manual.
- `I:/.../HX7A75/DEMO/30_ddr_hdmi/ddr_hdmi.srcs/sources_1/ip/mig_7series_0/mig_a.prj`.
- `I:/.../HX7A75/DEMO/30_ddr_hdmi/ddr.ucf`.
- `I:/.../HX7A75/DEMO/30_ddr_hdmi/ddr_hdmi.srcs/constrs_1/new/PIN.xdc`.
- `I:/.../HX7A75/DEMO/30_ddr_hdmi/ddr_hdmi.srcs/sources_1/new/ddr3_top.v`.

## Design Boundary

- Pure FPGA top with 50 MHz `sys_clk`, active-low reset, DDR3 pins, and an LED or probe for `init_calib_complete`.
- Declare MIG through `vivado-ip` MCP and local Vivado 2023.2 IP catalog.
- Generate a 200 MHz MIG input/reference clock route under Vivado 2023.2.
- Keep old 2019.2-generated `.xci`, HDL, `.runs`, `.cache`, and `ip_user_files` as evidence only.

## Validation

- `vivado-ip` MCP promoted `ila/ddr3_probe_2probe_32_128_1024`.
- `vivado-ip` MCP promoted `mig_7series/hx7a75a_mt41j128m16_x16_200m`.
- Vivado 2023.2 regenerated IP products cleanly from audited CONFIG values.
- Synthesis, implementation, bitstream, and LTX generation completed.
- Implemented timing is met: WNS 0.994 ns, TNS 0.000 ns.
- Hardware Manager programmed `xc7a75t_0` and found one ILA core.
- ILA capture decoded `init_calib_complete=1`, `pass_count=16`, `error_count=0`, `test_done=1`, `pass_sticky=1`, and `fail_sticky=0`.

## Known Migration Risks

- Old `30_ddr_hdmi` MIG evidence targets `xc7a75t-fgg484/-3`, while current basic-route default is `xc7a75tfgg484-2`.
- Do not inherit old HDMI/SD constraints or `CLOCK_DEDICATED_ROUTE FALSE` without a route-specific timing reason.
- Do not copy the old generated wrapper blindly; old `ddr3_top.v` should be treated as interface evidence, not maintained 2023.2 source.
