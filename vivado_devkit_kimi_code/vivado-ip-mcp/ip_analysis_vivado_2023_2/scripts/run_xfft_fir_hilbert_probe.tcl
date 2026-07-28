set root_dir [file normalize "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2"]
set run_stamp [clock format [clock seconds] -format "%Y%m%d_%H%M%S"]
set out_dir [file join $root_dir "xfft_fir_hilbert_$run_stamp"]
set report_dir [file join $out_dir reports]
file mkdir $report_dir

proc write_ipdef_summary {vlnv out_file} {
    set fp [open $out_file w]
    set ipdef [get_ipdefs $vlnv]
    foreach prop {VLNV NAME DISPLAY_NAME VERSION PRODUCT_GUIDE XML_FILE_NAME SUPPORTED_FAMILIES SUPPORTED_PARTS} {
        if {[catch {set value [get_property $prop $ipdef]}]} {
            set value ""
        }
        puts $fp "$prop=$value"
    }
    close $fp
}

proc write_config_properties {ip_obj out_file} {
    set fp [open $out_file w]
    foreach prop [lsort [list_property $ip_obj]] {
        if {[string match CONFIG.* $prop]} {
            puts $fp "$prop=[get_property $prop $ip_obj]"
        }
    }
    close $fp
}

proc write_generated_files {ip_obj out_file} {
    set fp [open $out_file w]
    foreach f [lsort [get_files -quiet -of_objects $ip_obj]] {
        puts $fp $f
    }
    close $fp
}

create_project ip_probe_project [file join $out_dir ip_probe_project] -part xc7a75tfgg484-2 -force

write_ipdef_summary "xilinx.com:ip:xfft:9.1" [file join $report_dir xfft_ipdef.txt]
create_ip -name xfft -vendor xilinx.com -library ip -version 9.1 -module_name xfft_1024_stream_fixed16
set xfft_ip [get_ips xfft_1024_stream_fixed16]
write_config_properties $xfft_ip [file join $report_dir xfft_defaults.txt]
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
export_ip_user_files -of_objects $xfft_ip -no_script -sync -force -quiet
write_config_properties $xfft_ip [file join $report_dir xfft_final.txt]
write_generated_files $xfft_ip [file join $report_dir xfft_files.txt]

write_ipdef_summary "xilinx.com:ip:fir_compiler:7.2" [file join $report_dir fir_compiler_ipdef.txt]
create_ip -name fir_compiler -vendor xilinx.com -library ip -version 7.2 -module_name fir_hilbert_16s
set fir_ip [get_ips fir_hilbert_16s]
write_config_properties $fir_ip [file join $report_dir fir_hilbert_defaults.txt]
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
    CONFIG.Output_Width {24} \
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
export_ip_user_files -of_objects $fir_ip -no_script -sync -force -quiet
write_config_properties $fir_ip [file join $report_dir fir_hilbert_final.txt]
write_generated_files $fir_ip [file join $report_dir fir_hilbert_files.txt]

set fp [open [file join $report_dir result.txt] w]
puts $fp "STATUS=OK"
puts $fp "OUT_DIR=$out_dir"
puts $fp "PROJECT=[file join $out_dir ip_probe_project ip_probe_project.xpr]"
puts $fp "XFFT=xilinx.com:ip:xfft:9.1"
puts $fp "FIR_HILBERT=xilinx.com:ip:fir_compiler:7.2"
close $fp

puts "MCP_RESULT_DIR=$out_dir"
puts "MCP_RESULT_REPORT_DIR=$report_dir"
close_project
