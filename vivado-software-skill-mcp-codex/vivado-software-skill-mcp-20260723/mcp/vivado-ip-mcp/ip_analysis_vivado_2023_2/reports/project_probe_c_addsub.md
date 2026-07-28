# Project Probe: c_addsub 12.0

## Goal

验证这条链路是否真实畅通：

```text
官方/本机 IP-XACT metadata
  -> 独立抽取 CONFIG 参数、枚举、范围、默认值
  -> 生成 create_ip + set_property 声明
  -> 在真实 Vivado .xpr 工程中声明 IP
  -> generate_target all
  -> 回读最终 CONFIG 参数和生成文件
```

## Project

```text
E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/CAddSub_ProjectProbe/CAddSub_ProjectProbe.xpr
```

该工程是 IP 分析 sandbox，只用于 IP 声明测试，不用于课程实验工程。

## Script

```text
ip_analysis_vivado_2023_2/scripts/run_c_addsub_project_probe.tcl
```

## Independent Metadata Extraction

通过本机 Vivado 2023.2 的 `component.xml`，已经能独立抽到：

| CONFIG | Default | Legal values / range |
|---|---|---|
| `CONFIG.Implementation` | `Fabric` | `Fabric`, `DSP48` |
| `CONFIG.A_Type` | `Signed` | `Signed`, `Unsigned` |
| `CONFIG.B_Type` | `Signed` | `Signed`, `Unsigned` |
| `CONFIG.Add_Mode` | `Add` | `Add`, `Subtract`, `Add_Subtract` |
| `CONFIG.A_Width` | `15` | `1..256` |
| `CONFIG.B_Width` | `15` | `1..256` |
| `CONFIG.Out_Width` | `16` | `1..258` |
| `CONFIG.Latency_Configuration` | `Manual` | `Automatic`, `Manual` |
| `CONFIG.Latency` | `1` | `0..258` |

这一步证明：至少对 `c_addsub`，本机 IP-XACT 元数据足够支撑“这个 IP 有哪些配置参数”的分支级回答。

## Tcl Declaration Tested

```tcl
create_ip -name c_addsub -vendor xilinx.com -library ip -version 12.0 -module_name c_addsub_signed_add_12_13_l0

set_property -dict [list \
  CONFIG.Implementation {Fabric} \
  CONFIG.A_Type {Signed} \
  CONFIG.B_Type {Signed} \
  CONFIG.Add_Mode {Add} \
  CONFIG.A_Width {12} \
  CONFIG.B_Width {12} \
  CONFIG.Out_Width {13} \
  CONFIG.Latency_Configuration {Manual} \
  CONFIG.Latency {0} \
  CONFIG.CE {false} \
  CONFIG.C_In {false} \
  CONFIG.C_Out {false} \
  CONFIG.SCLR {false} \
  CONFIG.SSET {false} \
  CONFIG.SINIT {false} \
  CONFIG.Bypass {false} \
] [get_ips c_addsub_signed_add_12_13_l0]

generate_target all [get_ips c_addsub_signed_add_12_13_l0]
```

## Result

Vivado project-mode 执行成功，返回：

```text
PROJECT_PROBE_DONE=E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/CAddSub_ProjectProbe/CAddSub_ProjectProbe.xpr
PROJECT_PROBE_RESULT=E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/CAddSub_ProjectProbe/ip_probe_results/c_addsub_project_probe.tsv
```

回读最终配置：

| CONFIG | Final |
|---|---|
| `CONFIG.Implementation` | `Fabric` |
| `CONFIG.A_Type` | `Signed` |
| `CONFIG.B_Type` | `Signed` |
| `CONFIG.Add_Mode` | `Add` |
| `CONFIG.A_Width` | `12` |
| `CONFIG.B_Width` | `12` |
| `CONFIG.Out_Width` | `13` |
| `CONFIG.Latency_Configuration` | `Manual` |
| `CONFIG.Latency` | `0` |
| `CONFIG.CE` | `false` |
| `CONFIG.C_In` | `false` |
| `CONFIG.C_Out` | `false` |
| `CONFIG.SCLR` | `false` |
| `CONFIG.SSET` | `false` |
| `CONFIG.SINIT` | `false` |
| `CONFIG.Bypass` | `false` |

生成文件包括：

```text
CAddSub_ProjectProbe.gen/sources_1/ip/c_addsub_signed_add_12_13_l0/c_addsub_signed_add_12_13_l0.veo
CAddSub_ProjectProbe.gen/sources_1/ip/c_addsub_signed_add_12_13_l0/c_addsub_signed_add_12_13_l0.vho
CAddSub_ProjectProbe.gen/sources_1/ip/c_addsub_signed_add_12_13_l0/sim/c_addsub_signed_add_12_13_l0.vhd
CAddSub_ProjectProbe.gen/sources_1/ip/c_addsub_signed_add_12_13_l0/synth/c_addsub_signed_add_12_13_l0.vhd
```

Vivado 报告 `Could not find a top module`，这是预期内 warning，因为 sandbox 只用于 IP 生成，没有顶层 RTL。

## Conclusion

`c_addsub 12.0` 的链路已打通：

```text
component.xml choices/ranges/defaults
  -> branch inventory
  -> Tcl declaration
  -> real Vivado project
  -> generate_target all
  -> final CONFIG readback
```

下一步不是直接声称所有 IP 都能通，而是把这条链路批量应用到更多类型：

- `clk_wiz`：验证派生时钟参数。
- `ila`：验证 probe 参数和端口变化。
- `dds_compiler`：验证 DSP/AXIS 参数。
- `fifo_generator`：验证多分支和深度/复位/状态 flag。
