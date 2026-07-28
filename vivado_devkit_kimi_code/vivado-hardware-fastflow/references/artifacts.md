# Artifacts

Prefer project-local artifacts under:

```text
hardware/fastflow/
  scripts/
  logs/
  reports/
  captures/
```

Generated Tcl scripts should be deterministic and route-specific:

```text
00_env_check.tcl
10_simulate.tcl
20_synth.tcl
30_impl.tcl
40_bitstream.tcl
50_program.tcl
60_capture_ila.tcl
```

Expected outputs:

- Simulation: `.wdb`, simulator log, optional generated scripts.
- Synthesis: utilization report, timing summary, optional synthesized checkpoint.
- Implementation: timing summary, utilization report, route status, optional checkpoint.
- Bitstream: `.bit`, optional `.ltx`.
- Programming: Hardware Manager log and selected device summary.
- ILA capture: `.ila`, `.csv`, or exported capture format from `write_hw_ila_data`.

Summaries should include only the most useful failure lines. Keep full logs as artifacts.
