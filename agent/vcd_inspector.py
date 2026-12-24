"""
Module: vcd_inspector.py
Chức năng: Phân tích file IEEE 1364 .vcd thuần Python (0 dependency ngoài, siêu nhẹ RAM)
và trích bảng delta thay đổi tín hiệu quanh thời điểm lỗi T_fail để hỗ trợ:
  1. ReflectionAgent.diagnose_error() trong agent/reflection_loop.py
  2. Hiển thị bảng delta quanh T_fail trên giao diện Web (camunda_web)
"""

import os
import re
from typing import Any, Dict, List, Optional


_TIME_PATTERNS = [
    re.compile(r"\btime\s*=\s*(\d+)", re.IGNORECASE),
    re.compile(r"\bt\s*=\s*(\d+)\s*(?:ns|ps|us|ms|s)?\b", re.IGNORECASE),
    re.compile(r"@\s*(\d+)\s*(?:ns|ps|us|ms|s)?\b", re.IGNORECASE),
    re.compile(r"\bat\s+(\d+)\s*(?:ns|ps|us|ms|s)\b", re.IGNORECASE),
]


def extract_fail_timestamp(sim_log: str) -> Optional[int]:
    """Tự động tách mốc thời gian lỗi T_fail từ log ModelSim / Icarus Verilog."""
    if not sim_log:
        return None

    # Ưu tiên dòng chứa từ khóa lỗi/mismatch
    error_lines = [
        line for line in sim_log.splitlines()
        if any(k in line.upper() for k in ("FAIL", "MISMATCH", "ERROR", "TIMEOUT", "ASSERT"))
    ]
    for pool in (error_lines, sim_log.splitlines()):
        for line in pool:
            for pat in _TIME_PATTERNS:
                m = pat.search(line)
                if m:
                    try:
                        return int(m.group(1))
                    except ValueError:
                        continue
    return None


def _parse_vcd_events(vcd_path: str, max_signals: int = 24) -> Dict[str, Any]:
    """Đọc định nghĩa tín hiệu và chuỗi sự kiện chuyển trạng thái từ file .vcd."""
    if not vcd_path or not os.path.exists(vcd_path):
        return {"timescale": "1ns", "signals": {}, "timeline": []}

    timescale = "1ns"
    id_to_name: Dict[str, str] = {}
    name_order: List[str] = []
    timeline: List[Dict[str, Any]] = []
    current_time = 0
    current_changes: Dict[str, str] = {}
    in_header = True

    def _flush_step():
        if current_changes:
            timeline.append({"time": current_time, "changes": dict(current_changes)})
            current_changes.clear()

    with open(vcd_path, "r", encoding="utf-8", errors="replace") as f:
        in_timescale = False
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue

            if in_header:
                if line.startswith("$timescale"):
                    in_timescale = True
                    inline = line.replace("$timescale", "").replace("$end", "").strip()
                    if inline:
                        timescale = inline
                        in_timescale = False
                    continue
                if in_timescale:
                    if "$end" in line:
                        inline = line.replace("$end", "").strip()
                        if inline:
                            timescale = inline
                        in_timescale = False
                    else:
                        timescale = line
                    continue
                if line.startswith("$var"):
                    parts = line.split()
                    if len(parts) >= 5:
                        sym_id = parts[3]
                        sig_name = parts[4]
                        if sym_id not in id_to_name and len(id_to_name) < max_signals:
                            id_to_name[sym_id] = sig_name
                            if sig_name not in name_order:
                                name_order.append(sig_name)
                    continue
                if line.startswith("$enddefinitions"):
                    in_header = False
                    continue
                continue

            if line.startswith("$"):
                continue

            if line.startswith("#"):
                _flush_step()
                try:
                    current_time = int(line[1:].strip())
                except ValueError:
                    pass
                continue

            # Vector change: b1010 !
            if line[0] in ("b", "B", "r", "R"):
                parts = line.split()
                if len(parts) == 2:
                    val, sym_id = parts[0], parts[1]
                    if sym_id in id_to_name:
                        current_changes[id_to_name[sym_id]] = val
                continue

            # Scalar change: 0!, 1#, x$
            if line[0] in ("0", "1", "x", "X", "z", "Z") and len(line) >= 2:
                val, sym_id = line[0], line[1:]
                if sym_id in id_to_name:
                    current_changes[id_to_name[sym_id]] = val

    _flush_step()
    return {"timescale": timescale, "signal_names": name_order, "timeline": timeline}


def format_delta_table(delta: Dict[str, Any]) -> str:
    """Chuyển kết quả inspect_vcd_delta thành bảng text ngắn gọn cho Reflection prompt."""
    events = delta.get("events") or []
    if not events:
        return ""
    ts = delta.get("timescale", "1ns")
    t_fail = delta.get("t_fail")
    header = (
        f"VCD Delta quanh T_fail={t_fail} ({ts}):"
        if t_fail is not None
        else f"VCD Delta ({len(events)} bước cuối, {ts}):"
    )
    lines = [header]
    for ev in events:
        marker = " <-- T_fail" if (t_fail is not None and ev["time"] == t_fail) else ""
        chg = ", ".join(f"{k}={v}" for k, v in ev["changes"].items())
        lines.append(f"  @{ev['time']} ({ts}): {chg}{marker}")
    return "\n".join(lines)


def inspect_vcd_delta(
    vcd_path: str,
    sim_log: str = "",
    t_fail: Optional[int] = None,
    window_steps: int = 6,
    max_signals: int = 24,
) -> Dict[str, Any]:
    """
    Trích bảng delta chuyển trạng thái tín hiệu quanh T_fail từ file .vcd.
    Nếu không xác định được T_fail từ tham số hay sim_log, mặc định lấy `window_steps`
    bước thay đổi cuối cùng trước khi kết thúc mô phỏng.
    """
    if t_fail is None and sim_log:
        t_fail = extract_fail_timestamp(sim_log)

    parsed = _parse_vcd_events(vcd_path, max_signals=max_signals)
    timeline = parsed.get("timeline", [])
    if not timeline:
        return {
            "timescale": parsed.get("timescale", "1ns"),
            "t_fail": t_fail,
            "mode": "empty",
            "signals": [],
            "events": [],
            "table_text": "",
        }

    if t_fail is not None:
        # Tìm mốc gần nhất <= T_fail
        idx = 0
        for i, ev in enumerate(timeline):
            if ev["time"] <= t_fail:
                idx = i
            else:
                break
        half = max(1, window_steps // 2)
        start = max(0, idx - half)
        end = min(len(timeline), idx + half + 1)
        selected = timeline[start:end]
        mode = "around_t_fail"
    else:
        selected = timeline[-max(1, window_steps):]
        mode = "tail_window"

    result = {
        "timescale": parsed.get("timescale", "1ns"),
        "t_fail": t_fail,
        "mode": mode,
        "signals": parsed.get("signal_names", []),
        "events": selected,
    }
    result["table_text"] = format_delta_table(result)
    return result
