set project_path "${project_path}"
puts "FASTFLOW_ROUTE env_check"
puts "Vivado version: [version]"
if {![file exists $project_path]} {
  error "Project not found: $project_path"
}
open_project $project_path
puts "Project: [current_project]"
puts "Part: [get_property PART [current_project]]"
puts "Board part: [get_property BOARD_PART [current_project]]"
puts "Top: [get_property top [current_fileset]]"
puts "Synthesis runs: [get_runs synth*]"
puts "Implementation runs: [get_runs impl*]"
close_project
