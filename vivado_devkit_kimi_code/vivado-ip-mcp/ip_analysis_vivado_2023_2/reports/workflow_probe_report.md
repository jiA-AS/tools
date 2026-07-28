# 已有 IP 盲解工作流回归报告

日期：2026-05-22

## 目标

用已有工程中已经确认可用的 `.xci` 作为标准答案，检验“Agent 只基于官方 Docs + 本机 Vivado 2023.2 IP Catalog 元数据，从零摸清 IP 配置”的工作流是否稳定。

子智能体禁止查看 `E:/CODE_storage/FPGA_Xilinx` 下已有 `.xci`，主智能体再用 `known_good_xci_answers.json` 对照。

## 标准答案集

脚本：

`scripts/extract_used_xci_answers.py`

输出：

`ip_analysis_vivado_2023_2/cache/known_good_xci_answers.json`

提取结果：

| VLNV | 实例数 | 说明 |
|---|---:|---|
| `xilinx.com:ip:c_addsub:12.0` | 1 | Lab4 加法器 |
| `xilinx.com:ip:clk_wiz:6.0` | 5 | Lab1/Lab2/Lab4/Lab5/Lab6 时钟 |
| `xilinx.com:ip:dds_compiler:6.0` | 5 | DDS 正弦源 |
| `xilinx.com:ip:fir_compiler:7.2` | 1 | Lab5 FIR IP |
| `xilinx.com:ip:ila:6.2` | 6 | CPU/Lab ILA |
| `xilinx.com:ip:mult_gen:12.0` | 2 | Lab4/Lab6 乘法器 |
| `xilinx.com:ip:selectio_wiz:5.1` | 8 | ADC/DAC DDR IO |

解析失败数：0。

## 对照结论

### `clk_wiz 6.0`

子智能体能正确找出主要参数：

- `PRIM_IN_FREQ`
- `NUM_OUT_CLKS`
- `CLKOUT*_REQUESTED_OUT_FREQ`
- `CLKOUT*_REQUESTED_PHASE`
- `CLKOUT*_REQUESTED_DUTY_CYCLE`
- `USE_RESET`
- `USE_LOCKED`
- `PRIMITIVE`
- `USE_FREQ_SYNTH`

但盲解和答案存在关键差异：

| 参数 | 盲解倾向 | 已有工程答案 |
|---|---|---|
| `PRIM_IN_TIMEPERIOD` | 50 MHz 推导为 `20.000` | `.xci` 中为 `10.000` |
| `CLKOUT2_REQUESTED_PHASE` | `0.000` | `180` 或 `180.000` |
| `USE_RESET` | 常用保留为 `true` | `false` |
| `NUM_OUT_CLKS` | 2 | Lab4/Lab5/Lab6 可为 5 |

结论：

- Docs + xgui 能知道配置项。
- 不能靠常识推导替代 `.xci`/validate。
- `clk_wiz` 必须引入“场景 recipe”或从目标答案/需求显式读取相位、复位、端口名。

### `selectio_wiz 5.1`

盲解较稳定，关键参数基本命中：

- `BUS_DIR`
- `SYSTEM_DATA_WIDTH`
- `SELIO_ACTIVE_EDGE`
- `BUS_SIG_TYPE`
- `BUS_IO_STD`
- `USE_SERIALIZATION`
- `CLK_FWD`
- `CONFIG_CLK_FWD`
- `SELIO_CLK_BUF`
- `SELIO_ODDR_ALIGNMENT`
- `SELIO_DDR_ALIGNMENT`
- `INCLUDE_IDELAYCTRL`

已有答案示例：

- DAC：`BUS_DIR=OUTPUTS`，`SYSTEM_DATA_WIDTH=12`，`BUS_IO_STD=LVCMOS18`，`CLK_FWD=true`
- ADC：`BUS_DIR=INPUTS`，`SYSTEM_DATA_WIDTH=14`，`BUS_IO_STD=LVCMOS33`，`CLK_FWD=false`

结论：

- 静态元数据足够定位配置框架。
- 具体 `IO_STD`、位宽、是否转发时钟仍必须由外设/板卡需求提供。

### `dds_compiler 6.0`

子智能体能正确找出 DDS 主参数：

- `PartsPresent`
- `DDS_Clock_Rate`
- `Parameter_Entry`
- `Phase_Width`
- `Output_Width`
- `Output_Selection`
- `Phase_Increment`
- `PINC1`
- `Output_Frequency1`

但和已有工程答案有关键差异：

| 参数 | 盲解倾向 | 已有工程答案 |
|---|---|---|
| `Output_Selection` | `Sine_and_Cosine` | `Sine` |
| `Phase_Increment` | 固定频率可用 `Fixed` | `Programmable` |
| `Output_Frequency1` | 由需求决定 | `0.02` |
| `PINC1` | validate 后确认 | `110100011011011` |
| `Has_Phase_Out` | 需判断 | `false` |
| `Has_TREADY` | 需判断 | `false` |

结论：

- 静态 Docs 不能判断“单路 sine”还是“sine/cos 双路”。
- 频率、PINC、programmable/fixed 必须由需求或 recipe 显式指定。
- DDS 是强 validate 类型 IP。

### `fir_compiler 7.2`

盲解与答案高度一致：

- `CoefficientSource=COE_File`
- `Coefficient_File=../../../../src/fir_lp15.coe`
- `Coefficient_Reload=false`
- `Filter_Type=Single_Rate`
- `Sample_Frequency=50`
- `Clock_Frequency=50`
- `Data_Sign=Signed`
- `Data_Width=12`
- `Coefficient_Width=12`
- `Quantization=Integer_Coefficients`
- `Output_Rounding_Mode=Full_Precision`
- `Output_Width=26`
- `Filter_Architecture=Systolic_Multiply_Accumulate`
- `Optimization_Goal=Area`

结论：

- FIR 的主配置流程比较稳定。
- 但 COE 解析后的 tap 数、端口宽度、latency 仍需 validate。

### `ila 6.2`

盲解与答案结构一致：

- `C_MONITOR_TYPE=Native`
- `C_NUM_OF_PROBES`
- `C_DATA_DEPTH`
- `C_PROBE*_WIDTH`
- `C_PROBE*_TYPE`
- `C_PROBE*_MU_CNT`

已有答案示例：

- CPU ILA：`C_NUM_OF_PROBES=10`，`C_DATA_DEPTH=1024`
- Lab ILA：`C_NUM_OF_PROBES=2`，`C_DATA_DEPTH=1024`

注意：

- `.xci` 里即使 `C_NUM_OF_PROBES=2`，也可能保留默认 `C_PROBE2_WIDTH=1` 等未使用 probe 参数。
- 对照时必须只比较有效 probe 范围，不要把全部 1024 个默认 probe 当成有效配置。

结论：

- ILA 参数工作流稳定。
- 对照器要理解 `C_NUM_OF_PROBES`，只审有效 probe。

### `mult_gen 12.0`

子智能体能找出正确参数名，但对“实际工程配置”预测不足：

| 参数 | 盲解倾向 | 已有工程答案 |
|---|---|---|
| `Use_Custom_Output_Width` | 保留全精度可为 `false` | 两个实例都是 `true` |
| `OutputWidthHigh/Low` | 裁剪时配置 | `24:0` 或 `22:0` |
| `PipeStages` | 组合可为 `0`，流水需显式 | Lab4 为 `3`，Lab6 为 `0` |

已有答案：

- `mult13x12`：Signed 13x12，`Use_Custom_Output_Width=true`，`OutputWidthHigh=24`，`OutputWidthLow=0`，`PipeStages=3`
- `mult12_ip`：Signed 12x12，`Use_Custom_Output_Width=true`，`OutputWidthHigh=22`，`OutputWidthLow=0`，`PipeStages=0`

结论：

- `mult_gen` 必须从算法位宽规划中得到裁剪范围和流水级数。
- 不能只按全精度默认生成 recipe。

### `c_addsub 12.0`

盲解与答案基本完全一致：

- `Implementation=Fabric`
- `A_Type=Signed`
- `B_Type=Signed`
- `A_Width=12`
- `B_Width=12`
- `Add_Mode=Add`
- `Out_Width=13`
- `Latency_Configuration=Manual`
- `Latency=0`
- 控制口全关

结论：

- `c_addsub` 工作流稳定，适合作为第一批 recipe。

## 工作流问题

当前“Docs + component.xml + xgui”能稳定回答：

- 有哪些参数。
- 参数大概含义。
- 默认枚举和值域。
- 哪些配置需要关注。

但不能稳定回答：

- 当前课程/工程实际希望的相位、复位、输出端口名。
- 自动推导后的 `PINC`、latency、端口宽度、内部 MMCM 参数。
- 算法位宽裁剪和流水策略。
- 未使用默认参数是否应纳入 recipe。

## 修改后的分层 cache 策略

推荐把 cache 分为五层：

```text
L0 ip_index
  只记录 Vivado 2023.2 IP 列表、VLNV、路径。

L1 param_static
  从 component.xml/xgui 抽参数名、枚举、默认值、GUI 分组。

L2 docs_semantic
  人工/Agent 摘要：参数语义、配置流程、典型场景。

L3 scenario_recipe
  面向场景的 recipe，例如：
  clk_wiz_50in_50out_100out_phase180_noreset
  dds_50m_prog_sine_12bit
  mult_signed_13x12_cut_24_0_pipe3

L4 validated_recipe
  用 Vivado validate 生成并审计端口、CONFIG 差异、生成文件。
```

其中 L1/L2 只用于辅助 Agent 生成配置草案，不允许直接作为最终 recipe。

## 下一步

优先把以下已有答案转成 scenario recipe 并 validate：

1. `c_addsub signed_12_12_to_13_comb`
2. `mult_gen signed_12x12_cut_22_0_comb`
3. `mult_gen signed_13x12_cut_24_0_pipe3`
4. `dds_compiler 50m_programmable_sine_12bit`
5. `clk_wiz 50m_in_50m_100m_phase180_noreset`
6. `selectio_wiz dac_ddr_output_12bit_lvcmos18`
7. `selectio_wiz adc_ddr_input_14bit_lvcmos33`
8. `ila native_depth1024_probeN`

