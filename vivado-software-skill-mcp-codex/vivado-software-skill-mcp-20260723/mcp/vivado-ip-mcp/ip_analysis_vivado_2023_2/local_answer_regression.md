# 本地答案对照与提示词飞轮

本文件定义主 Agent 如何评估子智能体的点开式 IP 摸清结果。子智能体不得读取本地答案；本地答案只由主 Agent 用来评分和修正提示词。

## 1. 本地答案来源

主 Agent 审核时使用双基线：

- `metadata/docs/xgui/component.xml`：回答理论上有哪些参数、哪些分支存在。
- `known_good_xci_answers.json`：回答本地真实工程里这个 IP 实际怎么配过。

当前蓝本：

```text
ip_analysis_vivado_2023_2/cache/known_good_xci_answers.json
```

它来自本机已调通过工程中的 `.xci`，用于回答：

- 真实工程里最终用了哪些 IP。
- 每个 IP 实例最终有哪些参数。
- 哪些参数是用户显式配置。
- 哪些参数是默认或派生。

注意：

- 蓝本不是完整真理，只是“已知通过工程”的答案。
- 蓝本不能给子智能体看。
- 蓝本只能用来做 prompt 回归测试和错误分类。

## 2. 对照方式

主 Agent 对每个子智能体结果做四步：

```text
1. 读取 branch_inventory
2. 读取 known_good_xci_answers 中同 IP 的实例参数
3. 对比当前 opened_branch 涉及的参数
4. 输出评分、失败分类、prompt lesson
```

对照时不要要求子智能体覆盖蓝本中的所有参数，只检查：

- 当前分支应该出现的参数是否出现。
- 参数名大小写是否正确。
- 参数值枚举是否符合本地答案或 metadata。
- declaration guide 是否能解释本地答案里为什么这么配。
- 对蓝本中相关但未解释的参数，是否标记为未点开或未知。

先把子智能体输出标准化成两张表：

### 参数表

回答“这个分支有哪些配置参数”：

- `config_key`：完整 `CONFIG.X`
- `bare_key`：去掉 `CONFIG.` 的名字
- `role`
- `default`
- `legal_values` / `range`
- `dependency`
- `needs_probe`
- `needs_validate`

### 声明表

回答“这个分支怎么声明 + 配置”：

- `create_ip` 骨架
- `set_property -dict [list ...]` 骨架
- `minimal_config_keys`
- `branch_config_keys`
- `port_impact`
- `unknowns`

再把 `known_good_xci_answers.json` 标准化成四个视图：

- `ip_instances`：同一个 VLNV 下有哪些实例。
- `observed_keys`：本地工程实际出现过哪些参数名。
- `value_domain`：每个参数出现过哪些值。
- `confidence`：同类实例数量；实例越多，蓝本越可靠。

注意：known-good 是实例级平铺参数，不带 branch 标签。因此审核时使用“局部真值投影”，不要直接要求全集相等。

## 3. 评分维度

总分 100，按两个核心问题拆分：

### 这个 IP 有哪些配置参数：65 分

| 维度 | 分值 | 说明 |
|---|---:|---|
| 参数覆盖 | 30 | 当前 branch 应出现的 key 是否出现；selector、branch_parameter、port_enabler 权重大 |
| 参数名准确 | 20 | `CONFIG.` 前缀、大小写、下划线、缩写是否准确 |
| 枚举/范围/单位准确 | 15 | 枚举值、单位、范围是否正确；是否把派生值误认为用户枚举 |

### 这个 IP 怎么声明 + 配置：35 分

| 维度 | 分值 | 说明 |
|---|---:|---|
| 声明 Tcl 准确 | 15 | `create_ip`、`set_property -dict [list ...]` 是否可执行，是否包含当前 branch 关键 key |
| 端口影响 | 10 | 是否说明配置如何增减端口，是否区分 expected/optional ports |
| 未知项处理 | 10 | 静态信息无法确认时，是否明确标 `needs_probe` / `needs_validate` |

建议门槛：

- 85 分以上：提示词稳定，可进入更多 IP 分支。
- 70-84 分：可用但需要 prompt lesson。
- 70 分以下：提示词或任务描述有明显问题，先修提示词再继续。

硬门槛：

- 读了 forbidden source：直接 `invalid`。
- 把未点开的分支说成不存在：直接失败。
- 把未验证草案叫 recipe：直接失败。
- Tcl 骨架明显不可执行：直接失败。

## 4. 失败分类

每个失败点必须归类到以下之一：

- `missed_branch`：没有点开本应点开的分支。
- `fake_absence`：把未点开的分支说成不存在。
- `missed_parameter`：当前 branch 核心参数漏掉。
- `wrong_config_key`：参数名错误或大小写错误。
- `wrong_enum`：枚举值写错。
- `wrong_unit`：bit/byte、Hz/MHz、depth/addr_width 等单位错误。
- `wrong_dependency`：参数依赖关系理解错。
- `wrong_create_ip`：`create_ip` 骨架错。
- `wrong_set_property_shape`：`set_property -dict [list ...]` 形状错。
- `missing_selector_in_tcl`：缺了决定模式的 selector key。
- `overconfigured_derived`：把推导参数当成必填参数硬写。
- `wrong_declaration`：Tcl 声明方式错误。
- `port_misread`：端口出现/消失规律错误。
- `overclaim`：把草案说成已验证 recipe。
- `under_marked_unknown`：不确定项没有标记为需要 probe/validate。
- `used_forbidden_source`：读取了 `.xci` 或 known_good 答案。
- `evidence_missing`：参数没有标来源。
- `scope_drift`：跑出当前 branch，写成整 IP 结论。

## 5. 失败反馈转 prompt lesson

每次对照后生成一条 lesson：

```json
{
  "lesson_id": "wrong_unit_axis_data_fifo_tdata_num_bytes",
  "applies_to": ["axis_data_fifo", "AXI Stream IP"],
  "failure_type": "wrong_unit",
  "symptom": "把 TDATA_NUM_BYTES 当成 bit width",
  "fix_prompt": "遇到 AXIS data width 字段时，必须确认字段单位是 bytes 还是 bits，并在 branch_inventory 中写明单位来源。",
  "regression_check": "下次 axis_data_fifo 32-bit TDATA 必须写 TDATA_NUM_BYTES=4，而不是 32。"
}
```

lesson 写入：

```text
ip_analysis_vivado_2023_2/prompt_lessons.md
```

## 6. 小规模试跑顺序

先不要直接跑 T0 全量。先用已有蓝本 IP 做提示词回归：

### Round A：蓝本 IP 回归

优先：

```text
clk_wiz
ila
mult_gen
c_addsub
dds_compiler
fir_compiler
```

理由：

- 覆盖 clock/debug/math/DSP 几类典型 IP。
- 本机已有 `.xci` 蓝本可对照。
- 能快速暴露参数命名、枚举、端口影响、派生默认值问题。

### Round B：半蓝本/高风险 IP

```text
div_gen
cordic
fifo_generator
axis_data_fifo
floating_point
xfft
```

理由：

- 对后续开发价值高。
- 参数依赖明显。
- GUI 分支多，适合测试“点开路径”机制。

### Round C：T0 全量

```text
blk_mem_gen
dist_mem_gen
clk_wiz
ila
vio
mult_gen
c_addsub
div_gen
dds_compiler
fir_compiler
cordic
fifo_generator
axis_data_fifo
```

### Round D：T1 扩展

```text
xfft
cmpy
cic_compiler
floating_point
dsp_macro
axi_gpio
axi_bram_ctrl
axi_dma
axi_datamover
axi_timer
axi_uartlite
axi_iic
axi_quad_spi
axis_clock_converter
axis_dwidth_converter
axis_register_slice
axis_switch
axis_broadcaster
axis_combiner
```

## 7. 主 Agent 审核输出模板

```md
## 回归结果：<ip_name> / <branch_path>

得分：xx/100

### 通过项

### 问题项

| failure_type | 现象 | 本地答案/metadata 对照 | prompt 修正 |
|---|---|---|---|

### 需要加入 prompt_lessons 的内容

### 下一轮重试分支
```
