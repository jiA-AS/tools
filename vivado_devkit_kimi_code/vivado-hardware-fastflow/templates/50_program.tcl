set bit_path "${bit_path}"
set ltx_path "${ltx_path}"
set device_filter "${device_filter}"
puts "FASTFLOW_ROUTE program"
if {![file exists $bit_path]} {
  error "Bitstream not found: $bit_path"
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
    error "device_filter '$device_filter' matched multiple devices ($matched). Refine the filter to avoid programming the wrong board."
  }
  set dev $matched
} else {
  if {[llength $devs] > 1} {
    error "Multiple hardware devices visible ($devs) and no program.device_filter set in handoff. Refusing to guess a target; set device_filter (e.g. '*xc7*' or the part name) to select one explicitly."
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
if {$ltx_path ne "" && [file exists $ltx_path]} {
  set_property PROBES.FILE $ltx_path $dev
}
program_hw_devices $dev
puts "Programmed hardware device: $dev"
close_hw_manager
