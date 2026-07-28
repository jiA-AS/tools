set bit_path "${bit_path}"
set ltx_path "${ltx_path}"
set capture_dir "${capture_dir}"
file mkdir $capture_dir
puts "FASTFLOW_ROUTE capture_ila"
if {![file exists $bit_path]} {
  error "Bitstream not found: $bit_path"
}
if {$ltx_path eq "" || ![file exists $ltx_path]} {
  error "LTX probes file is required for ILA capture"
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
set_property PROBES.FILE $ltx_path $dev
program_hw_devices $dev
refresh_hw_device $dev
set ila [lindex [get_hw_ilas] 0]
if {$ila eq ""} {
  error "No ILA core found"
}
run_hw_ila $ila
wait_on_hw_ila $ila
set data [upload_hw_ila_data $ila]
write_hw_ila_data -force [file join $capture_dir capture_ila.ila] $data
puts "ILA capture written to $capture_dir"
close_hw_manager
