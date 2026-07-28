set bit_path "${bit_path}"
set ltx_path "${ltx_path}"
set capture_dir "${capture_dir}"
set device_filter "${device_filter}"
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
set devs [get_hw_devices]
if {$device_filter ne ""} {
  set matched [lsearch -inline -glob $devs $device_filter]
  if {$matched eq ""} {
    error "No hardware device matched device_filter '$device_filter'. Visible devices: $devs"
  }
  if {[llength $matched] > 1} {
    error "device_filter '$device_filter' matched multiple devices ($matched). Refine the filter to avoid capturing from the wrong board."
  }
  set dev $matched
} else {
  if {[llength $devs] > 1} {
    error "Multiple hardware devices visible ($devs) and no program.device_filter set in handoff. Refusing to guess a target; set device_filter to select one explicitly."
  }
  set dev [lindex $devs 0]
}
if {$dev eq ""} {
  error "No hardware device found"
}
puts "Selected hardware device: $dev (filter: '$device_filter')"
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
