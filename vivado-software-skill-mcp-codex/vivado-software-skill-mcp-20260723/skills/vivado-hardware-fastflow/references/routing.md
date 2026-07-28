# Routing

Use the lightest route that satisfies the request.

| User intent | Route | Stop condition |
| --- | --- | --- |
| "check project", "what is configured" | `env_check` | Project opens and key properties are reported |
| "simulate", "waveform", "testbench" | `simulate` | Simulation launches or scripts are generated |
| "compile", "synthesis", "does it build" | `synth` | `synth_1` completes and reports are written |
| "timing", "place route", "implementation" | `impl` | `impl_1` completes and timing/utilization reports exist |
| "generate bit", "bitstream" | `bitstream` | `.bit` exists from implementation write_bitstream |
| "download", "program board", "上板", "烧录" | `program` | FPGA is programmed through Hardware Manager |
| "observe hardware", "ILA", "capture" | `capture_ila` | ILA data is uploaded and exported |

Do not skip directly to bitstream unless the user asks for board programming, final hardware artifacts, or implementation is already current.

If a route fails, do not silently fall back to simulation. Report the failing stage and the next lighter or heavier route that would make sense.

## Reserved Routes

Memory patching and incremental implementation are useful but conditional:

- Use memory patching only when a valid `.mmi`/`.mem`/`.bit` update path is identified.
- Use incremental implementation only when a previous compatible routed checkpoint exists.
- Treat IP or Block Design regeneration as reserved unless the handoff explicitly describes the IP workflow.
