---
name: hx7a75a-artix7-toolchain
description: Vivado 2023.2 toolchain skill for HX7A75A Artix-7 projects. Use when Codex needs to create, inspect, build, synthesize, implement, generate bitstreams, manage constraints, integrate the GPIOA ST7789 LCD route, migrate older HX7A75 demo projects, or maintain project-generation scripts for the HX7A75A board.
---

# HX7A75A Vivado 2023.2 Toolchain

Use this skill for Vivado project mechanics after `$hx7a75a-artix7` has identified the board facts and pin evidence.

## Load Order

1. Read `references/00-local/vivado-2023-2.md` to locate Vivado and confirm version assumptions.
2. Read `references/01-project/project-policy.md` before creating or reorganizing a project.
3. Read `references/01-project/ip-declaration-flow.md` before using any Vivado IP.
4. Read `references/01-project/parallel-development-policy.md` before using subagents or multiple routes.
5. Read the relevant file under `references/02-routes/` for the current route: `led-min.md`, `key-switch-led.md`, `seg7-scan.md`, `st7789-status-lcd.md`, or `ddr3-mig-probe.md`.

## Hard Rules

- Use Vivado 2023.2 for newly created HX7A75A projects.
- Use project mode for student/contest projects unless a route explicitly says otherwise.
- Keep source RTL, XDC, and Tcl under versionable folders; never treat `.runs`, `.cache`, `.sim`, `.hw`, or `ip_user_files` as source.
- Create projects and assign constraints by script so the route can be reproduced.
- Do not declare IP from memory. Use the `vivado-ip` MCP to find local IP definitions, probe defaults, validate CONFIG values, and render/promote recipes.
- For DDR3/MIG, preserve the board-level MIG evidence first; validate any regenerated MIG under Vivado 2023.2 before promoting it.
- Parallelize route development only for source, constraints, scripts, reports, synthesis, and implementation. Hardware programming is serial and owned by the main agent.

## Current Test Workspace

- Root: `E:/CODE_storage/FPGA/HX7A75/Testing`
- Minimal LED project: `E:/CODE_storage/FPGA/HX7A75/Testing/led_min`
- Key/switch LED project: `E:/CODE_storage/FPGA/HX7A75/Testing/key_switch_led`
- Seven-segment scan project: `E:/CODE_storage/FPGA/HX7A75/Testing/seg7_scan`
- ST7789 status-panel integration: `E:/CODE_storage/FPGA/HX7A75/Testing/wireless_channel_sim`
- DDR3/MIG hardware probe: `E:/CODE_storage/FPGA/HX7A75/Testing/ddr3_mig_probe`
- Vivado candidate: `E:/NoSpaceProgram/Xilinx/Vivado/2023.2/bin/vivado.bat`
