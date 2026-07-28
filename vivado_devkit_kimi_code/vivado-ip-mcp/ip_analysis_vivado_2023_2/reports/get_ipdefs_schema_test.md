# get_ipdefs Schema Test

## Question

`report_property -all [get_ipdefs xilinx.com:ip:<ip>:<version>]` 能否在不实例化 IP 的情况下直接得到所有 `CONFIG.*` 参数、默认值、枚举和范围？

## Script

```text
ip_analysis_vivado_2023_2/scripts/test_get_ipdefs_schema.tcl
```

## Test Details

测试对象：

- `xilinx.com:ip:c_addsub:12.0`
- `xilinx.com:ip:clk_wiz:6.0`

第一次在无 project 上下文运行：

```tcl
report_property -all [get_ipdefs xilinx.com:ip:c_addsub:12.0]
```

Vivado 2023.2 返回：

```text
ERROR: [Common 17-53] User Exception: No open project. Please create or open a project before executing this command.
```

因此，`get_ipdefs` 不需要 IP 实例，但仍需要 open/create project 上下文。

第二次创建轻量 project 后运行成功：

```text
IPDEF_PROBE_OK xilinx.com:ip:c_addsub:12.0
IPDEF_PROBE_OK xilinx.com:ip:clk_wiz:6.0
```

## Output Observed

`get_ipdefs` 的 `report_property -all` 主要输出 IP definition 元信息，例如：

```text
DISPLAY_NAME     Clocking Wizard
MODEL_NAME       clk_wiz_v6_0
NAME             clk_wiz
PRODUCT_GUIDE    http://www.xilinx.com/cgi-bin/docs/ipdoc?c=clk_wiz;v=v6_0;d=pg065-clk-wiz.pdf
SUPPORTED_PARTS  ...
VLNV             xilinx.com:ip:clk_wiz:6.0
XML_FILE_NAME    e:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip/xilinx/clk_wiz_v6_0/component.xml
```

没有看到：

```text
CONFIG.PRIM_IN_FREQ
CONFIG.CLKOUT1_REQUESTED_OUT_FREQ
CONFIG.A_Width
CONFIG.Add_Mode
```

## Conclusion

Gemini 的大方向是对的：

```text
Offline Schema + One-Shot set_property -dict
```

但 `get_ipdefs` 在本机 Vivado 2023.2 中不是“直接获取全部 CONFIG 参数”的终极接口。

实测结论：

| 方法 | 是否需要 project | 是否需要 IP 实例 | 是否能看到 CONFIG.* |
|---|---:|---:|---:|
| `get_ipdefs + report_property` | 是 | 否 | 否 |
| `component.xml` / IP-XACT 解析 | 否 | 否 | 是 |
| `create_ip + get_ips + report_property` | 是 | 是 | 是 |
| `create_ip + get_ips + list_property/get_property` | 是 | 是 | 是 |

因此正确架构应改为：

```text
L0: get_ipdefs
  用来发现 IP definition、VLNV、Product Guide、component.xml 路径、支持器件。

L1: component.xml / xgui 离线解析
  用来构建 CONFIG 参数、默认值、choiceRef 枚举、范围、GUI 文本。

L2: create_ip + report_property [get_ips]
  用来确认 Vivado 当前版本/当前 part 下实际可接受的 CONFIG 字典。

L3: set_property -dict 一次性注入
  用来配置并 generate_target all。

L4: write_ip_tcl / known-good template
  用于极复杂 IP 或人工已配置过的复杂基准。
```

## Action

后续 MCP/Agent 不应依赖 `get_ipdefs` 提供 `CONFIG.*` 全字典。

`get_ipdefs` 应作为 IP catalog index 工具，而不是参数 schema 工具。
