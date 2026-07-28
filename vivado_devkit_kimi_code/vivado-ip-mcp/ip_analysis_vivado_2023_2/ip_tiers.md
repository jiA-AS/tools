# IP 摸清分层清单

本清单用于安排子智能体并行探索。正式大规模获取前，必须先完成提示词飞轮回归。

## T0 必做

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

## T1 建议一起做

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

## 试跑策略

### 先用蓝本 IP 校准提示词

当前 known-good 蓝本中已有：

```text
c_addsub
clk_wiz
dds_compiler
fir_compiler
ila
mult_gen
selectio_wiz
```

其中 `selectio_wiz` 不在 T0/T1，但可作为额外压力测试。

第一轮建议只派 3-4 个子智能体：

```text
clk_wiz.clock_output
ila.probe
c_addsub.signed_add
dds_compiler.output_width_phase
```

原因：

- `clk_wiz` 测派生参数和频率约束。
- `ila` 测端口随 probe 配置变化。
- `c_addsub` 测数学 IP 的宽度、符号、latency。
- `dds_compiler` 测 DSP IP 的 AXIS/phase/output 参数。

### 再用无蓝本 IP 压测提示词

第二轮：

```text
fifo_generator.native_width_depth_reset
axis_data_fifo.axis_width_depth_sideband
cordic.sincos_width_format
div_gen.signed_width_latency
```

原因：

- 这些 IP 对后续工程高频。
- 参数分支明显。
- 容易暴露单位、枚举、端口、隐藏参数问题。

### 提示词稳定后再跑 T0/T1

稳定标准：

- 蓝本 IP 回归平均分 >= 85。
- 无蓝本 IP validate 失败可归类，不再出现“说不清原因”的失败。
- prompt_lessons 中同类错误不重复出现。
- 子智能体输出都包含 `opened_paths`、`unopened_paths`、`branch_inventory`、`declaration_guide`。
