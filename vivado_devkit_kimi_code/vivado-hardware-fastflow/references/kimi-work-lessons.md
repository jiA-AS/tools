# Kimi Work 硬件流程经验（2026-07-22 Kimi_test / 2026-07-23 Kimi_key_seg7 实测沉淀）

来源工程：`E:\CODE_storage\FPGA\Kimi\Kimi_test`（逻辑+mult_gen+VIO+ILA 全链路通过）、
`E:\CODE_storage\FPGA\Kimi\Kimi_key_seg7`（按键消抖+数码管扫描，板级实测通过）。

## Hardware Manager 探针可见性

- `program_hw_devices` 后必须执行 `refresh_hw_device -update_hw_probes true <dev>`，
  否则 `get_hw_probes` / `get_hw_probes -of_objects [get_hw_vios]` 返回空列表。
- 探针对象名是**网络名**（如 `vio_a`、`mult_p`、`logic_result`），
  不是 IP 端口名（`probe_out0`）；`$vio/probe_out0` 这类层次写法匹配不到对象。
  先 `get_hw_probes -of_objects <hw_vio|hw_ila>` 枚举真实名称再按名操作。

## VIO 运行时操作序列（已验证）

```tcl
set_property OUTPUT_VALUE <hex> [get_hw_probes vio_a]
commit_hw_vio [get_hw_probes vio_a]
after 300
refresh_hw_vio $vio
set product [get_property INPUT_VALUE [get_hw_probes mult_p]]
```

## ILA 抓包（DATA-only 探针）

- 全部 probe 设 `C_PROBE*_TYPE = 1`（DATA-only）时无法构成触发条件，
  用 `run_hw_ila -trigger_now <hw_ila>` 立即触发，再 `wait_on_hw_ila -timeout 10`、
  `upload_hw_ila_data`、`write_hw_ila_data -csv_file <path> [current_hw_ila_data]` 导出。
- 不要在同一脚本里对 `[current_hw_ila_data]` 再调 `read_hw_ila_data`（会报
  "File ...hw_ila_data_1.ila does not exist"）；CSV 已足够做离线比对。

## ILA 触发布防（Kimi_key_seg7 教训）

- 布防前必须先 `get_hw_probes -of_objects $ila` 枚举并打印全部探针，
  再按名匹配触发探针；**匹配为空必须中止报错**——不要继续 `run_hw_ila`，
  否则会在无有效触发条件下空等整个 wait 超时（Kimi_key_seg7 曾因此空等 120s）。
- 探针名在不同会话/refresh 后可能变化（如位拆分的 probe 会拆成独立 bit 探针
  `pulse2/pulse3/...`），不要硬编码上一会话的探针名。

## 构建环境

- 本机 vivado.bat 在 Git Bash/cmd/PowerShell 下静默失败，启动一律走
  vivado-ip MCP tcl_runner 的 wrapper 路径（详见 hx7a75a-artix7-toolchain 技能
  `references/00-local/vivado-2023-2.md` 的 Kimi Work 章节）。
- 综合/实现等长任务用分离进程 + `.done` 哨兵轮询，避免 shell 超时杀进程留下半拉子 run。
