from __future__ import annotations

import json
import re
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .tcl_runner import run_vivado_batch


SEP = "\x1f"
PARAM_RE = re.compile(r"ipgui::add_param\s+.*?-name\s+([A-Za-z0-9_]+)")
DISPLAY_RE = re.compile(r"set_property\s+display_name\s+\{?([^}\n]+)\}?\s+\$([A-Za-z0-9_]+)")
TOOLTIP_RE = re.compile(r"set_property\s+tooltip\s+\{?([^}\n]+)\}?\s+\$([A-Za-z0-9_]+)")


def as_posix(path: str | Path) -> str:
    return str(path).replace("\\", "/")


def ip_root(vivado_root: str | Path) -> Path:
    return Path(vivado_root) / "data" / "ip" / "xilinx"


def ip_dirs(vivado_root: str | Path) -> list[Path]:
    root = ip_root(vivado_root)
    return [p for p in root.iterdir() if p.is_dir()] if root.exists() else []


def parse_ip_dir_name(path: Path) -> tuple[str, str]:
    match = re.match(r"(.+)_v(\d+_\d+)$", path.name)
    if match:
        return match.group(1), match.group(2).replace("_", ".")
    return path.name, ""


def ip_find(vivado_root: str, keyword: str) -> dict[str, Any]:
    needle = keyword.lower()
    matches = []
    for path in ip_dirs(vivado_root):
        ip_name, version = parse_ip_dir_name(path)
        score = 0
        if ip_name.lower() == needle:
            score = 100
        elif ip_name.lower().startswith(needle):
            score = 80
        elif needle in ip_name.lower():
            score = 50
        elif needle in path.name.lower():
            score = 20
        if score == 0:
            continue
        matches.append(
            {
                "score": score,
                "ip_name": ip_name,
                "version": version,
                "vlnv": f"xilinx.com:ip:{ip_name}:{version}" if version else f"xilinx.com:ip:{ip_name}:*",
                "directory": str(path),
                "xgui_files": [str(p) for p in sorted((path / "xgui").glob("*.tcl"))],
                "component_xml": str(path / "component.xml") if (path / "component.xml").exists() else None,
            }
        )
    matches.sort(key=lambda item: (-item["score"], item["ip_name"]))
    return {"vivado_root": vivado_root, "keyword": keyword, "matches": matches}


def ipdef_info_tcl(part: str, vlnv: str, out_dir: Path) -> str:
    return f"""
set out_dir "{as_posix(out_dir)}"
set sep "\\x1f"
file mkdir $out_dir
create_project ipdef_project [file join $out_dir ipdef_project] -part {tcl_quote(part)} -force
set fp [open [file join $out_dir ipdef.txt] w]
set ipdefs [get_ipdefs -quiet {tcl_quote(vlnv)}]
if {{[llength $ipdefs] == 0}} {{
  puts $fp "ERROR${{sep}}No IP definition matched {vlnv}"
}} else {{
  set ipdef [lindex $ipdefs 0]
  foreach prop [list VLNV NAME DISPLAY_NAME VERSION PRODUCT_GUIDE XML_FILE_NAME SUPPORTED_FAMILIES SUPPORTED_PARTS] {{
    if {{[catch {{set value [get_property $prop $ipdef]}} err]}} {{
      set value ""
    }}
    puts $fp "${{prop}}${{sep}}$value"
  }}
}}
close $fp
close_project
"""


def vivado_ipdef_info(vivado: str, part: str, vlnv: str | None = None, ip_name: str | None = None, version: str | None = None, timeout: int = 300) -> dict[str, Any]:
    """Return get_ipdefs metadata for one IP definition.

    This is the L0 catalog-index layer. It intentionally does not instantiate
    the IP or report CONFIG.*; use component.xml/xgui parsing and
    create_ip/report_property for the later layers.
    """
    if not vlnv:
        if not ip_name or not version:
            return {"status": "failed", "error": "Provide either vlnv or both ip_name and version."}
        vlnv = f"xilinx.com:ip:{ip_name}:{version}"
    with tempfile.TemporaryDirectory(prefix="vivado_ipdef_") as tmp:
        work = Path(tmp)
        result = run_vivado(vivado, ipdef_info_tcl(part, vlnv, work), work, timeout)
        info = {}
        error = None
        for line in (work / "ipdef.txt").read_text(encoding="utf-8", errors="replace").splitlines() if (work / "ipdef.txt").exists() else []:
            if SEP not in line:
                continue
            key, value = line.split(SEP, 1)
            if key == "ERROR":
                error = value
            else:
                info[key] = value
        status = "ok" if result["returncode"] == 0 and not error and info else "failed"
        payload: dict[str, Any] = {
            "status": status,
            "returncode": result["returncode"],
            "vivado": vivado,
            "part": part,
            "query_vlnv": vlnv,
            "ipdef": info,
            "stdout_tail": result["stdout"][-8000:],
        }
        if error:
            payload["error"] = error
        return payload


def find_ip_dir(vivado_root: str, ip_name: str) -> Path:
    matches = [p for p in ip_dirs(vivado_root) if parse_ip_dir_name(p)[0] == ip_name or p.name == ip_name]
    if not matches:
        raise FileNotFoundError(f"IP {ip_name!r} not found under {ip_root(vivado_root)}")
    return sorted(matches)[-1]


def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1]


def parse_component_xml(ip_dir: Path) -> dict[str, dict[str, Any]]:
    xml_path = ip_dir / "component.xml"
    if not xml_path.exists():
        return {}
    root = ET.parse(xml_path).getroot()
    choices: dict[str, list[str]] = {}
    for choice in root.iter():
        if strip_ns(choice.tag) != "choice":
            continue
        choice_name = None
        enumerations: list[str] = []
        for child in choice:
            local = strip_ns(child.tag)
            if local == "name":
                choice_name = (child.text or "").strip()
            elif local == "enumeration":
                enumerations.append((child.text or "").strip())
        if choice_name:
            choices[choice_name] = enumerations
    params: dict[str, dict[str, Any]] = {}
    for parameter in root.iter():
        if strip_ns(parameter.tag) != "parameter":
            continue
        name = None
        value = None
        attrs: dict[str, str] = {}
        for child in parameter:
            local = strip_ns(child.tag)
            if local == "name":
                name = (child.text or "").strip()
            elif local == "value":
                value = (child.text or "").strip()
                attrs.update({strip_ns(k): v for k, v in child.attrib.items()})
        if name:
            item: dict[str, Any] = {
                "name": name,
                "config_key": f"CONFIG.{name}",
                "default": value,
                "component_value_attrs": attrs,
            }
            choice_ref = attrs.get("choiceRef")
            if choice_ref:
                item["choice_ref"] = choice_ref
                item["legal_values"] = choices.get(choice_ref, [])
            minimum = attrs.get("minimum")
            maximum = attrs.get("maximum")
            if minimum is not None or maximum is not None:
                item["range"] = {"min": minimum, "max": maximum, "type": attrs.get("rangeType")}
            if attrs.get("format"):
                item["value_type"] = attrs["format"]
            params[name] = item
    return params


def parse_xgui(ip_dir: Path) -> dict[str, dict[str, Any]]:
    params: dict[str, dict[str, Any]] = {}
    for tcl in sorted((ip_dir / "xgui").glob("*.tcl")):
        text = tcl.read_text(encoding="utf-8", errors="ignore")
        for match in PARAM_RE.finditer(text):
            name = match.group(1)
            params.setdefault(name, {"name": name, "config_key": f"CONFIG.{name}", "xgui_files": []})
            params[name]["xgui_files"].append(str(tcl))
        for match in DISPLAY_RE.finditer(text):
            display, var = match.groups()
            if var in params:
                params[var]["display_name"] = display.strip().strip('"')
        for match in TOOLTIP_RE.finditer(text):
            tooltip, var = match.groups()
            if var in params:
                params[var]["tooltip"] = tooltip.strip().strip('"')
    return params


def ip_gui_params(vivado_root: str, ip_name: str) -> dict[str, Any]:
    path = find_ip_dir(vivado_root, ip_name)
    xgui = parse_xgui(path)
    component = parse_component_xml(path)
    params = []
    for name in sorted(set(xgui) | set(component)):
        item = {"name": name, "config_key": f"CONFIG.{name}", "xgui_seen": name in xgui, "component_seen": name in component}
        item.update(component.get(name, {}))
        item.update(xgui.get(name, {}))
        if "xgui_files" in item:
            item["xgui_files"] = sorted(set(item["xgui_files"]))
        params.append(item)
    parsed_name, version = parse_ip_dir_name(path)
    return {
        "ip_name": parsed_name,
        "version": version,
        "vlnv": f"xilinx.com:ip:{parsed_name}:{version}" if version else f"xilinx.com:ip:{parsed_name}:*",
        "ip_dir": str(path),
        "param_count": len(params),
        "params": params,
    }


def tcl_quote(value: Any) -> str:
    if isinstance(value, bool):
        value = "true" if value else "false"
    return "{" + str(value).replace("\\", "/").replace("}", "\\}") + "}"


def config_pairs(config: dict[str, Any]) -> str:
    lines = []
    for key, value in config.items():
        full_key = key if key.startswith("CONFIG.") else f"CONFIG.{key}"
        lines.append(f"  {full_key} {tcl_quote(value)} \\")
    return "\n".join(lines)


def run_vivado(vivado: str, tcl: str, work: Path, timeout: int) -> dict[str, Any]:
    result = run_vivado_batch(vivado, tcl, work, "ip_probe", timeout)
    return {
        "returncode": result["returncode"],
        "stdout": result["stdout"],
        "tcl": result["tcl"],
        "stdout_log": result.get("stdout_log"),
        "diagnostics": result.get("diagnostics", {}),
    }


def probe_tcl(part: str, ip_name: str, module_name: str, out_dir: Path, config: dict[str, Any] | None = None) -> str:
    set_block = ""
    if config:
        set_block = "set_property -dict [list \\\n" + config_pairs(config) + "\n] $ip_obj"
    return f"""
set out_dir "{as_posix(out_dir)}"
set sep "\\x1f"
file mkdir $out_dir
create_project probe_project [file join $out_dir probe_project] -part {tcl_quote(part)} -force
create_ip -name {tcl_quote(ip_name)} -vendor xilinx.com -library ip -module_name {tcl_quote(module_name)}
set ip_obj [get_ips {module_name}]
{set_block}
generate_target all $ip_obj
export_ip_user_files -of_objects $ip_obj -no_script -sync -force -quiet
set fp [open [file join $out_dir properties.txt] w]
foreach prop [lsort [list_property $ip_obj]] {{
  if {{[string match CONFIG.* $prop]}} {{
    puts $fp "${{prop}}${{sep}}[get_property $prop $ip_obj]"
  }}
}}
close $fp
set fp [open [file join $out_dir files.txt] w]
foreach f [lsort [get_files -quiet -of_objects $ip_obj]] {{
  puts $fp $f
}}
close $fp
close_project
"""


def read_properties(path: Path) -> dict[str, str]:
    props: dict[str, str] = {}
    if not path.exists():
        return props
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if SEP in line:
            key, value = line.split(SEP, 1)
            props[key] = value
    return props


def read_files(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]


def parse_ports_from_text(text: str) -> list[str]:
    ports: set[str] = set()
    match = re.search(r"module\s+\w+\s*\((.*?)\);", text, re.S)
    if match:
        for line in match.group(1).splitlines():
            line = line.split("//", 1)[0].strip().rstrip(",")
            if not line:
                continue
            ports.add(line.split()[-1].split("[")[-1].split("]")[-1])
    entity = re.search(r"entity\s+\w+\s+is\s+port\s*\((.*?)\);\s*end", text, re.S | re.I)
    if entity:
        for line in entity.group(1).splitlines():
            line = line.split("--", 1)[0].strip().rstrip(";")
            if ":" in line:
                ports.add(line.split(":", 1)[0].strip())
    return sorted(p for p in ports if p)


def collect_ports(files: list[str]) -> list[str]:
    ports: set[str] = set()
    for file_name in files:
        path = Path(file_name)
        if path.suffix.lower() not in {".v", ".vh", ".vhd", ".vhdl", ".veo", ".vho"} or not path.exists():
            continue
        ports.update(parse_ports_from_text(path.read_text(encoding="utf-8", errors="ignore")))
    return sorted(ports)


def ip_probe_defaults(vivado: str, part: str, ip_name: str, module_name: str | None = None, timeout: int = 900) -> dict[str, Any]:
    module = module_name or f"probe_{ip_name}_{uuid.uuid4().hex[:8]}"
    with tempfile.TemporaryDirectory(prefix="vivado_ip_probe_") as tmp:
        work = Path(tmp)
        result = run_vivado(vivado, probe_tcl(part, ip_name, module, work), work, timeout)
        props = read_properties(work / "properties.txt")
        files = read_files(work / "files.txt")
        return {
            "status": "ok" if result["returncode"] == 0 else "failed",
            "returncode": result["returncode"],
            "vivado": vivado,
            "part": part,
            "ip_name": ip_name,
            "module_name": module,
            "properties": props,
            "files": files,
            "ports": collect_ports(files),
            "stdout_tail": result["stdout"][-8000:],
        }


def audit_defaults(defaults: dict[str, Any], final: dict[str, Any], expected_absent_ports: list[str] | None = None, ports: list[str] | None = None) -> dict[str, Any]:
    changes = {k: {"default": defaults.get(k), "final": v} for k, v in sorted(final.items()) if defaults.get(k) != v}
    resolved = []
    if changes.get("CONFIG.Has_Phase_Out", {}).get("default") == "true" and changes["CONFIG.Has_Phase_Out"]["final"] == "false":
        resolved.append({"key": "CONFIG.Has_Phase_Out", "reason": "disabled default phase output ports"})
    unexpected = []
    for needle in expected_absent_ports or []:
        unexpected.extend([p for p in ports or [] if needle in p])
    return {"status": "ok" if not unexpected else "hazard", "changes": changes, "resolved_hazards": resolved, "unexpected_ports": unexpected}


def ip_validate_config(
    vivado: str,
    part: str,
    ip_name: str,
    module_name: str,
    config: dict[str, Any],
    defaults: dict[str, Any] | None = None,
    expected_absent_ports: list[str] | None = None,
    timeout: int = 900,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="vivado_ip_validate_") as tmp:
        work = Path(tmp)
        result = run_vivado(vivado, probe_tcl(part, ip_name, module_name, work, config), work, timeout)
        props = read_properties(work / "properties.txt")
        files = read_files(work / "files.txt")
        ports = collect_ports(files)
        payload: dict[str, Any] = {
            "status": "ok" if result["returncode"] == 0 else "failed",
            "returncode": result["returncode"],
            "vivado": vivado,
            "part": part,
            "ip_name": ip_name,
            "module_name": module_name,
            "properties": props,
            "files": files,
            "ports": ports,
            "stdout_tail": result["stdout"][-12000:],
        }
        if defaults is not None:
            payload["audit"] = audit_defaults(defaults, props, expected_absent_ports, ports)
        return payload


def ip_generate_tcl(ip_name: str, module_name: str, config: dict[str, Any], version: str | None = None) -> dict[str, str]:
    args = f"-name {tcl_quote(ip_name)} -vendor xilinx.com -library ip"
    if version:
        args += f" -version {version}"
    text = "\n".join(
        [
            f"create_ip {args} -module_name {tcl_quote(module_name)}",
            f"set ip_obj [get_ips {tcl_quote(module_name)}]",
            "set_property -dict [list \\",
            config_pairs(config),
            "] $ip_obj",
            "generate_target all $ip_obj",
            "",
        ]
    )
    return {"tcl": text}


def dump_json(data: Any, out: str | None = None) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if out:
        path = Path(out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    print(text)
