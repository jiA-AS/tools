# Parallel Development Policy

## Allowed In Parallel

- Create separate route directories under `E:/CODE_storage/FPGA/HX7A75/Testing`.
- Edit route-local `src/`, `constraints/`, `scripts/`, and `reports/` files.
- Run Vivado project creation, synthesis, implementation, and bitstream generation for independent routes.
- Inspect local source package evidence.

## Serial Only

Only the main agent may run:

- Hardware Manager target/device discovery when a route is about to be programmed.
- `program_hw_devices`.
- Flash or configuration memory commands.
- Any operation that monopolizes or changes the board state.

## Required Route Layout

```text
Testing/<route>/
  src/
  constraints/
  scripts/
  reports/
  hardware/fastflow/
    scripts/
    logs/
    reports/
```

## Route Completion Gates

1. Hand-authored RTL/XDC/Tcl exist.
2. Vivado 2023.2 project creates from script.
3. Synthesis completes.
4. Implementation and bitstream complete if the route is intended for board validation.
5. Main agent serially programs the board.
6. Hardware observation or programming evidence is recorded.
7. Testing checklist and relevant skill route notes are updated.
