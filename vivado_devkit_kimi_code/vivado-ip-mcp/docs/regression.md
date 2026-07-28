# Local regression record

Last updated: 2026-05-21

## Confirmed in this workspace

CPU project:

`E:\CODE_storage\FPGA_Xilinx\CPU_Design_xc7a75tfgg484-2\CPU_Design_xc7a75tfgg484_2.xpr`

Vivado:

`E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat`

Observed CPU report summary:

- Part: `xc7a75tfgg484-2`
- Top: `cpu_board_top_hx7a75a`
- `synth_1`: complete
- `impl_1`: complete
- Bitstream: `build\cpu_board_top_hx7a75a.bit`
- LTX: `CPU_Design_xc7a75tfgg484_2.runs\impl_1\cpu_board_top_hx7a75a.ltx`
- WNS: `10.154 ns`
- LUT: `2128`
- FF: `2930`
- DSP: `1`
- BRAM: `4`
- DRC: `0 errors`, `6 warnings`

## Script

Run smoke tests without hardware:

```powershell
python scripts\local_regression.py
```

Run the controlled build too:

```powershell
python scripts\local_regression.py --include-build
```

Run SRAM programming and ILA capture only when the board is connected and the
current bitstream/LTX are intended for that board:

```powershell
python scripts\local_regression.py --include-hardware
```

The script writes a JSON summary under `scratch/`.

Current no-hardware smoke coverage also includes:

- Built-in recipe render.
- Recipe schema validation.
- Persistent image refusal.
- ILA CSV decode fixture.
