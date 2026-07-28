set project_path "${project_path}"
set synth_run "${synth_run}"
set report_dir "${report_dir}"
file mkdir $report_dir
puts "FASTFLOW_ROUTE synth"
open_project $project_path
reset_run $synth_run
launch_runs $synth_run -jobs ${jobs}
wait_on_run $synth_run
open_run $synth_run -name synth_report
report_utilization -file [file join $report_dir utilization_synth.rpt]
report_timing_summary -file [file join $report_dir timing_synth.rpt]
close_project
