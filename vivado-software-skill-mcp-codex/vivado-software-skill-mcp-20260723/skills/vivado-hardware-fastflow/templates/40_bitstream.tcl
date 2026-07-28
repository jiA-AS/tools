set project_path "${project_path}"
set impl_run "${impl_run}"
set report_dir "${report_dir}"
file mkdir $report_dir
puts "FASTFLOW_ROUTE bitstream"
open_project $project_path
launch_runs $impl_run -to_step write_bitstream -jobs ${jobs}
wait_on_run $impl_run
open_run $impl_run -name bitstream_report
report_timing_summary -file [file join $report_dir timing_bitstream.rpt]
puts "Bitstream run complete for $impl_run"
close_project
