# Report Property Dict Test

## Question

是否真的存在“必须像 GUI 一样渐进式点开、一步步设置”的问题？

## Test

创建真实 Vivado 工程：

```text
E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ReportProperty_Test/ReportProperty_Test.xpr
```

脚本：

```text
ip_analysis_vivado_2023_2/scripts/test_report_property_vs_dict.tcl
```

测试两个 IP：

- `c_addsub 12.0`
- `clk_wiz 6.0`

每个 IP 都执行：

```tcl
create_ip ...
report_property -all [get_ips <module_name>]
list_property / get_property 抽 CONFIG.*
set_property -dict [list CONFIG.X {...} ...] [get_ips <module_name>]
generate_target all [get_ips <module_name>]
```

## Result

两个 IP 都成功：

```text
PROBE_OK c_addsub_report_dict
PROBE_OK clk_wiz_report_dict
REPORT_PROPERTY_DICT_TEST_DONE=E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ReportProperty_Test/ReportProperty_Test.xpr
```

`c_addsub` 回读：

```text
CONFIG.A_Type        Signed
CONFIG.A_Width       12
CONFIG.Add_Mode      Add
CONFIG.B_Type        Signed
CONFIG.B_Width       12
CONFIG.CE            false
CONFIG.Implementation Fabric
CONFIG.Latency       0
CONFIG.Out_Width     13
```

`clk_wiz` 回读：

```text
CONFIG.PRIMITIVE                      MMCM
CONFIG.PRIM_IN_FREQ                   50.0
CONFIG.PRIM_IN_TIMEPERIOD             20.0
CONFIG.CLKOUT1_USED                   true
CONFIG.CLKOUT2_USED                   true
CONFIG.NUM_OUT_CLKS                   2
CONFIG.CLK_OUT1_PORT                  clk_out_50m
CONFIG.CLK_OUT2_PORT                  clk_out_100m
CONFIG.CLKOUT1_REQUESTED_OUT_FREQ     50.0
CONFIG.CLKOUT2_REQUESTED_OUT_FREQ     100.0
CONFIG.CLKOUT2_REQUESTED_PHASE        180.0
CONFIG.USE_RESET                      true
CONFIG.USE_LOCKED                     true
```

`report_property -all` 也能直接列出默认 `CONFIG.*` 字典，例如：

```text
CONFIG.CLKOUT1_REQUESTED_OUT_FREQ      string   false      100.000
CONFIG.CLKOUT2_USED                    string   false      false
CONFIG.PRIM_IN_FREQ                    string   false      100.000
```

## Conclusion

不存在默认意义上的“必须渐进式设置”问题。

正确问题是：

```text
Agent 不知道参数名、参数语义、合法值、依赖关系。
```

正确解法是：

```text
create_ip
  -> report_property -all / list_property
  -> component.xml 解码枚举/范围
  -> docs 解释语义
  -> set_property -dict 一次性配置
  -> generate_target all 验证
```

后续提示词必须从“GUI 分支点开”改成“Tcl 字典优先”。
