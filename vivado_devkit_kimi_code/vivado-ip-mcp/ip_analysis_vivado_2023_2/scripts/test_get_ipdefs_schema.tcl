set out_dir "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/GetIpdefs_SchemaTest/results"
set project_dir "E:/CODE_storage/FPGA_Xilinx/IP_Analysis_Vivado_2023_2/GetIpdefs_SchemaTest/project"
set project_name "GetIpdefs_SchemaTest"
set project_file [file join $project_dir "$project_name.xpr"]
set part_name "xc7a75tfgg484-2"
file mkdir $out_dir

if {[file exists $project_file]} {
  open_project $project_file
} else {
  create_project $project_name $project_dir -part $part_name
}

proc probe_ipdef {vlnv out_dir} {
  set safe_name [string map {":" "_" "." "_"} $vlnv]
  set ipdefs [get_ipdefs -all $vlnv]
  if {[llength $ipdefs] == 0} {
    puts "IPDEF_NOT_FOUND $vlnv"
    return
  }
  set ipdef [lindex $ipdefs 0]

  set report_file [file join $out_dir "${safe_name}_report_property_all.txt"]
  report_property -all $ipdef -file $report_file -quiet

  set list_file [file join $out_dir "${safe_name}_list_property_all.txt"]
  set fp [open $list_file w]
  puts $fp "property\tvalue"
  foreach prop [lsort [list_property $ipdef]] {
    set value ""
    if {[catch {set value [get_property $prop $ipdef]} err]} {
      set value "<ERROR:$err>"
    }
    puts $fp "$prop\t$value"
  }
  close $fp

  puts "IPDEF_PROBE_OK $vlnv"
  puts "REPORT $report_file"
  puts "LIST $list_file"
}

probe_ipdef "xilinx.com:ip:c_addsub:12.0" $out_dir
probe_ipdef "xilinx.com:ip:clk_wiz:6.0" $out_dir
close_project
puts "GET_IPDEFS_SCHEMA_TEST_DONE=$out_dir"
