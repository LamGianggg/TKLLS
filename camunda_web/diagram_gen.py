"""Generate Logic Schematic SVG (Yosys + netlistsvg) and Mermaid Block/FSM diagrams from Verilog."""

import json
import os
import re
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple

from eda_env import setup_eda_path


def _count_netlist_cells(json_path: str) -> int:
    """Count total synthesized cells across modules in a Yosys JSON netlist."""
    try:
        with open(json_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        modules = data.get("modules") or {}
        if not isinstance(modules, dict):
            return -1
        return sum(len((mod.get("cells") or {})) for mod in modules.values() if isinstance(mod, dict))
    except Exception:
        return -1


def generate_logic_svg(
    verilog_path: str,
    top_module: Optional[str] = None,
    max_gate_cells: int = 120,
) -> Tuple[str, str]:
    """
    Convert a Verilog file into a Logic Schematic SVG using Yosys + netlistsvg.
    Maps small/medium circuits down to IEEE logic gates (AND/OR/NOT/XOR/NAND/NOR/DFF)
    and automatically falls back to RTL operator blocks if gate count exceeds max_gate_cells
    or if rendering times out on low-CPU environments (e.g. Render Free).
    Returns (svg_text, error_message).
    """
    tools = setup_eda_path()
    yosys_bin = tools.get("yosys")
    netlistsvg_bin = tools.get("netlistsvg")

    if not yosys_bin:
        return "", "Yosys not found on PATH."
    if not netlistsvg_bin:
        return "", "netlistsvg not found on PATH."
    if not verilog_path or not os.path.exists(verilog_path):
        return "", f"Verilog file not found: {verilog_path}"

    def _run_rtl_yosys(base_prefix: str, rtl_json: str) -> Tuple[bool, str]:
        rtl_esc = rtl_json.replace("\\", "/")
        rtl_script = base_prefix + f'write_json "{rtl_esc}"'
        try:
            proc_rtl = subprocess.run(
                [yosys_bin, "-q", "-p", rtl_script],
                capture_output=True,
                text=True,
                timeout=35,
            )
        except subprocess.TimeoutExpired:
            return False, "Yosys RTL synthesis timed out."
        if proc_rtl.returncode != 0 or not os.path.exists(rtl_json):
            err = (proc_rtl.stderr or proc_rtl.stdout or "Yosys synthesis failed").strip()
            return False, f"Yosys error: {err[:600]}"
        return True, ""

    def _run_netlistsvg(json_path: str, svg_path: str, timeout_s: int = 25) -> Tuple[bool, str, bool]:
        try:
            proc_svg = subprocess.run(
                [netlistsvg_bin, json_path, "-o", svg_path],
                capture_output=True,
                text=True,
                timeout=timeout_s,
                shell=netlistsvg_bin.lower().endswith((".cmd", ".bat")),
            )
        except subprocess.TimeoutExpired:
            return False, f"netlistsvg timed out after {timeout_s}s.", True
        if proc_svg.returncode != 0 or not os.path.exists(svg_path):
            err = (proc_svg.stderr or proc_svg.stdout or "netlistsvg failed").strip()
            return False, f"netlistsvg error: {err[:600]}", False
        return True, "", False

    with tempfile.TemporaryDirectory() as tmpdir:
        gate_json = os.path.join(tmpdir, "gate.json")
        tech_json = os.path.join(tmpdir, "tech.json")
        rtl_json = os.path.join(tmpdir, "rtl.json")
        svg_path = os.path.join(tmpdir, "diagram.svg")

        v_path_escaped = verilog_path.replace("\\", "/")
        top_stmt = f"hierarchy -check -top {top_module}; " if top_module else ""
        base_prefix = f'read_verilog "{v_path_escaped}"; {top_stmt}proc; opt; fsm; opt; memory; opt; '

        selected_json = ""
        last_err = ""

        # Tier 1: Gate-level IEEE logic gates via techmap + abc
        gate_esc = gate_json.replace("\\", "/")
        gate_script = (
            base_prefix
            + f'techmap; opt; abc -g AND,OR,XOR,NAND,NOR,XNOR; opt_clean; write_json "{gate_esc}"'
        )
        try:
            proc_gate = subprocess.run(
                [yosys_bin, "-q", "-p", gate_script],
                capture_output=True,
                text=True,
                timeout=35,
            )
            if proc_gate.returncode == 0 and os.path.exists(gate_json):
                gate_cells = _count_netlist_cells(gate_json)
                if 0 < gate_cells <= max_gate_cells:
                    selected_json = gate_json
            else:
                last_err = (proc_gate.stderr or proc_gate.stdout or "").strip()
                # Tier 2: Only if ABC failed/unavailable, try techmap-only mapping
                tech_esc = tech_json.replace("\\", "/")
                tech_script = base_prefix + f'techmap; opt; opt_clean; write_json "{tech_esc}"'
                try:
                    proc_tech = subprocess.run(
                        [yosys_bin, "-q", "-p", tech_script],
                        capture_output=True,
                        text=True,
                        timeout=35,
                    )
                    if proc_tech.returncode == 0 and os.path.exists(tech_json):
                        tech_cells = _count_netlist_cells(tech_json)
                        if 0 < tech_cells <= max_gate_cells:
                            selected_json = tech_json
                    else:
                        last_err = (proc_tech.stderr or proc_tech.stdout or last_err).strip()
                except subprocess.TimeoutExpired:
                    last_err = "Yosys techmap timed out."
        except subprocess.TimeoutExpired:
            last_err = "Yosys gate-level mapping timed out."

        # Tier 3: Clean RTL operator-block fallback for >max_gate_cells circuits or mapping failure
        if not selected_json:
            ok_rtl, err_rtl = _run_rtl_yosys(base_prefix, rtl_json)
            if not ok_rtl:
                return "", err_rtl or last_err or "Yosys synthesis failed"
            selected_json = rtl_json

        ok_svg, err_svg, timed_out = _run_netlistsvg(selected_json, svg_path, timeout_s=25)
        if not ok_svg and selected_json != rtl_json:
            # Automatic fallback: if gate/tech SVG rendering fails or times out, retry with compact rtl.json
            ok_rtl, err_rtl = (
                (True, "") if os.path.exists(rtl_json) else _run_rtl_yosys(base_prefix, rtl_json)
            )
            if ok_rtl:
                ok_svg, err_svg, timed_out = _run_netlistsvg(rtl_json, svg_path, timeout_s=25)
            else:
                err_svg = err_rtl or err_svg

        if not ok_svg:
            if timed_out:
                return "", "SVG rendering timed out; RTL/Testbench/Waveform remain available."
            return "", err_svg

        with open(svg_path, "r", encoding="utf-8", errors="replace") as f:
            svg_text = f.read()
        return svg_text, ""


def _parse_ports_from_verilog(verilog_code: str) -> Tuple[List[str], List[str]]:
    inputs: List[str] = []
    outputs: List[str] = []
    clean = re.sub(r"//.*", "", verilog_code)
    clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)

    for match in re.finditer(
        r"\b(input|output|inout)\s+(?:wire\s+|reg\s+)?(?:\[[^\]]+\]\s*)?([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)",
        clean,
    ):
        direction = match.group(1)
        names = [n.strip() for n in match.group(2).split(",") if n.strip()]
        if direction == "input":
            for n in names:
                if n not in inputs:
                    inputs.append(n)
        else:
            for n in names:
                if n not in outputs:
                    outputs.append(n)
    return inputs, outputs


def generate_mermaid_block(verilog_code: str, module_name: str) -> str:
    """Generate a clean Mermaid flowchart LR Block Diagram from Verilog ports and logic blocks."""
    inputs, outputs = _parse_ports_from_verilog(verilog_code)
    seq_count = len(re.findall(r"\balways\s*@\s*\(\s*(?:posedge|negedge)", verilog_code))
    comb_count = len(re.findall(r"\balways\s*@\s*\(\s*\*\s*\)", verilog_code))
    assign_count = len(re.findall(r"\bassign\b", verilog_code))

    lines = ["flowchart LR"]
    lines.append(f'  subgraph MOD["Module: {module_name}"]')
    lines.append("    direction LR")
    if seq_count > 0:
        lines.append(f'    SEQ["Sequential Logic / Registers ({seq_count} always@(posedge))"]')
    if comb_count > 0 or assign_count > 0:
        lines.append(f'    COMB["Combinational Logic ({comb_count} always@*, {assign_count} assign)"]')
    if seq_count == 0 and comb_count == 0 and assign_count == 0:
        lines.append('    CORE["RTL Core Logic"]')
    if seq_count > 0 and (comb_count > 0 or assign_count > 0):
        lines.append("    COMB --> SEQ")
    lines.append("  end")

    core_target = "SEQ" if seq_count > 0 else ("COMB" if (comb_count > 0 or assign_count > 0) else "CORE")
    core_source = "COMB" if (comb_count > 0 or assign_count > 0) and seq_count == 0 else core_target

    for i, inp in enumerate(inputs[:12]):
        node_id = f"IN_{i}"
        lines.append(f'  {node_id}(["{inp}"]) --> {core_target}')

    for i, out in enumerate(outputs[:12]):
        node_id = f"OUT_{i}"
        lines.append(f'  {core_source} --> {node_id}(["{out}"])')

    return "\n".join(lines)


def _parse_verilog_int(lit: str) -> Optional[int]:
    """Parse simple Verilog integer literals (e.g. 2'b01, 2'd3, 4'hA, 0) into int."""
    s = (lit or "").strip().replace("_", "")
    m = re.fullmatch(r"(?:\d+)?'([bBdDhHoO])([0-9a-fA-F]+)", s)
    if m:
        base_map = {"b": 2, "d": 10, "h": 16, "o": 8}
        try:
            return int(m.group(2), base_map[m.group(1).lower()])
        except ValueError:
            return None
    if re.fullmatch(r"\d+", s):
        return int(s)
    return None


def _extract_case_blocks(clean: str) -> List[Tuple[str, str]]:
    """Extract balanced outer case/casex/casez (var) ... endcase blocks."""
    blocks: List[Tuple[str, str]] = []
    token_re = re.compile(r"\b(case[xz]?)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)|\b(endcase)\b")
    stack: List[Tuple[str, int]] = []
    for m in token_re.finditer(clean):
        if m.group(1):
            stack.append((m.group(2), m.end()))
        elif m.group(3) and stack:
            var_name, body_start = stack.pop()
            if not stack:
                blocks.append((var_name, clean[body_start : m.start()]))
    return blocks


def _split_top_level_case_branches(body: str) -> List[Tuple[str, str]]:
    """Split a case body into (label, branch_code) pairs ONLY at nesting depth 0."""
    nested_spans: List[Tuple[int, int]] = []
    token_re = re.compile(r"\b(case[xz]?)\b|\b(endcase)\b")
    depth = 0
    span_start = -1
    for m in token_re.finditer(body):
        if m.group(1):
            if depth == 0:
                span_start = m.start()
            depth += 1
        elif m.group(2) and depth > 0:
            depth -= 1
            if depth == 0 and span_start >= 0:
                nested_spans.append((span_start, m.end()))
                span_start = -1

    def _in_nested(pos: int) -> bool:
        return any(s <= pos < e for s, e in nested_spans)

    label_re = re.compile(
        r"(?:^|[;\n]|\bend\b|\bendcase\b)\s*([A-Za-z0-9_']+)(?:\s*,\s*[A-Za-z0-9_']+)*\s*:",
        re.MULTILINE,
    )
    labels: List[Tuple[str, int, int]] = []
    for lm in label_re.finditer(body):
        lbl_start = lm.start(1)
        if _in_nested(lbl_start):
            continue
        labels.append((lm.group(1).strip(), lm.start(), lm.end()))

    branches: List[Tuple[str, str]] = []
    for idx, (lbl, _ls, content_start) in enumerate(labels):
        if idx + 1 < len(labels):
            next_start = labels[idx + 1][1]
            content_end = next_start + 1 if body[next_start : next_start + 1] == ";" else next_start
        else:
            content_end = len(body)
        branches.append((lbl, body[content_start:content_end]))
    return branches


def generate_mermaid_fsm(verilog_code: str) -> str:
    """
    Extract FSM states and transitions from Verilog `case (state)` blocks (including nested
    `case (input)` blocks and flexible state variable names), returning a Mermaid
    `stateDiagram-v2` string (or empty string if not an FSM).
    """
    clean = re.sub(r"//.*", "", verilog_code)
    clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)

    # Collect parameter / localparam state names and numeric encodings
    state_names = set()
    val_to_state: Dict[int, str] = {}
    for m in re.finditer(r"\b(?:localparam|parameter)\b[^;]*?;", clean, flags=re.DOTALL):
        stmt = m.group(0)
        for assign_m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([0-9a-fA-F'bBdDhHoO_]+)", stmt):
            name = assign_m.group(1)
            lit = assign_m.group(2)
            state_names.add(name)
            parsed_val = _parse_verilog_int(lit)
            if parsed_val is not None and parsed_val not in val_to_state:
                val_to_state[parsed_val] = name

    case_blocks = _extract_case_blocks(clean)
    if not case_blocks:
        return ""

    known_state_vars = {
        "next_state",
        "nxt_state",
        "state_next",
        "state_n",
        "current_state",
        "curr_state",
        "present_state",
        "fsm_state",
        "state",
        "next",
        "ns",
        "cs",
        "st",
    }

    def _resolve_state_tok(tok: str) -> str:
        raw = tok.strip()
        if raw in state_names:
            return raw
        parsed = _parse_verilog_int(raw)
        if parsed is not None and parsed in val_to_state:
            return val_to_state[parsed]
        return raw

    transitions: List[Tuple[str, str]] = []
    for var_name, body in case_blocks:
        var_low = var_name.lower()
        looks_like_state_case = (var_low in known_state_vars) or ("state" in var_low) or (var_low in ("cs", "ns", "st"))
        branches = _split_top_level_case_branches(body)
        if not branches:
            continue

        target_vars = set(known_state_vars)
        if looks_like_state_case:
            target_vars.add(var_name)
        target_pattern = "|".join(sorted((re.escape(v) for v in target_vars), key=len, reverse=True))
        assign_re = re.compile(rf"\b(?:{target_pattern})\s*(?:<=|=)\s*([A-Za-z0-9_']+)\s*;")
        ternary_re = re.compile(
            rf"\b(?:{target_pattern})\s*(?:<=|=)\s*[^;]*?\?\s*([A-Za-z0-9_']+)\s*:\s*([A-Za-z0-9_']+)\s*;"
        )

        for raw_src, branch in branches:
            if raw_src == "default":
                continue
            src_state = _resolve_state_tok(raw_src)
            if not looks_like_state_case and src_state not in state_names:
                continue
            dst_tokens: List[str] = []
            for nxt_m in assign_re.finditer(branch):
                dst_tokens.append(nxt_m.group(1))
            for tern_m in ternary_re.finditer(branch):
                dst_tokens.append(tern_m.group(1))
                dst_tokens.append(tern_m.group(2))
            for raw_dst in dst_tokens:
                dst_state = _resolve_state_tok(raw_dst)
                if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", src_state):
                    continue
                if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", dst_state):
                    continue
                if not state_names or (src_state in state_names or dst_state in state_names):
                    pair = (src_state, dst_state)
                    if pair not in transitions:
                        transitions.append(pair)

    if not transitions:
        return ""

    lines = ["stateDiagram-v2"]
    first_state = transitions[0][0]
    lines.append(f"  [*] --> {first_state}")
    for src, dst in transitions[:30]:
        lines.append(f"  {src} --> {dst}")
    return "\n".join(lines)
