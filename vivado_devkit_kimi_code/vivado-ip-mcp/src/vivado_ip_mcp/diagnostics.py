from __future__ import annotations


def classify_vivado_failure(stdout: str) -> str:
    text = (stdout or "").lower()
    if "no hardware device matched" in text or "no hw devices" in text or "no devices" in text:
        return "no_device"
    if "no hardware target" in text or "open_hw_target" in text and "failed" in text:
        return "no_target"
    if "connect_hw_server" in text and ("failed" in text or "error" in text):
        return "hw_server_connect_failed"
    if "no ila cores found" in text:
        return "no_ila"
    if "probe not found" in text or "vio probe not found" in text:
        return "probe_not_found"
    if "vio core not found" in text:
        return "vio_not_found"
    if "ila core not found" in text:
        return "ila_not_found"
    if "timeout" in text or "timed out" in text:
        return "timeout"
    if "exception_access_violation" in text or "abnormal program termination" in text:
        return "vivado_crash"
    if not text.strip():
        return "empty_stdout"
    return "vivado_failed"
