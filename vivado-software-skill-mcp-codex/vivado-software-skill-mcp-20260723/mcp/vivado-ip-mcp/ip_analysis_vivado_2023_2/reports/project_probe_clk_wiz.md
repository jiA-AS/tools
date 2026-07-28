# Project Probe: clk_wiz 6.0

## Goal

验证 `clk_wiz` 能否按“点开式配置流”从本机 metadata / docs / 蓝本投影走到真实 Vivado 工程声明。

本轮打开的分支：

```text
clocking.two_outputs.input50.output50_100.reset_locked
```

## Project

```text
E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ClkWiz_ProjectProbe/ClkWiz_ProjectProbe.xpr
```

## Script

```text
ip_analysis_vivado_2023_2/scripts/run_clk_wiz_project_probe.tcl
```

## Key Finding

`clk_wiz` 的参数层次比 `c_addsub` 更复杂，至少要分清三类：

1. 用户应声明的 `CONFIG.*`
   - 例如 `PRIM_IN_FREQ`、`CLKOUT1_USED`、`CLKOUT1_REQUESTED_OUT_FREQ`。
2. Vivado 派生或求解的参数
   - 例如 `MMCM_*` / `PLL_*` 分频、倍频、抖动、相位误差相关项。
3. 端口 enablement 条件
   - 例如 `USE_RESET` 控制 `reset` / `resetn`，`USE_LOCKED` 控制 `locked`。

提示词必须要求子智能体把这三类分开，不能把 generated/MMCM/PLL 派生参数当成必须手写项。

## Tcl Declaration Tested

```tcl
create_ip -name clk_wiz -vendor xilinx.com -library ip -version 6.0 -module_name clk_wiz_50in_50_100out

set_property -dict [list \
  CONFIG.PRIMITIVE {MMCM} \
  CONFIG.PRIM_IN_FREQ {50.0} \
  CONFIG.PRIM_IN_TIMEPERIOD {20.0} \
  CONFIG.CLKIN1_JITTER_PS {200.0} \
  CONFIG.CLKOUT1_USED {true} \
  CONFIG.CLKOUT2_USED {true} \
  CONFIG.CLKOUT3_USED {false} \
  CONFIG.CLKOUT4_USED {false} \
  CONFIG.CLKOUT5_USED {false} \
  CONFIG.CLKOUT6_USED {false} \
  CONFIG.CLKOUT7_USED {false} \
  CONFIG.NUM_OUT_CLKS {2} \
  CONFIG.PRIMARY_PORT {clk_in1} \
  CONFIG.CLK_OUT1_PORT {clk_out_50m} \
  CONFIG.CLK_OUT2_PORT {clk_out_100m} \
  CONFIG.CLKOUT1_REQUESTED_OUT_FREQ {50.0} \
  CONFIG.CLKOUT1_REQUESTED_PHASE {0.0} \
  CONFIG.CLKOUT1_REQUESTED_DUTY_CYCLE {50.0} \
  CONFIG.CLKOUT2_REQUESTED_OUT_FREQ {100.0} \
  CONFIG.CLKOUT2_REQUESTED_PHASE {180.0} \
  CONFIG.CLKOUT2_REQUESTED_DUTY_CYCLE {50.0} \
  CONFIG.USE_RESET {true} \
  CONFIG.USE_LOCKED {true} \
  CONFIG.RESET_TYPE {ACTIVE_HIGH} \
] [get_ips clk_wiz_50in_50_100out]

generate_target all [get_ips clk_wiz_50in_50_100out]
```

## Result

Vivado project-mode 执行成功：

```text
PROJECT_PROBE_DONE=E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ClkWiz_ProjectProbe/ClkWiz_ProjectProbe.xpr
PROJECT_PROBE_RESULT=E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ClkWiz_ProjectProbe/ip_probe_results/clk_wiz_project_probe.tsv
```

回读最终配置：

| CONFIG | Final |
|---|---|
| `CONFIG.PRIMITIVE` | `MMCM` |
| `CONFIG.PRIM_IN_FREQ` | `50.0` |
| `CONFIG.PRIM_IN_TIMEPERIOD` | `20.0` |
| `CONFIG.CLKIN1_JITTER_PS` | `200.0` |
| `CONFIG.CLKOUT1_USED` | `true` |
| `CONFIG.CLKOUT2_USED` | `true` |
| `CONFIG.NUM_OUT_CLKS` | `2` |
| `CONFIG.PRIMARY_PORT` | `clk_in1` |
| `CONFIG.CLK_OUT1_PORT` | `clk_out_50m` |
| `CONFIG.CLK_OUT2_PORT` | `clk_out_100m` |
| `CONFIG.CLKOUT1_REQUESTED_OUT_FREQ` | `50.0` |
| `CONFIG.CLKOUT1_REQUESTED_PHASE` | `0.0` |
| `CONFIG.CLKOUT1_REQUESTED_DUTY_CYCLE` | `50.0` |
| `CONFIG.CLKOUT2_REQUESTED_OUT_FREQ` | `100.0` |
| `CONFIG.CLKOUT2_REQUESTED_PHASE` | `180.0` |
| `CONFIG.CLKOUT2_REQUESTED_DUTY_CYCLE` | `50.0` |
| `CONFIG.USE_RESET` | `true` |
| `CONFIG.USE_LOCKED` | `true` |
| `CONFIG.RESET_TYPE` | `ACTIVE_HIGH` |

生成文件包括：

```text
ClkWiz_ProjectProbe.gen/sources_1/ip/clk_wiz_50in_50_100out/clk_wiz_50in_50_100out.v
ClkWiz_ProjectProbe.gen/sources_1/ip/clk_wiz_50in_50_100out/clk_wiz_50in_50_100out.veo
ClkWiz_ProjectProbe.gen/sources_1/ip/clk_wiz_50in_50_100out/clk_wiz_50in_50_100out_clk_wiz.v
```

## Conclusion

`clk_wiz 6.0` 的分支级配置链路已打通：

```text
component.xml/xgui + known-good projection
  -> select clocking/output branch
  -> create_ip + set_property
  -> real .xpr project
  -> generate_target all
  -> final CONFIG readback
```

下一步提示词必须强调：

- 先点开 output clock branch，再写 `CLKOUTn_USED` 和 requested freq/phase/duty。
- `PRIM_IN_FREQ` 和 `PRIM_IN_TIMEPERIOD` 要成对处理，单位明确。
- `NUM_OUT_CLKS`、`CLK_OUTn_PORT` 是端口/实例化相关关键项。
- `MMCM_*` / `PLL_*` 大多是派生结果，除非打开 primitive manual branch，不要默认手写。
