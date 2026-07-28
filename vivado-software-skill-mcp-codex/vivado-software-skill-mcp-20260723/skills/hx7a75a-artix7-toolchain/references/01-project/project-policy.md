# HX7A75A Project Policy

## Versionable Inputs

Keep these under source control or maintained project folders:

- `src/*.v`
- `constraints/*.xdc`
- `scripts/*.tcl`
- small route reports and hand-authored notes

## Generated Outputs

Do not treat these as source:

- `.Xil`
- `.cache`
- `.runs`
- `.sim`
- `.hw`
- `.ip_user_files`
- generated IP products
- old vendor `.xci` or generated MIG products copied from Vivado 2019.2 demo folders

## Project Creation

- Use Vivado 2023.2 batch Tcl.
- Use `create_project ... -part xc7a75tfgg484-2` for basic routes unless route evidence requires otherwise.
- Add only current-route source files and constraints.
- Set top explicitly.
- Run `update_compile_order`.
- Generate reports under the route `reports/` directory where possible.
- Keep Hardware Manager scripts under route-local `hardware/fastflow/scripts`; do not mix them into project creation or build scripts.
