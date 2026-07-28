# Vivado 2023.2 IP 核分析评估工程

本目录用于沉淀 Vivado 2023.2 自带 IP Catalog 的可机读知识库。它不绑定具体 FPGA 板卡或芯片，只绑定 Vivado 版本。

## 目标

- 建立 Vivado 2023.2 IP 核索引。
- 批量抽取 `component.xml` 和 `xgui/*.tcl` 中的 GUI/CONFIG 参数。
- 形成 Agent 可查询的本地 IP 参数库。
- 对常用 IP 进一步做 recipe 沉淀，避免每次重新查文档或重新探测。

## 边界

- 本工程不写业务 RTL。
- 本工程不创建板卡工程。
- 本工程不烧录硬件。
- 本工程不绑定 part/board。
- 当前优先分析 Xilinx 官方 IP，不优先处理 partners 目录里的第三方 IP。

## 数据来源

- Vivado 安装目录：`E:/NoSpaceProgram/Xilinx/Vivado/2023.2`
- IP Catalog 目录：`E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip`
- 静态源：
  - `component.xml`
  - `xgui/*.tcl`
- 动态源：
  - 后续必要时通过 Vivado Tcl 的 `get_ipdefs` / `create_ip` / `list_property` 补充。

## 输出规划

```text
ip_analysis_vivado_2023_2/
  README.md
  candidate_ip_list.md
  execution_plan.md
  cache/
    ip_index.json
    params_static.jsonl
    xgui_params.jsonl
    component_params.jsonl
    extraction_failures.jsonl
  reports/
    crawl_report.md
    coverage_report.md
```

## 版本绑定策略

所有条目必须记录：

- `vivado_version`: `2023.2`
- `vendor`
- `library`
- `ip_name`
- `version`
- `vlnv`
- `source_paths`

不记录默认板卡，不记录默认芯片。需要芯片相关验证时，另建 part profile，不污染版本级 IP 库。

