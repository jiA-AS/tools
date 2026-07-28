# Vivado 2023.2 候选 IP 清单

本清单供确认。确认后再并行抽取参数、审核、沉淀 recipe。

原则：

- 只绑定 Vivado 版本：`2023.2`。
- 不绑定板卡。
- 不绑定芯片。
- 优先 Xilinx 官方 IP。
- 先覆盖 CPU、DSP/数学算法、通信电赛题、数据采集、通用 RTL 常见场景。

## T0：必须优先沉淀

这些 IP 覆盖我们当前 CPU、课程实验和板上调试主线。

| 类别 | IP 目录版本 | 逻辑名 | 用途 |
|---|---|---|---|
| 存储 | `blk_mem_gen_v8_4` | `blk_mem_gen` | ROM/RAM、程序存储、查表 |
| 存储 | `dist_mem_gen_v8_0` | `dist_mem_gen` | 小型 LUT RAM/ROM |
| 时钟 | `clk_wiz_v6_0` | `clk_wiz` | PLL/MMCM 时钟生成 |
| 调试 | `ila_v6_2` | `ila` | 板上信号抓包 |
| 调试 | `vio_v3_0` | `vio` | 板上在线输入/输出 |
| 数学 | `mult_gen_v12_0` | `mult_gen` | 乘法器 |
| 数学 | `c_addsub_v12_0` | `c_addsub` | 加减法器 |
| 数学 | `div_gen_v5_1` | `div_gen` | 除法器 |
| DSP | `dds_compiler_v6_0` | `dds_compiler` | NCO、正弦/余弦信号源 |
| DSP | `fir_compiler_v7_2` | `fir_compiler` | FIR 滤波器 |
| DSP | `cordic_v6_0` | `cordic` | 幅相、旋转、三角函数 |
| FIFO | `fifo_generator_v13_2` | `fifo_generator` | 通用 FIFO |
| FIFO | `axis_data_fifo_v2_0` | `axis_data_fifo` | AXI-Stream FIFO |

## T1：建议一起沉淀

这些 IP 对后续 DSP、通信、数据链路很常见。

| 类别 | IP 目录版本 | 逻辑名 | 用途 |
|---|---|---|---|
| DSP | `xfft_v9_1` | `xfft` | FFT |
| DSP | `cmpy_v6_0` | `cmpy` | 复数乘法 |
| DSP | `cic_compiler_v4_0` | `cic_compiler` | CIC 抽取/插值 |
| DSP | `floating_point_v7_1` | `floating_point` | 浮点运算 |
| DSP | `dsp_macro_v1_0` | `dsp_macro` | DSP48 组合宏 |
| AXI | `axi_gpio_v2_0` | `axi_gpio` | AXI GPIO |
| AXI | `axi_bram_ctrl_v4_1` | `axi_bram_ctrl` | AXI BRAM 控制器 |
| AXI | `axi_dma_v7_1` | `axi_dma` | AXI DMA |
| AXI | `axi_datamover_v5_1` | `axi_datamover` | AXI 数据搬运 |
| AXI | `axi_timer_v2_0` | `axi_timer` | AXI 定时器 |
| AXI | `axi_uartlite_v2_0` | `axi_uartlite` | 简单 UART |
| AXI | `axi_iic_v2_1` | `axi_iic` | I2C |
| AXI | `axi_quad_spi_v3_2` | `axi_quad_spi` | SPI/QSPI |
| AXIS | `axis_clock_converter_v1_1` | `axis_clock_converter` | AXIS 跨时钟 |
| AXIS | `axis_dwidth_converter_v1_1` | `axis_dwidth_converter` | AXIS 位宽转换 |
| AXIS | `axis_register_slice_v1_1` | `axis_register_slice` | AXIS pipeline |
| AXIS | `axis_switch_v1_1` | `axis_switch` | AXIS 交换 |
| AXIS | `axis_broadcaster_v1_1` | `axis_broadcaster` | AXIS 广播 |
| AXIS | `axis_combiner_v1_1` | `axis_combiner` | AXIS 合并 |

## T2：按需沉淀

这些 IP 价值高，但依赖场景更强，建议后续按项目需求推进。

| 类别 | IP 目录版本 | 逻辑名 | 用途 |
|---|---|---|---|
| 图像/视频 | `v_axi4s_vid_out_v4_0` | `v_axi4s_vid_out` | AXIS 到视频输出 |
| 图像/视频 | `v_vid_in_axi4s_v5_0` | `v_vid_in_axi4s` | 视频输入到 AXIS |
| 图像/视频 | `v_tc_v6_2` | `v_tc` | Video Timing Controller |
| 图像/视频 | `v_tpg_v8_2` | `v_tpg` | Test Pattern Generator |
| 存储控制 | `mig_7series_v4_2` | `mig_7series` | 7 系列 DDR 控制器 |
| 以太网 | `axi_ethernetlite_v3_0` | `axi_ethernetlite` | 轻量以太网 |
| 以太网 | `tri_mode_ethernet_mac_v9_0` | `tri_mode_ethernet_mac` | 以太网 MAC |
| PCIe | `axi_pcie_v2_9` | `axi_pcie` | PCIe AXI Bridge |
| 调试桥 | `debug_bridge_v3_0` | `debug_bridge` | Debug Bridge/JTAG to AXI |
| 仿真 | `axi_vip_v1_1` | `axi_vip` | AXI 验证 IP |
| 仿真 | `axi4stream_vip_v1_1` | `axi4stream_vip` | AXIS 验证 IP |

## 暂不优先

- `partners/*` 第三方 IP：先不纳入主线，避免授权和可用性不稳定。
- UltraScale+/Versal 专用高速 IP：如 CMAC、AI Engine、NoC、CPM，除非后续项目需要。
- DisplayPort/HDMI/MIPI 等大型协议 IP：参数多、授权和器件依赖强，后续按项目做专题。

## 待确认问题

1. T0 是否全部确认？
2. T1 是否全部一起做，还是只选 DSP + AXIS？
3. T2 是否先跳过？
4. 是否只做 Xilinx 官方 IP，不做 partners？

