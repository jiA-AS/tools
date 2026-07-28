# Vivado IP Tcl 字典优先提示词

本文件替代“模拟 GUI 点开”的旧说法。后续 Agent 不应模拟 Vivado GUI 操作，而应使用 Tcl 和本机 IP metadata 对 Vivado IP 进行降维处理。

## 核心原则

Vivado IP 配置的底层标准形式是：

```tcl
create_ip -name <ip_name> -vendor xilinx.com -library ip -version <version> -module_name <module_name>

set_property -dict [list \
  CONFIG.<param_a> {value_a} \
  CONFIG.<param_b> {value_b} \
] [get_ips <module_name>]
```

Block Design 内 IP 则使用：

```tcl
set_property -dict [list CONFIG.<param> {value}] [get_bd_cells <cell_name>]
```

因此 Agent 的任务不是点击 GUI，而是：

1. 创建临时 IP。
2. 用 Tcl 抽取参数字典。
3. 用本机 metadata / docs 解释参数语义。
4. 生成单条 `set_property -dict [list ...]` 配置。
5. `generate_target all` 验证。
6. 把可复用分支沉淀为 cache。

## 必须先执行的 Tcl 探测

对陌生 IP，先执行：

```tcl
create_ip -name <ip_name> -vendor xilinx.com -library ip -version <version> -module_name <module_name>
report_property -all [get_ips <module_name>]
```

或机器可读方式：

```tcl
foreach prop [lsort [list_property [get_ips <module_name>]]] {
  if {[string match CONFIG.* $prop]} {
    puts "$prop\t[get_property $prop [get_ips <module_name>]"
  }
}
```

这一步回答：

```text
这个 IP 当前默认配置下有哪些 CONFIG 参数？
```

## 资料优先级

0. Tcl `get_ipdefs`
   - 用来发现 IP definition、VLNV、Product Guide、`component.xml` 路径、支持器件。
   - 实测不能直接提供 `CONFIG.*` 参数字典。
1. Tcl `report_property -all [get_ips ...]`
   - 当前 Vivado 真实可接受的属性名和值。
2. Tcl `list_property` + `get_property`
   - 机器可读参数字典。
3. 本机 `component.xml`
   - 默认值、choiceRef、枚举、范围、resolve 类型、generated/user 区分。
4. 本机 `xgui/*.tcl`
   - GUI display name、tooltip、显示逻辑。
5. 官方 docs
   - 解释参数语义、单位、架构限制。
6. known-good `.xci`
   - 只能由主 Agent 做回归对照，子智能体禁止读取。

## 新的“点开”定义

“点开”不是 GUI 点击，而是打开一个 Tcl/metadata 分支：

```text
参数字典全集
  -> selector 参数
  -> 目标分支相关参数
  -> 端口影响参数
  -> generated/derived 参数
  -> set_property 字典
  -> validate/generate_target
```

例如 `clk_wiz` 的 `clocking.two_outputs` 分支：

- 先通过 `report_property` 拿到所有 `CONFIG.*`。
- 再选出分支相关键：
  - `CONFIG.PRIM_IN_FREQ`
  - `CONFIG.PRIM_IN_TIMEPERIOD`
  - `CONFIG.CLKOUT1_USED`
  - `CONFIG.CLKOUT2_USED`
  - `CONFIG.NUM_OUT_CLKS`
  - `CONFIG.CLKOUT1_REQUESTED_OUT_FREQ`
  - `CONFIG.CLKOUT2_REQUESTED_OUT_FREQ`
  - `CONFIG.CLK_OUT1_PORT`
  - `CONFIG.CLK_OUT2_PORT`
  - `CONFIG.USE_RESET`
  - `CONFIG.USE_LOCKED`
- 最后一次性 `set_property -dict [list ...]`。

## 子智能体输出要求

每轮输出仍然回答两个问题：

1. 这个分支有哪些配置参数？
2. 这个分支怎么声明 + 配置？

但必须用 Tcl 字典语言回答：

```json
{
  "discovery_method": [
    "create_ip",
    "report_property -all",
    "list_property/get_property",
    "component.xml choices/ranges",
    "docs semantic check"
  ],
  "config_dictionary": {
    "CONFIG.PRIM_IN_FREQ": {
      "default": "100.000",
      "chosen": "50.0",
      "source": ["report_property", "component.xml"],
      "role": "branch_parameter"
    }
  },
  "set_property_dict": [
    ["CONFIG.PRIM_IN_FREQ", "50.0"],
    ["CONFIG.CLKOUT1_USED", "true"]
  ],
  "tcl": "set_property -dict [list ...] [get_ips <module_name>]"
}
```

## 禁止事项

- 禁止模拟 GUI 点击。
- 禁止说“需要逐步设置才会加载下一个参数”，除非 Tcl 实测证明。
- 禁止先凭 docs 猜参数名。
- 禁止把 `report_property` 中不存在的键写进 Tcl。
- 禁止把 generated/derived 参数当成默认必须手写项。
- 禁止把未验证静态模板称为 recipe。

## 实测结论

当前已实测：

- `c_addsub 12.0` 可以通过单条 `set_property -dict` 一次性配置并 `generate_target all`。
- `clk_wiz 6.0` 可以通过单条 `set_property -dict` 一次性配置两个输出时钟并 `generate_target all`。
- `report_property -all [get_ips ...]` 能列出 `CONFIG.*` 参数字典。
- `report_property -all [get_ipdefs ...]` 只能列出 IP definition 元信息，不能替代 `component.xml` 或 `get_ips` 参数字典。

所以后续默认假设：

```text
没有 GUI 渐进式设置问题。
只有参数名、参数语义、依赖关系和 validate 问题。
```
