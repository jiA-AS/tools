set project_path "${project_path}"
set sim_top "${sim_top}"
puts "FASTFLOW_ROUTE simulate"
open_project $project_path
if {$sim_top ne ""} {
  set_property top $sim_top [get_filesets sim_1]
}
launch_simulation -mode behavioral
close_sim
close_project
