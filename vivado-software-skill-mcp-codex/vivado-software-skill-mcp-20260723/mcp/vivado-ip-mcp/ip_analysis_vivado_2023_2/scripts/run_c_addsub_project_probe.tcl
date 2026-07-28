set project_dir "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/CAddSub_ProjectProbe"
set project_name "CAddSub_ProjectProbe"
set project_file [file join $project_dir "$project_name.xpr"]
set part_name "xc7a75tfgg484-2"
set module_name "c_addsub_signed_add_12_13_l0"
set out_dir [file join $project_dir "ip_probe_results"]
file mkdir $out_dir

if {[file exists $project_file]} {
  open_project $project_file
} else {
  create_project $project_name $project_dir -part $part_name
}

if {[llength [get_ips -quiet $module_name]] == 0} {
  create_ip -name c_addsub -vendor xilinx.com -library ip -version 12.0 -module_name $module_name
}

set ip_obj [get_ips $module_name]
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
] $ip_obj

generate_target all $ip_obj
export_ip_user_files -of_objects $ip_obj -no_script -sync -force -quiet
update_compile_order -fileset sources_1

set fp [open [file join $out_dir "c_addsub_project_probe.tsv"] w]
puts $fp "key\tvalue"
foreach prop [list \
  CONFIG.Implementation \
  CONFIG.A_Type \
  CONFIG.B_Type \
  CONFIG.Add_Mode \
  CONFIG.A_Width \
  CONFIG.B_Width \
  CONFIG.Out_Width \
  CONFIG.Latency_Configuration \
  CONFIG.Latency \
  CONFIG.CE \
  CONFIG.C_In \
  CONFIG.C_Out \
  CONFIG.SCLR \
  CONFIG.SSET \
  CONFIG.SINIT \
  CONFIG.Bypass \
] {
  puts $fp "$prop\t[get_property $prop $ip_obj]"
}
close $fp

set fp [open [file join $out_dir "c_addsub_project_ports.txt"] w]
foreach f [lsort [get_files -quiet -of_objects $ip_obj]] {
  if {[regexp {(\.v|\.vhd|\.veo|\.vho)$} $f]} {
    puts $fp $f
  }
}
close $fp

close_project
puts "PROJECT_PROBE_DONE=$project_file"
puts "PROJECT_PROBE_RESULT=[file join $out_dir c_addsub_project_probe.tsv]"
