"""Pure-Python VCD (Value Change Dump) parser for rendering interactive web waveforms."""

import os
import re
from typing import Any, Dict, List, Optional


def find_vcd_path(sim_dir: str, module_name: str, tb_path: Optional[str] = None) -> str:
    """Locate the generated .vcd file from testbench $dumpfile or module_name."""
    if tb_path and os.path.exists(tb_path):
        try:
            with open(tb_path, "r", encoding="utf-8", errors="replace") as f:
                tb_text = f.read()
            m = re.search(r'\$dumpfile\s*\(\s*"([^"]+)"\s*\)', tb_text)
            if m:
                candidate = m.group(1)
                if not os.path.isabs(candidate):
                    candidate = os.path.join(sim_dir, candidate)
                if os.path.exists(candidate):
                    return candidate
        except Exception:
            pass

    for name in (f"{module_name}.vcd", f"tb_{module_name}.vcd"):
        candidate = os.path.join(sim_dir, name)
        if os.path.exists(candidate):
            return candidate
    return ""


def parse_vcd(vcd_path: str, max_signals: int = 32, max_transitions: int = 2000) -> Dict[str, Any]:
    """
    Parse a VCD file into JSON-serializable waveform data:
      {
        "timescale": "1ns",
        "end_time": 100,
        "signals": [{"id": "...", "name": "clk", "width": 1, "transitions": [[0, "0"], [5, "1"], ...]}]
      }
    """
    if not vcd_path or not os.path.exists(vcd_path):
        return {"timescale": "1ns", "end_time": 0, "signals": []}

    timescale = "1ns"
    id_to_sig: Dict[str, Dict[str, Any]] = {}
    ordered_ids: List[str] = []
    scope_stack: List[str] = []
    in_header = True
    current_time = 0
    end_time = 0

    with open(vcd_path, "r", encoding="utf-8", errors="replace") as f:
        raw_lines = f.read().splitlines()

    i = 0
    n = len(raw_lines)
    while i < n:
        line = raw_lines[i].strip()
        i += 1
        if not line:
            continue

        if in_header:
            if line.startswith("$timescale"):
                parts = [line]
                while "$end" not in parts[-1] and i < n:
                    parts.append(raw_lines[i].strip())
                    i += 1
                ts_text = " ".join(parts)
                ts_text = ts_text.replace("$timescale", "").replace("$end", "").strip()
                if ts_text:
                    timescale = ts_text
            elif line.startswith("$scope"):
                toks = line.split()
                if len(toks) >= 3:
                    scope_stack.append(toks[2])
            elif line.startswith("$upscope"):
                if scope_stack:
                    scope_stack.pop()
            elif line.startswith("$var"):
                # $var wire 1 ! clk $end  or  $var reg 4 " count [3:0] $end
                toks = line.split()
                if len(toks) >= 5:
                    try:
                        width = int(toks[2])
                    except ValueError:
                        width = 1
                    var_id = toks[3]
                    var_name = toks[4]
                    bit_sel = toks[5] if len(toks) >= 6 and toks[5] != "$end" else ""
                    if var_id not in id_to_sig:
                        id_to_sig[var_id] = {
                            "id": var_id,
                            "name": var_name,
                            "bit_sel": bit_sel,
                            "scope": ".".join(scope_stack),
                            "width": width,
                            "transitions": [],
                        }
                        ordered_ids.append(var_id)
            elif line.startswith("$enddefinitions"):
                in_header = False
            continue

        # Value change section
        if line.startswith("#"):
            try:
                current_time = int(line[1:].strip())
                if current_time > end_time:
                    end_time = current_time
            except ValueError:
                pass
        elif line.startswith("$"):
            # Skip $dumpvars, $end, $comment, etc.
            continue
        elif line[0] in ("0", "1", "x", "X", "z", "Z"):
            val = line[0].lower()
            var_id = line[1:].strip()
            sig = id_to_sig.get(var_id)
            if sig and len(sig["transitions"]) < max_transitions:
                trans = sig["transitions"]
                if not trans or trans[-1][1] != val:
                    trans.append([current_time, val])
        elif line[0] in ("b", "B", "r", "R"):
            parts = line.split(None, 1)
            if len(parts) == 2:
                val = parts[0][1:].lower()
                var_id = parts[1].strip()
                sig = id_to_sig.get(var_id)
                if sig and len(sig["transitions"]) < max_transitions:
                    trans = sig["transitions"]
                    if not trans or trans[-1][1] != val:
                        trans.append([current_time, val])

    skip_names = {"total_tests", "passed_tests", "failed_tests", "errors", "i", "j", "k"}
    raw_signals = [id_to_sig[vid] for vid in ordered_ids if id_to_sig[vid]["transitions"]]

    # Prefer bus signals over 1-bit exploded slices, and deduplicate by (name, width)
    bus_names = {s["name"] for s in raw_signals if s["width"] > 1}
    seen_keys = set()
    signals: List[Dict[str, Any]] = []
    for s in raw_signals:
        if s["name"] in skip_names:
            continue
        if s["width"] == 1 and s["name"] in bus_names and re.match(r"^\[\d+\]$", s.get("bit_sel", "")):
            continue
        disp_name = f"{s['name']}{s['bit_sel']}" if s.get("bit_sel") and ":" in s["bit_sel"] else s["name"]
        key = (disp_name, s["width"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        signals.append({
            "id": s["id"],
            "name": disp_name,
            "width": s["width"],
            "transitions": s["transitions"],
        })
        if len(signals) >= max_signals:
            break
    if end_time == 0 and signals:
        end_time = max(
            (s["transitions"][-1][0] for s in signals if s["transitions"]),
            default=10,
        )
    if end_time == 0:
        end_time = 10

    return {
        "timescale": timescale,
        "end_time": end_time,
        "signals": signals,
    }
