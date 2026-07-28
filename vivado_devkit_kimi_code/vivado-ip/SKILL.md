---
name: vivado-ip
description: Vivado 后编码自动化（IP 声明/审计、报告解析、比特流构建、SRAM 烧录、ILA 捕获、VIO 读写）。Use when the user asks about Vivado IP audit/config recipes, parsing Vivado reports (timing/utilization/DRC), building bitstreams, programming FPGA SRAM, capturing ILA, VIO control, or mentions vivado-ip / Vivado IP / ILA / VIO / 烧录比特流 / IP 配方 / FPGA 上板调试。Tools are provided by the registered MCP server "vivado-ip" as mcp__vivado-ip__<工具名>.
---

# vivado-ip — Vivado 后编码自动化路由

本技能对应已注册的 MCP 服务器 `vivado-ip`（FastMCP，stdio，30 个工具），
工具调用名形如 `mcp__vivado-ip__vivado_status_tool`。
它是**后编码自动化层**：检查、构建、烧录 SRAM、捕获 ILA、解析报告、管理 IP 声明。
它本身不是 Verilog 生成器。

## 默认路由

```text
status -> report_parse -> ip_probe/ip_validate -> build -> program_sram -> capture_ila
```

1. `vivado_status_tool`
2. `vivado_report_parse_tool`
3. IP 工具（仅在需要声明或审计 IP 时）
4. `vivado_build_bitstream_tool`
5. `vivado_program_sram_tool`
6. `vivado_hw_list_tool`（硬件状态不明时）
7. `vivado_ila_list_tool`（ILA core/probe 名称未知时）
8. `vivado_capture_ila_tool`

VIO 路由（仅当当前比特流含 VIO IP 时有用）：

1. `vivado_vio_list_tool`
2. `vivado_vio_read_tool`
3. `vivado_vio_write_tool` 或 `vivado_vio_pulse_tool`
4. `vivado_capture_ila_tool` 观察效果

不要给最终提交的学生作业构建加入 VIO（除非作业允许调试 IP）；优先做单独的 debug 构建。

## 早停条件

- 若 status 显示 `impl_1` 已完成且报告干净，除非用户要求全新比特流，否则不要重新构建。
- 若报告显示时序或 DRC 错误，**在烧录前停止**。
- 若不存在 `.ltx` 文件，**在 ILA 捕获前停止**，并说明缺少 probe。
- 若存在多个器件或多个 ILA core，先枚举并要求明确的选择器。
- 若用户把 `.mcs` 或其他持久化镜像传给 SRAM 烧录，**拒绝**。

## 安全策略（必须原样遵守，不得弱化）

### 文件系统

- 不直接删除文件。
- 如需清理，把文件移入 `Rubbish bin/` 并记录 manifest。
- 构建输出默认放在项目本地目录。
- `vivado_build_bitstream` 拒绝项目根目录之外的输出目录。

### Vivado 工程安全

- `vivado_status` 是只读的。
- `vivado_build_bitstream` 仅在 `reset_runs=true` 时才可复位 run。
- 没有任何工具会编辑 RTL 源文件。
- 没有任何工具会删除 Vivado run 目录。

### 硬件安全

- `vivado_program_sram` 只烧录易失性 SRAM。
- 默认拒绝持久化烧录格式：`.mcs`、`.bin`、`.prm`、`.pdi`、`.rbt`、`.svf`。
- 本 MCP 未实现 Flash 烧录。
- 未来的 flash 工具必须独立，并要求显式的高风险标志。

### Agent 行为

走最轻的合法路由：当现有 status 和报告已足够时不要构建；
比特流未经审阅时不要烧录；没有 LTX 文件时不要捕获 ILA。

## IP recipe 晋升流程

recipe 是"核对过的笔记"：必须记录证据、限制和陷阱，以便后续证据推翻时修正。
MCP 只负责 IP 声明机制，不负责实验室级设计决策；设计层必须给出预期 IP 功能和
可见配置意图，MCP 工具负责发现、验证、渲染、晋升精确的 Vivado 声明。

必需路由：

```text
vivado_ip_find
  -> vivado_ipdef_info
  -> vivado_ip_gui_params
  -> vivado_ip_probe_defaults
  -> vivado_ip_validate_config
  -> vivado_ip_recipe_promote
```

渲染出的 Tcl 只能包含：

```tcl
create_ip ...
set_property -dict [list CONFIG.<key> {value} ...] [get_ips <module>]
generate_target all [get_ips <module>]
```

不要模拟 GUI 标签页顺序。若 Vivado 接受一次性字典且 `generate_target all` 成功，
声明即有效。若 Vivado 派生或忽略了分支禁用的参数，把最终属性保留进 recipe，
下次不要再强制该 key。

recipe 状态值：

- `validated`：`create_ip`、`set_property -dict`、`generate_target all` 及接口审计全部通过。
- `candidate`：有用的模板或草稿，本 Vivado/器件/配置分支尚未验证。
- `broken`：已知的错误笔记，保留以防止重复犯错。

每个晋升的 recipe 应包含：GUI 意图到 `CONFIG.*` 的映射；已接受的默认值与危险默认值；
分支禁用/派生参数；预期端口与缺失端口；无害与阻断性告警；验证证据路径或命令；日后如何复查。

当后续证据与 recipe 矛盾时：把旧笔记降级为 `broken` 或 `candidate`，附上失败证据，
重跑未知 IP 路由，晋升修正版本。**不要凭记忆静默修补 `CONFIG.*`。**

## 环境变量约定

- `VIVADO_BIN`：Vivado bin 目录（mcp.json 中已设为
  `E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin`），服务器用它定位 `vivado.bat`。
- 各工具也接受显式的 `--vivado`（vivado.bat 路径）与 `--vivado-root`
  （Vivado 安装根，如 `E:\NoSpaceProgram\Xilinx\Vivado\2023.2`）参数覆盖。
- 参考器件型号：`xc7a75tfgg484-2`（recipe 绑定 Vivado 版本而非板卡）。

## 启动自检

修改服务器代码后需重启 MCP 会话。先用零风险工具验证路由连通：

```json
{ "tool": "vivado_report_parse_tool", "timing": "path/to/timing_summary.rpt" }
```

若启动 Vivado 的工具失败，检查返回的 `logs.diagnostics`、`logs.stdout_log`，
并用相同命令在 CLI 下重试。

## 参考文档

服务器代码目录：`C:\Users\27746\AppData\Roaming\kimi-desktop\daimon-share\daimon\mcp-servers\vivado-ip-mcp`

- `docs/tool_contracts.md` — 全部 30 个工具的参数契约
- `docs/agent_routing.md` — 完整路由指南
- `docs/safety.md` — 安全策略原文
- `docs/ip_recipe_flow.md` — recipe 流程原文与已验证示例
- `docs/vio.md` — VIO 细节
