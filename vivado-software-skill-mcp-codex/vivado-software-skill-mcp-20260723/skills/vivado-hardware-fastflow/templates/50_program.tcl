set bit_path "${bit_path}"
set ltx_path "${ltx_path}"
puts "FASTFLOW_ROUTE program"
if {![file exists $bit_path]} {
  error "Bitstream not found: $bit_path"
}
open_hw_manager
connect_hw_server
open_hw_target
set dev [lindex [get_hw_devices] 0]
if {$dev eq ""} {
  error "No hardware device found"
}
current_hw_device $dev
refresh_hw_device $dev
set_property PROGRAM.FILE $bit_path $dev
if {$ltx_path ne "" && [file exists $ltx_path]} {
  set_property PROBES.FILE $ltx_path $dev
}
program_hw_devices $dev
puts "Programmed hardware device: $dev"
close_hw_manager
