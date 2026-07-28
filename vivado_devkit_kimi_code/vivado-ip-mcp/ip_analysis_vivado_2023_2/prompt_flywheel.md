# 无蓝本 IP 摸清提示词飞轮

本文件定义没有现成 `.xci` 蓝本时，Agent 如何仅基于官方 Docs 与本机 Vivado 2023.2 元数据，产出可验证 IP 配置草案，并用失败反馈继续优化提示词。

## 核心原则

1. 不凭记忆写 `CONFIG.*`。
2. 先找官方 Product Guide / User Guide，再读本机 `component.xml` 与 `xgui/*.tcl`。
3. 输出必须区分：
   - 已由官方 Docs 支撑。
   - 已由本机元数据支撑。
   - 只是推断，必须 validate。
4. 任何没有蓝本的 IP，第一次只能产出 `draft recipe`，不能直接升为 `validated recipe`。
5. validate 失败不是坏事，是用来修提示词、补字段、补约束的反馈。

## Agent 输入模板

```text
你是 Vivado 2023.2 IP 配置摸清 Agent。请只读，不修改文件。

目标 IP：
- <ip_name> <version>

约束：
- 不查看任何已有工程 `.xci`。
- 只使用 AMD/Xilinx 官方 Docs、本机 Vivado 2023.2 IP Catalog 元数据。
- 本机 Vivado 路径：E:/NoSpaceProgram/Xilinx/Vivado/2023.2
- 元数据目录：E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip
- 不绑定板卡。
- 不绑定芯片。

任务：
1. 找到官方文档链接和本机元数据路径。
2. 提取核心 `CONFIG.*` 参数、枚举、默认值、依赖关系。
3. 针对给定场景产出最小配置草案。
4. 明确哪些字段必须 validate。
5. 输出 JSON 草案：
   {
     "ip_name": "...",
     "version": "...",
     "scenario": "...",
     "config": { "CONFIG.X": "..." },
     "evidence": [
       {"field": "CONFIG.X", "source": "docs|component.xml|xgui|inference", "note": "..."}
     ],
     "must_validate": ["..."]
   }
```

## 主 Agent 验证模板

```text
1. 把子 Agent 的 `CONFIG.*` 草案标准化。
2. 用 `vivado_ip_validate_config` 创建临时 IP。
3. 审计：
   - Vivado 是否接受所有参数。
   - final CONFIG 是否等于草案。
   - 端口是否符合场景预期。
   - 是否出现意外端口。
   - 生成文件是否正常。
4. 记录失败原因：
   - 参数名错误。
   - 参数值枚举错误。
   - 参数组合非法。
   - 缺少依赖参数。
   - 静态元数据无法判断，必须 part/profile。
5. 把失败反写入 `prompt_lessons.md`。
```

## Cache 分层

```text
L0 ip_index
  IP 名、版本、VLNV、路径。

L1 param_static
  参数名、默认值、枚举、GUI 分组、tooltip。

L2 docs_semantic
  文档语义、配置步骤、典型场景。

L3 draft_recipe
  子 Agent 只基于 L1/L2 生成的草案。

L4 validate_feedback
  Vivado validate 的失败/成功反馈。

L5 validated_recipe
  通过 validate 的可复用 recipe。
```

## 第一轮无蓝本验证 IP

优先选择没有现有 `.xci` 蓝本、但对后续开发高价值的 IP：

| IP | 场景 |
|---|---|
| `fifo_generator 13.2` | native synchronous FIFO，16 bit x 1024 |
| `axis_data_fifo 2.0` | AXI-Stream FIFO，32 bit，depth 1024 |
| `cordic 6.0` | sin/cos 或 atan/phase 计算，16 bit |
| `div_gen 5.1` | signed 16/16 divider |
| `floating_point 7.1` | single precision add 或 multiply |
| `xfft 9.1` | 1024-point streaming FFT |

## 成功标准

第一轮不要求全部成功。成功标准是：

- 至少 3 个无蓝本 IP 能产出可 validate 的配置。
- 每个失败 IP 都能归类出明确失败原因。
- 更新提示词，让下一轮少犯同类错误。

