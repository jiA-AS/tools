set project_dir "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ClkWiz_ProjectProbe"
set project_name "ClkWiz_ProjectProbe"
set project_file [file join $project_dir "$project_name.xpr"]
set part_name "xc7a75tfgg484-2"
set module_name "clk_wiz_50in_50_100out"
set out_dir [file join $project_dir "ip_probe_results"]
file mkdir $out_dir

if {[file exists $project_file]} {
  open_project $project_file
} else {
  create_project $project_name $project_dir -part $part_name
}

if {[llength [get_ips -quiet $module_name]] == 0} {
  create_ip -name clk_wiz -vendor xilinx.com -library ip -version 6.0 -module_name $module_name
}

set ip_obj [get_ips $module_name]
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
] $ip_obj

generate_target all $ip_obj
export_ip_user_files -of_objects $ip_obj -no_script -sync -force -quiet
update_compile_order -fileset sources_1

set fp [open [file join $out_dir "clk_wiz_project_probe.tsv"] w]
puts $fp "key\tvalue"
foreach prop [list \
  CONFIG.PRIMITIVE \
  CONFIG.PRIM_IN_FREQ \
  CONFIG.PRIM_IN_TIMEPERIOD \
  CONFIG.CLKIN1_JITTER_PS \
  CONFIG.CLKOUT1_USED \
  CONFIG.CLKOUT2_USED \
  CONFIG.NUM_OUT_CLKS \
  CONFIG.PRIMARY_PORT \
  CONFIG.CLK_OUT1_PORT \
  CONFIG.CLK_OUT2_PORT \
  CONFIG.CLKOUT1_REQUESTED_OUT_FREQ \
  CONFIG.CLKOUT1_REQUESTED_PHASE \
  CONFIG.CLKOUT1_REQUESTED_DUTY_CYCLE \
  CONFIG.CLKOUT2_REQUESTED_OUT_FREQ \
  CONFIG.CLKOUT2_REQUESTED_PHASE \
  CONFIG.CLKOUT2_REQUESTED_DUTY_CYCLE \
  CONFIG.USE_RESET \
  CONFIG.USE_LOCKED \
  CONFIG.RESET_TYPE \
] {
  puts $fp "$prop\t[get_property $prop $ip_obj]"
}
close $fp

set fp [open [file join $out_dir "clk_wiz_project_ports.txt"] w]
foreach f [lsort [get_files -quiet -of_objects $ip_obj]] {
  if {[regexp {(\.v|\.vhd|\.veo|\.vho)$} $f]} {
    puts $fp $f
  }
}
close $fp

close_project
puts "PROJECT_PROBE_DONE=$project_file"
puts "PROJECT_PROBE_RESULT=[file join $out_dir clk_wiz_project_probe.tsv]"
