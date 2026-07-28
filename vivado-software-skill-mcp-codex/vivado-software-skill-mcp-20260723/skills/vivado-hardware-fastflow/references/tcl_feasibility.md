# Vivado Tcl Feasibility

Use official AMD/Vivado Tcl commands for each route.

| Route | Tcl basis | Status |
| --- | --- | --- |
| Batch invocation | `vivado -mode batch -source <file.tcl>` | Feasible |
| Inspect project | `open_project`, `get_property`, object queries | Feasible |
| Simulation | `launch_simulation` | Feasible |
| Synthesis | `launch_runs synth_1`, `wait_on_run` | Feasible |
| Implementation | `launch_runs impl_1`, `wait_on_run` | Feasible |
| Bitstream | `launch_runs impl_1 -to_step write_bitstream`, `write_bitstream` | Feasible |
| Board programming | `open_hw_manager`, `connect_hw_server`, `open_hw_target`, `program_hw_devices` | Feasible |
| ILA capture | `get_hw_ilas`, `run_hw_ila`, `wait_on_hw_ila`, `upload_hw_ila_data`, `write_hw_ila_data` | Feasible when debug core exists |
| Incremental implementation | `AUTO_INCREMENTAL_CHECKPOINT`, `INCREMENTAL_CHECKPOINT` | Feasible after compatible checkpoint exists |
| Memory update | `updatemem` flow | Reserved; requires memory map metadata |
| IP/BD automation | IP Integrator and IP Tcl commands | Reserved; version-sensitive |

Official references:

- AMD UG835 Vivado Tcl Command Reference Guide: https://docs.amd.com/r/en-US/ug835-vivado-tcl-commands
- AMD UG835 `launch_simulation`: https://docs.amd.com/r/2023.1-English/ug835-vivado-tcl-commands/launch_simulation
- AMD UG835 `launch_runs`: https://docs.amd.com/r/2022.1-English/ug835-vivado-tcl-commands/launch_runs
- AMD UG835 `run_hw_ila`: https://docs.amd.com/r/2020.2-English/ug835-vivado-tcl-commands/run_hw_ila
- AMD UG908 ILA Tcl descriptions: https://docs.amd.com/r/2021.1-English/ug908-vivado-programming-debugging/Description-of-hw_ila-Tcl-Commands
- AMD Vivado Quick Reference: https://docs.amd.com/api/khub/documents/aNBqzHrLSGHsSXaindgD5Q/content
- AMD UG912 `AUTO_INCREMENTAL_CHECKPOINT`: https://docs.amd.com/r/2023.1-English/ug912-vivado-properties/AUTO_INCREMENTAL_CHECKPOINT
- AMD UG986 incremental implementation tutorial: https://docs.amd.com/r/2024.1-English/ug986-vivado-tutorial-implementation/Step-3-Turning-on-Incremental-Implementation
