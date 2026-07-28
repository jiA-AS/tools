# IP 核摸清目标校正

本文件覆盖 `prompt_flywheel.md` 中偏向“场景 recipe”的旧表述。当前核心目标不是先做某个 IP 的可用配置草案，也不是强行一次性展开整个 IP 的所有细节，而是让 Agent 可以像 Vivado GUI 一样逐层点开配置项，并把每次点开的信息沉淀成可复用索引。

这样后续 Agent 面对具体任务时，不需要重新扫完整 IP，也不需要靠记忆猜参数；它只需要点开当前需求相关的分支，就能拿到该分支下足够完整的参数、依赖、声明方式和验证注意事项。

因此，每个 IP 的摸清流程回答两个问题：

1. 这个 IP 核有哪些配置参数。
2. 这个 IP 核怎么声明和配置。

但这两个问题不是要求一次性完全展开，而是用“渐进式点开”的方式建立 cache。

## 0. 核心策略：渐进式点开

Vivado IP 的信息经常不是平铺的：

- 有些参数只有在某个 GUI 页签中才显示。
- 有些参数只有选择某个模式后才出现。
- 有些参数是隐藏参数、派生参数或 generated model 参数。
- 有些端口只有打开某个 feature 后才生成。
- 有些默认值会被 Vivado 根据其他参数重算。

所以 Agent 的行为应当模拟 GUI：

```text
先看 IP 总目录
  -> 点开参数分组
  -> 点开具体参数
  -> 点开参数枚举/范围
  -> 点开依赖项
  -> 点开端口影响
  -> 必要时 probe/validate
  -> 把本次点开的路径沉淀到 cache
```

这不是偷懒，而是为了后续能做到：

```text
具体需求来了
  -> 查已有 index
  -> 只点开相关分支
  -> 拿到该分支完整上下文
  -> 生成声明/配置
```

## 0.1 点开路径

每次探索一个 IP，不要求一次性读爆所有内容，但必须记录“点开路径”：

```json
{
  "ip_name": "fifo_generator",
  "version": "13.2",
  "opened_paths": [
    "top",
    "interface_type.Native",
    "implementation.Common_Clock_Block_RAM",
    "reset.Synchronous_Reset",
    "width_depth",
    "status_flags.basic"
  ],
  "unopened_paths": [
    "interface_type.AXI_STREAM",
    "ecc",
    "programmable_thresholds",
    "asymmetric_width",
    "fwft"
  ]
}
```

以后如果任务需要 ECC，就只点开 `ecc` 分支；如果任务需要 AXI-Stream，就只点开 `interface_type.AXI_STREAM` 分支。

## 0.2 Cache 不是完整数据库，而是可导航地图

cache 的第一目标不是立刻覆盖所有参数，而是建立可导航地图：

```text
ip_index
  这个 IP 在哪里，版本是多少，有哪些官方 docs / component.xml / xgui。

param_group_index
  这个 IP 大概有哪些参数组或 GUI 页面。

branch_cache
  某个已经点开的分支里有哪些参数、枚举、依赖、端口影响。

declaration_snippet
  针对某个已经点开的分支，Tcl 应该怎么写。

validation_feedback
  这个分支曾经 validate 出现过什么问题。
```

因此，未点开的分支不是错误，必须明确标记为 `not_opened_yet`，而不是假装不存在。

## 1. 配置参数清单

目标文件：

```text
cache/<vivado_version>/<ip_name>/<ip_version>/param_inventory.json
```

每次点开的分支必须包含：

- IP 名称、版本、VLNV、本机 catalog 路径。
- 当前分支内已经确认的 `CONFIG.*` 参数。
- 每个参数的默认值。
- 每个参数的合法取值、数值范围或数据类型。
- 参数来源：`component.xml`、`xgui/*.tcl`、Vivado probe、官方 docs。
- GUI display name、tooltip、分组信息，如果能抽到就记录。
- 参数是否隐藏、自动派生、只读、GUI-only、generated model 参数。
- 当前分支内已发现的参数依赖关系：哪些参数会控制其他参数是否出现、是否合法、是否改变端口。
- 静态文件无法确认的项，必须标记为 `needs_probe` 或 `needs_validate`。

这一步的产物不是“我需要哪些参数”，也不是“整个 IP 已全部摸清”，而是：

```text
当前点开的分支里到底能配置什么？还有哪些分支没点开？
```

## 2. 声明与配置方法

目标文件：

```text
cache/<vivado_version>/<ip_name>/<ip_version>/declaration_guide.md
```

每次点开的分支必须包含：

- `create_ip` 标准 Tcl 模板。
- `set_property -dict [list CONFIG.X ...] [get_ips ...]` 标准 Tcl 模板。
- 最小可声明模板。
- 参数分类：
  - 必须显式配置。
  - 建议显式配置。
  - 建议保持默认。
  - 禁止凭静态信息写死，必须 probe/validate。
- 当前分支相关的常见场景模板。
- 当前分支相关的端口生成规律：哪些配置会改变 port set。
- 典型坑：
  - 参数名大小写。
  - 枚举值写法。
  - bit/byte 单位。
  - reset 极性。
  - AXI optional sideband。
  - runtime configurable 参数。
  - derived/generated 参数。

这一步的产物回答的是：

```text
当前点开的分支应该怎么声明、怎么配置、哪些地方不能乱写？
```

## 3. 新飞轮顺序

```text
L0 ip_index
  -> 找 IP 名称、版本、VLNV、路径

L1 param_group_index
  -> 抽 component.xml + xgui/*.tcl 的顶层索引
  -> 知道有哪些可点开的配置分支

L2 branch_open
  -> 按需求点开某个参数分支
  -> 记录该分支的参数、枚举、依赖、端口影响

L3 branch_declaration_guide
  -> 为当前分支生成声明/配置方法

L4 scenario_draft
  -> 针对具体需求生成最小配置草案

L5 validate_feedback
  -> 用 Vivado validate 修正 L1/L2/L3

L6 validated_recipe
  -> 只有 validate 通过后才能沉淀为 recipe
```

## 4. 子智能体任务模板

```text
你是 Vivado 2023.2 IP 参数摸清 Agent。

目标 IP：
- <ip_name> <ip_version>

约束：
- 不读取任何既有工程 `.xci`。
- 不读取 known_good_xci_answers。
- 只使用官方 AMD/Xilinx docs、本机 Vivado 2023.2 `component.xml`、`xgui/*.tcl`、必要时 Vivado probe defaults。
- 不绑定板卡。
- 不绑定芯片。probe/validate 可以使用临时 part 作为验证上下文，但不能写进版本级 cache 作为绑定条件。

必须输出两个产物：

1. branch_inventory.json
   - 记录本次点开的分支。
   - 列出该分支内确认的 CONFIG 参数。
   - 标明默认值、合法取值、来源、GUI 信息、依赖、是否需要 probe/validate。
   - 标明未点开的相邻分支。

2. declaration_guide.md
   - 说明 create_ip 怎么写。
   - 说明 set_property 怎么写。
   - 说明当前分支内哪些参数必须显式配、哪些建议默认、哪些必须验证。
   - 说明当前分支内端口会如何随配置变化。

禁止：
- 只输出某个场景的 recipe，而不记录点开路径。
- 把未点开的分支假装成不存在。
- 把 validate 通过前的草案称为 recipe。
```

## 5. 验收标准

一个 IP 的第一阶段通过标准：

- 建立 `ip_index` 和 `param_group_index`。
- 至少点开一个真实需求相关分支。
- `branch_inventory.json` 覆盖该分支中能抽到的 `CONFIG.*` 参数。
- 每个已点开参数至少有默认值或无法确认原因。
- 每个已点开枚举参数至少有候选枚举来源或无法确认原因。
- `declaration_guide.md` 能让 Agent 在不打开 GUI 的情况下写出该分支 Tcl 声明骨架。
- 明确列出未点开的相邻分支，以及必须 probe/validate 的不确定项。

只有通过第一阶段，才允许进入：

```text
scenario_draft -> vivado_ip_validate_config -> validated_recipe
```
