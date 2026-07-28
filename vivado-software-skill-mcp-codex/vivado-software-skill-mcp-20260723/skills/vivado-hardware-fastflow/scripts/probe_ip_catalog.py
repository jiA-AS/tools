#!/usr/bin/env python3
"""Generate a Tcl probe for local Vivado IP Catalog inspection."""

from __future__ import annotations

import argparse
from pathlib import Path


TEMPLATE = r'''set out_dir "{out_dir}"
set part "{part}"
set ip_names [list {ip_names}]
file mkdir $out_dir

puts "FASTFLOW_ROUTE ip_catalog_probe"
create_project -in_memory -part $part

set fp [open [file join $out_dir ipdefs.txt] w]
foreach ipdef [lsort [get_ipdefs -all]] {{
  puts $fp $ipdef
}}
close $fp

foreach name $ip_names {{
  set module_name "probe_$name"
  set latest_vlnv "xilinx.com:ip:$name:*"
  set result [catch {{create_ip -vlnv $latest_vlnv -module_name $module_name}} msg]
  set fp [open [file join $out_dir "$name.properties.txt"] w]
  puts $fp "latest_vlnv_request=$latest_vlnv"
  puts $fp "create_ip_status=$result"
  puts $fp "create_ip_result=$msg"
  if {{$result == 0 && [llength [get_ips -quiet $module_name]] > 0}} {{
    foreach prop [lsort [list_property [get_ips $module_name]]] {{
      set value ""
      catch {{set value [get_property $prop [get_ips $module_name]]}}
      puts $fp "$prop=$value"
    }}
  }}
  close $fp
}}

close_project
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-tcl", required=True, type=Path)
    parser.add_argument("--probe-dir", required=True)
    parser.add_argument("--part", required=True)
    parser.add_argument("--ip", action="append", required=True)
    args = parser.parse_args()

    ip_names = " ".join(args.ip)
    text = TEMPLATE.format(out_dir=args.probe_dir.replace("\\", "/"), part=args.part, ip_names=ip_names)
    args.out_tcl.parent.mkdir(parents=True, exist_ok=True)
    args.out_tcl.write_text(text, encoding="utf-8", newline="\n")
    print(args.out_tcl)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
