"""Generate Logic Schematic SVG (Yosys + netlistsvg) and Mermaid Block/FSM diagrams from Verilog."""

import os
import re
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple

from eda_env import setup_eda_path


def generate_logic_svg(verilog_path: str, top_module: Optional[str] = None) -> Tuple[str, str]:
    """
    Convert a Verilog file into a Gate/RTL Logic Schematic SVG using Yosys + netlistsvg.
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

    with tempfile.TemporaryDirectory() as tmpdir:
        json_path = os.path.join(tmpdir, "netlist.json")
        svg_path = os.path.join(tmpdir, "diagram.svg")

        v_path_escaped = verilog_path.replace("\\", "/")
        json_escaped = json_path.replace("\\", "/")

        if top_module:
            yosys_script = (
                f'read_verilog "{v_path_escaped}"; '
                f'hierarchy -check -top {top_module}; '
                f'proc; opt; fsm; opt; memory; opt; '
                f'write_json "{json_escaped}"'
            )
        else:
            yosys_script = (
                f'read_verilog "{v_path_escaped}"; '
                f'proc; opt; fsm; opt; memory; opt; '
                f'write_json "{json_escaped}"'
            )

        proc_yosys = subprocess.run(
            [yosys_bin, "-q", "-p", yosys_script],
            capture_output=True,
            text=True,
            timeout=45,
            shell=(os.name == "nt" and not yosys_bin.lower().endswith(".exe")),
        )
        if proc_yosys.returncode != 0 or not os.path.exists(json_path):
            err = (proc_yosys.stderr or proc_yosys.stdout or "Yosys synthesis failed").strip()
            return "", f"Yosys error: {err[:600]}"

        proc_svg = subprocess.run(
            [netlistsvg_bin, json_path, "-o", svg_path],
            capture_output=True,
            text=True,
            timeout=30,
            shell=(os.name == "nt" and not netlistsvg_bin.lower().endswith(".exe")),
        )
        if proc_svg.returncode != 0 or not os.path.exists(svg_path):
            err = (proc_svg.stderr or proc_svg.stdout or "netlistsvg failed").strip()
            return "", f"netlistsvg error: {err[:600]}"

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


def generate_mermaid_fsm(verilog_code: str) -> str:
    """
    Extract FSM states and transitions from Verilog `case (state)` blocks if present,
    returning a Mermaid `stateDiagram-v2` string (or empty string if not an FSM).
    """
    clean = re.sub(r"//.*", "", verilog_code)
    clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)

    # Collect parameter / localparam state names
    state_names = set()
    for m in re.finditer(r"\b(?:localparam|parameter)\b[^;]*?;", clean):
        stmt = m.group(0)
        for assign_m in re.finditer(r"\b([A-Z][A-Z0-9_]{1,})\s*=", stmt):
            state_names.add(assign_m.group(1))

    # Find case (...) ... endcase blocks
    case_blocks = re.findall(r"\bcase\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)(.*?)\bendcase", clean, flags=re.DOTALL)
    if not case_blocks:
        return ""

    transitions: List[Tuple[str, str]] = []
    for var_name, body in case_blocks:
        # Split by state labels like S_IDLE: or IDLE:
        label_matches = list(re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*:", body))
        for idx, lm in enumerate(label_matches):
            src_state = lm.group(1)
            if src_state == "default":
                continue
            start = lm.end()
            end = label_matches[idx + 1].start() if idx + 1 < len(label_matches) else len(body)
            branch = body[start:end]

            # Look for assignments to state / next_state
            for nxt_m in re.finditer(r"\b(?:next_state|state|next|ns|cs)\s*(?:<=|=)\s*([A-Za-z_][A-Za-z0-9_]*)\s*;", branch):
                dst_state = nxt_m.group(1)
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
