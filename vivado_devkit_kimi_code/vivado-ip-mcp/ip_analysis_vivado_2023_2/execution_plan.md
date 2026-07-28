# IP 核分析执行计划

## Phase A：静态全量索引

目标：不启动 Vivado，直接解析本地 IP Catalog 文件。

输入：

- `E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip/xilinx/**/component.xml`
- `E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip/xilinx/**/xgui/*.tcl`

输出：

- `cache/ip_index.json`
- `cache/component_params.jsonl`
- `cache/xgui_params.jsonl`
- `cache/params_static.jsonl`
- `reports/crawl_report.md`

提取字段：

- IP 名称、版本、VLNV、目录。
- `CONFIG.*` 参数名。
- 默认值、可选枚举、数据类型、显示名、tooltip。
- GUI 页面/分组。
- 端口与 bus interface。

## Phase B：候选 IP 审核

目标：对 `candidate_ip_list.md` 中确认的 IP 做人工可读摘要。

输出：

- 每个 IP 一份摘要：用途、关键参数、关键端口、常用配置场景。
- 标注哪些字段来自 `component.xml`，哪些字段来自 `xgui Tcl`。

## Phase C：动态默认值探测

目标：只对确认清单中的 IP，通过 Vivado Tcl 创建临时 IP，读取真实默认 `CONFIG.*`。

注意：

- 不绑定板卡。
- 默认不绑定 part。
- 如 Vivado 强制要求 part，则使用多个 part profile 另存，不写进版本级库。

输出：

- `cache/defaults_vivado_2023_2.jsonl`
- `reports/default_probe_report.md`

## Phase D：Recipe 沉淀

目标：对常用工程配置做可复用 recipe。

Recipe 必须包含：

- 设计意图。
- 完整 CONFIG。
- 端口清单。
- 生成 Tcl。
- validate 结果。
- 来源：静态参数库、动态默认值、官方 PG/UG、实测结果。

## 并行策略

确认清单后，可以按 IP 类别并行：

- Agent 1：存储与 FIFO。
- Agent 2：时钟、复位、调试。
- Agent 3：DSP/数学。
- Agent 4：AXI/Stream 基础设施。
- Agent 5：通信/高速接口候选。

主 Agent 负责：

- 合并结果。
- 检查字段完整性。
- 去重和版本归一。
- 审核 recipe 是否过度绑定 part/board。
- 最终提交。

