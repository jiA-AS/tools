# ST7789 Status LCD Route

## Purpose

Integrate the validated GPIOA ST7789 transport into an HX7A75A application as a live status panel without duplicating application state.

## Workspace

`E:/CODE_storage/FPGA/HX7A75/Testing/wireless_channel_sim`

## Source Contract

- `assets/st7789/st7789_spi_lcd.v`: portable starting asset for the validated transport and live parameter panel.
- `src/st7789_spi_lcd.v`: ST7789 initialization, software-SPI byte transport, RGB565 full-frame renderer, and parameter panel.
- `sim/tb_st7789_spi_lcd.v`: checks the first initialization transfers and default/boundary text formatting.
- `constraints/hx7a75_dual_max5885.xdc`: adds the six GPIOA pins without consuming GPIOB DAC pins.
- The application owns `selected_field`, mode, carrier, amplitude, depth, delay, attenuation, and phase. Feed those signals directly to the LCD module.

At 50 MHz with `SPI_HALF_CYCLES=2`, SCL is 12.5 MHz. Keep `FRAME_GAP_MS` explicit; the current application uses 40 ms.

## Validation Sequence

```powershell
python host/check_pin_mapping.py
& 'E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat' -mode batch -notrace -source scripts/create_project.tcl
& 'E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat' -mode batch -notrace -source scripts/run_simulations.tcl
& 'E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat' -mode batch -notrace -source scripts/build_bitstream.tcl
& 'E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat' -mode batch -notrace -source hardware/fastflow/scripts/program_sram.tcl
```

Use Hardware Manager only after implementation and DRC review. Program SRAM, not flash. Visual validation must confirm initialization, all seven rows, selected-row movement under KEY1, and value changes under KEY2.

## Current Evidence

- GPIOA six-pin audit: pass.
- `tb_st7789_spi_lcd`: initialization stream and status formatting pass.
- Vivado 2023.2 implementation: 3959 routable nets fully routed; DRC has 0 errors and 0 critical warnings.
- LCD 50 MHz domain WNS: +5.415 ns. The existing 200 MHz DSP path remains the global setup limiter at -1.222 ns.
- SRAM programming and MMCM lock: pass.
- Physical default status page: pass by user observation.
- VIO `NEXT` then `INC`: field 1, carrier 30 MHz, and event count 2 read back successfully; explicit visual confirmation of that refresh remains pending.
