set project_path "${project_path}"
set impl_run "${impl_run}"
set report_dir "${report_dir}"
file mkdir $report_dir
puts "FASTFLOW_ROUTE impl"
open_project $project_path
reset_run $impl_run
launch_runs $impl_run -jobs ${jobs}
wait_on_run $impl_run
open_run $impl_run -name impl_report
report_utilization -file [file join $report_dir utilization_impl.rpt]
report_timing_summary -file [file join $report_dir timing_impl.rpt]
close_project
