# xFFT and FIR Hilbert IP Probe

## Scope

This probe verifies the current IP discovery and declaration chain on Vivado 2023.2:

```text
get_ipdefs
  -> component.xml / xgui offline schema
  -> create_ip + report/list_property [get_ips]
  -> set_property -dict
  -> generate_target all
```

Target part used only for Vivado validation:

```text
xc7a75tfgg484-2
```

Output project:

```text
E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/xfft_fir_hilbert_20260522_200036/ip_probe_project/ip_probe_project.xpr
```

## Result

Both IP configurations were accepted by Vivado and `generate_target all` completed.

| IP | VLNV | Module | Status |
|---|---|---|---|
| FFT | `xilinx.com:ip:xfft:9.1` | `xfft_1024_stream_fixed16` | OK |
| Hilbert | `xilinx.com:ip:fir_compiler:7.2` | `fir_hilbert_16s` | OK |

There is no standalone `hilbert` IP in the local Vivado 2023.2 catalog. Hilbert is a `fir_compiler` branch selected by:

```tcl
CONFIG.Filter_Type {Hilbert}
```

## get_ipdefs Evidence

`get_ipdefs` correctly located the IP definitions and official Product Guides.

| IP | Product Guide | component.xml |
|---|---|---|
| `xfft` | `pg109-xfft.pdf` | `E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip/xilinx/xfft_v9_1/component.xml` |
| `fir_compiler` | `pg149-fir-compiler.pdf` | `E:/NoSpaceProgram/Xilinx/Vivado/2023.2/data/ip/xilinx/fir_compiler_v7_2/component.xml` |

The local MCP static parser now stores GUI/component schema snapshots at:

```text
ip_analysis_vivado_2023_2/cache/2023.2/xfft/9.1/schema.gui_params.json
ip_analysis_vivado_2023_2/cache/2023.2/fir_compiler/7.2/schema.gui_params.json
```

## xFFT Recipe

Validated one-shot Tcl:

```tcl
create_ip -name xfft -vendor xilinx.com -library ip -version 9.1 -module_name xfft_1024_stream_fixed16
set xfft_ip [get_ips xfft_1024_stream_fixed16]
set_property -dict [list \
    CONFIG.channels {1} \
    CONFIG.transform_length {1024} \
    CONFIG.implementation_options {pipelined_streaming_io} \
    CONFIG.run_time_configurable_transform_length {false} \
    CONFIG.data_format {fixed_point} \
    CONFIG.input_width {16} \
    CONFIG.phase_factor_width {16} \
    CONFIG.scaling_options {scaled} \
    CONFIG.rounding_modes {truncation} \
    CONFIG.throttle_scheme {nonrealtime} \
    CONFIG.output_ordering {natural_order} \
    CONFIG.aclken {false} \
    CONFIG.aresetn {true} \
] $xfft_ip
generate_target all $xfft_ip
```

Important final properties:

```text
CONFIG.implementation_options=pipelined_streaming_io
CONFIG.transform_length=1024
CONFIG.data_format=fixed_point
CONFIG.input_width=16
CONFIG.phase_factor_width=16
CONFIG.scaling_options=scaled
CONFIG.output_ordering=natural_order
CONFIG.aresetn=true
CONFIG.number_of_stages_using_block_ram_for_data_and_phase_factors=3
```

Observed ports:

```text
aclk
aresetn
s_axis_config_tdata/tvalid/tready
s_axis_data_tdata/tvalid/tready/tlast
m_axis_data_tdata/tvalid/tready/tlast
m_axis_status_tdata/tvalid/tready
event_* status ports
```

Promoted MCP recipe:

```text
recipes/ip/xfft/fixed_1024_stream_16bit_natural_order.json
```

## FIR Compiler Hilbert Recipe

Validated one-shot Tcl:

```tcl
create_ip -name fir_compiler -vendor xilinx.com -library ip -version 7.2 -module_name fir_hilbert_16s
set fir_ip [get_ips fir_hilbert_16s]
set_property -dict [list \
    CONFIG.Filter_Type {Hilbert} \
    CONFIG.CoefficientSource {Vector} \
    CONFIG.CoefficientVector {-3,0,-5,0,-9,0,-17,0,-36,0,-111,0,111,0,36,0,17,0,9,0,5,0,3} \
    CONFIG.Coefficient_Width {16} \
    CONFIG.Coefficient_Sign {Signed} \
    CONFIG.Coefficient_Fractional_Bits {0} \
    CONFIG.Data_Width {16} \
    CONFIG.Data_Sign {Signed} \
    CONFIG.Data_Fractional_Bits {0} \
    CONFIG.Output_Rounding_Mode {Full_Precision} \
    CONFIG.RateSpecification {Frequency_Specification} \
    CONFIG.Sample_Frequency {50.0} \
    CONFIG.Clock_Frequency {100.0} \
    CONFIG.Coefficient_Reload {false} \
    CONFIG.Has_ACLKEN {false} \
    CONFIG.Has_ARESETn {true} \
    CONFIG.M_DATA_Has_TREADY {false} \
    CONFIG.DATA_Has_TLAST {Not_Required} \
] $fir_ip
generate_target all $fir_ip
```

Important final properties:

```text
CONFIG.Filter_Type=Hilbert
CONFIG.Coefficient_Structure=Hilbert
CONFIG.CoefficientVector=-3,0,-5,0,-9,0,-17,0,-36,0,-111,0,111,0,36,0,17,0,9,0,5,0,3
CONFIG.Data_Width=16
CONFIG.Output_Rounding_Mode=Full_Precision
CONFIG.Output_Width=25
CONFIG.ColumnConfig=3
```

Vivado warning learned:

```text
An attempt to modify disabled parameter 'Output_Width' from '25' to '24' has been ignored.
```

So for this Hilbert branch, the Agent should not force `CONFIG.Output_Width` unless the selected rounding/precision branch makes it editable. In this validated recipe, omit `Output_Width` from input config and record the final value from Vivado.

Observed ports:

```text
aclk
aresetn
s_axis_data_tdata/tvalid/tready
m_axis_data_tdata/tvalid
```

Promoted MCP recipe:

```text
recipes/ip/fir_compiler/hilbert_23tap_16bit_static.json
```

## Workflow Lesson

This test confirms that the progressive GUI setting problem is not an execution problem. Vivado accepts one-shot `set_property -dict` for both tested complex DSP IPs.

The real hard part is schema and branch knowledge:

- `get_ipdefs` is reliable for locating VLNV, Product Guide, and `component.xml`.
- `component.xml` is reliable for static parameter names, defaults, `choiceRef` enums, and ranges.
- `create_ip + list_property/report_property` is still required to confirm actual properties for the current Vivado version and target part.
- `generate_target all` is the gate that proves the selected branch and parameter combination is legal.
- Final properties must be captured because some requested parameters are derived or disabled in a branch.
