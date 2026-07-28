set project_dir "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/ReportProperty_Test"
set project_name "ReportProperty_Test"
set project_file [file join $project_dir "$project_name.xpr"]
set part_name "xc7a75tfgg484-2"
set out_dir [file join $project_dir "results"]
file mkdir $out_dir

if {[file exists $project_file]} {
  open_project $project_file
} else {
  create_project $project_name $project_dir -part $part_name
}

proc probe_ip {ip_name version module_name config_pairs out_dir} {
  if {[llength [get_ips -quiet $module_name]] == 0} {
    create_ip -name $ip_name -vendor xilinx.com -library ip -version $version -module_name $module_name
  }
  set ip_obj [get_ips $module_name]

  set before_file [file join $out_dir "${module_name}_before_properties.txt"]
  set fp [open $before_file w]
  foreach prop [lsort [list_property $ip_obj]] {
    if {[string match CONFIG.* $prop]} {
      puts $fp "$prop\t[get_property $prop $ip_obj]"
    }
  }
  close $fp

  set before_report [file join $out_dir "${module_name}_before_report_property.txt"]
  set old_stdout [open $before_report w]
  report_property -all $ip_obj -file $before_report -quiet

  set_property -dict $config_pairs $ip_obj
  generate_target all $ip_obj

  set after_file [file join $out_dir "${module_name}_after_properties.txt"]
  set fp [open $after_file w]
  foreach prop [lsort [list_property $ip_obj]] {
    if {[string match CONFIG.* $prop]} {
      puts $fp "$prop\t[get_property $prop $ip_obj]"
    }
  }
  close $fp

  set ports_file [file join $out_dir "${module_name}_files.txt"]
  set fp [open $ports_file w]
  foreach f [lsort [get_files -quiet -of_objects $ip_obj]] {
    puts $fp $f
  }
  close $fp

  puts "PROBE_OK $module_name"
  puts "BEFORE $before_file"
  puts "AFTER $after_file"
  puts "REPORT $before_report"
}

probe_ip c_addsub 12.0 c_addsub_report_dict [list \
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
] $out_dir

probe_ip clk_wiz 6.0 clk_wiz_report_dict [list \
  CONFIG.PRIMITIVE {MMCM} \
  CONFIG.PRIM_IN_FREQ {50.0} \
  CONFIG.PRIM_IN_TIMEPERIOD {20.0} \
  CONFIG.CLKOUT1_USED {true} \
  CONFIG.CLKOUT2_USED {true} \
  CONFIG.NUM_OUT_CLKS {2} \
  CONFIG.PRIMARY_PORT {clk_in1} \
  CONFIG.CLK_OUT1_PORT {clk_out_50m} \
  CONFIG.CLK_OUT2_PORT {clk_out_100m} \
  CONFIG.CLKOUT1_REQUESTED_OUT_FREQ {50.0} \
  CONFIG.CLKOUT2_REQUESTED_OUT_FREQ {100.0} \
  CONFIG.CLKOUT2_REQUESTED_PHASE {180.0} \
  CONFIG.USE_RESET {true} \
  CONFIG.USE_LOCKED {true} \
] $out_dir

close_project
puts "REPORT_PROPERTY_DICT_TEST_DONE=$project_file"
