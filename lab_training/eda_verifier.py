#!/usr/bin/env python3
"""eda_verifier.py — Bo kiem chung xac thuc Verilog-2001 (Icarus + Linter + Port/Width Parser + Differential Testbench).

Ho tro ca Linux (server Lab) va Windows (tim qua agent/eda_finder.py).
Dung chung cho:
  - KB4: EDA Rejection Sampling + ORPO (`03_gen_pairs_and_orpo.py`)
  - KB5: Online GRPO / RLVR (`04_train_grpo_rlvr.py`)
  - Eval: Danh gia Static Pass & Functional Pass@1 (`05_eval_and_export.py`)
"""
from __future__ import annotations

import ast
import math
import operator
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
AGENT_DIR = ROOT / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

try:
    from verilog_linter import VerilogLinter
except Exception:
    VerilogLinter = None

try:
    from eda_finder import find_iverilog as _find_iverilog_agent
except Exception:
    _find_iverilog_agent = None

SV_FORBIDDEN_RE = re.compile(
    r"\b(always_ff|always_comb|always_latch|logic|enum|typedef|struct|interface|bit|byte|shortint|longint)\b"
)

VERILOG_KEYWORDS = {
    "module", "endmodule", "input", "output", "inout", "wire", "reg", "signed", "unsigned",
    "parameter", "localparam", "integer", "real", "time", "genvar", "logic", "tri", "supply0",
    "supply1", "wand", "wor", "begin", "end", "if", "else", "case", "casex", "casez", "endcase",
    "default", "for", "while", "assign", "always", "initial", "posedge", "negedge", "or", "and",
    "function", "endfunction", "task", "endtask", "generate", "endgenerate",
}

RESET_NAME_RE = re.compile(
    r"^(?:a?s?n?_?rst|rst_?[niob]?|reset_?[niob]?|a?resetn?|s?resetn?|clr_?n?|clear|pll_reset|n_?rst|nrst)(?:_[a-z0-9]+)?$",
    re.I,
)
ACTIVE_LOW_RE = re.compile(r"(?:_n|_b|_l|_low|rstn|resetn|clrn|arstn|srstn)$|^(?:n_?rst|nrst)", re.I)

_EDA_CACHE: tuple[str | None, str | None] | None = None


def find_eda_bins() -> tuple[str | None, str | None]:
    """Tim duong dan `iverilog` va `vvp` tren ca Linux va Windows."""
    global _EDA_CACHE
    if _EDA_CACHE is not None:
        return _EDA_CACHE
    iv = shutil.which("iverilog")
    vvp = shutil.which("vvp")
    if (not iv or not vvp) and _find_iverilog_agent is not None:
        try:
            info = _find_iverilog_agent()
            if isinstance(info, dict):
                iv = iv or info.get("iverilog")
                vvp = vvp or info.get("vvp")
        except Exception:
            pass
    _EDA_CACHE = (iv, vvp)
    return _EDA_CACHE


def strip_comments(code: str) -> str:
    """Xoa comment // va /* ... */ (giu nguyen do dai dong de giam lech)."""
    code = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), code or "", flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    return code


def extract_verilog(text: str) -> tuple[str, bool]:
    """Trich xuat module Verilog tu dau ra LLM. Tra ve (rtl, clean_format)."""
    raw = (text or "").strip()
    raw_no_think = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    has_markdown = "```" in raw_no_think
    code = raw_no_think
    m_fence = re.search(r"```(?:verilog|systemverilog|sv)?\s*(.*?)```", raw_no_think, flags=re.S | re.I)
    if m_fence:
        code = m_fence.group(1).strip()

    m_mod = re.search(r"(\bmodule\b.*?\bendmodule\b)", code, flags=re.S)
    if not m_mod:
        return code, False
    rtl = m_mod.group(1).strip()
    clean_format = (not has_markdown) and (rtl == raw_no_think.strip())
    return rtl, clean_format


def extract_module_name(rtl: str) -> str:
    clean = strip_comments(rtl)
    m = re.search(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", clean)
    return m.group(1) if m else ""


def _convert_verilog_literals(expr: str) -> str:
    def _repl(m: re.Match) -> str:
        base = m.group(1).lower()
        val = m.group(2).replace("_", "")
        radix = {"b": 2, "o": 8, "d": 10, "h": 16}[base]
        try:
            return str(int(val, radix))
        except ValueError:
            return m.group(0)

    expr = re.sub(r"\d*\s*'s?([bodhBODH])\s*([0-9a-fA-F_]+)", _repl, expr)
    expr = re.sub(r"\$clog2\s*\(", "clog2(", expr)
    return expr


_SAFE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Div: operator.floordiv,
    ast.Mod: operator.mod,
    ast.LShift: operator.lshift,
    ast.RShift: operator.rshift,
    ast.Pow: operator.pow,
}
_SAFE_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_eval_int(expr: str, params: dict[str, int]) -> int | None:
    """Tinh gia tri so nguyen an toan cho bieu thuc do rong Verilog (VD: `W-1`, `$clog2(DEPTH)-1`)."""
    s = _convert_verilog_literals((expr or "").strip())
    if not s:
        return None
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        return None

    def _ev(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return int(node.value)
        if isinstance(node, ast.Name):
            if node.id in params:
                return int(params[node.id])
            raise KeyError(node.id)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY:
            return _SAFE_UNARY[type(node.op)](_ev(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BINOPS:
            left = _ev(node.left)
            right = _ev(node.right)
            if isinstance(node.op, ast.Pow) and right > 32:
                raise ValueError("exp too big")
            return int(_SAFE_BINOPS[type(node.op)](left, right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "clog2":
            if len(node.args) != 1:
                raise ValueError("clog2 args")
            v = _ev(node.args[0])
            return 0 if v <= 1 else int(math.ceil(math.log2(v)))
        raise ValueError("unsupported expr")

    try:
        return _ev(tree)
    except Exception:
        return None


def _find_matching_paren(text: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    d_paren = d_brack = d_brace = 0
    for ch in text:
        if ch == "(":
            d_paren += 1
        elif ch == ")":
            d_paren = max(0, d_paren - 1)
        elif ch == "[":
            d_brack += 1
        elif ch == "]":
            d_brack = max(0, d_brack - 1)
        elif ch == "{":
            d_brace += 1
        elif ch == "}":
            d_brace = max(0, d_brace - 1)
        if ch == sep and d_paren == 0 and d_brack == 0 and d_brace == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_range_width(range_str: str | None, params: dict[str, int]) -> tuple[int | None, str]:
    if not range_str:
        return 1, ""
    m = re.match(r"^\[\s*([^:]+?)\s*:\s*([^\]]+?)\s*\]$", range_str.strip())
    if not m:
        return None, range_str
    hi = safe_eval_int(m.group(1), params)
    lo = safe_eval_int(m.group(2), params)
    if hi is None or lo is None:
        return None, range_str
    w = abs(hi - lo) + 1
    if w < 1 or w > 512:
        return None, range_str
    return w, f"[{w - 1}:0]" if w > 1 else ""


def _parse_params_block(block: str, params: dict[str, int]) -> None:
    """Trich xuat cac `parameter` / `localparam` vao dict `params`."""
    for item in _split_top_level(block, ","):
        # Bo tu khoa parameter / localparam / kieu du lieu / range truoc ten
        cleaned = re.sub(
            r"^\s*(?:parameter|localparam)\s+(?:(?:integer|real|signed|unsigned|reg|wire)\s+)*(?:\[[^\]]+\]\s*)?",
            "",
            item,
        ).strip()
        if "=" not in cleaned:
            continue
        lhs, rhs = cleaned.split("=", 1)
        name = lhs.strip().split()[-1] if lhs.strip() else ""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) or name in VERILOG_KEYWORDS:
            continue
        val = safe_eval_int(rhs.strip().rstrip(";"), params)
        if val is not None:
            params[name] = val


def parse_module_interface(rtl: str) -> dict:
    """Phan tich chinh xac giao dien module Verilog-2001 (ho tro ca ANSI va non-ANSI 1995).

    Tra ve dict:
      name: str
      params: dict[str, int]
      ports: list[dict(name, direction, width, signed)]
      inputs / outputs / inouts: list[dict]
      valid_widths: bool (True neu moi cong deu tinh duoc do rong so nguyen 1..512)
      module_count: int
    """
    clean = strip_comments(rtl)
    mod_matches = list(re.finditer(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", clean))
    if not mod_matches:
        return {
            "name": "",
            "params": {},
            "ports": [],
            "inputs": [],
            "outputs": [],
            "inouts": [],
            "valid_widths": False,
            "module_count": 0,
        }

    m = mod_matches[0]
    mod_name = m.group(1)
    pos = m.end()
    params: dict[str, int] = {}

    # 1. Doc khoi #(parameter ...) neu co
    while pos < len(clean) and clean[pos].isspace():
        pos += 1
    if pos < len(clean) and clean[pos] == "#":
        pos += 1
        while pos < len(clean) and clean[pos].isspace():
            pos += 1
        if pos < len(clean) and clean[pos] == "(":
            end_p = _find_matching_paren(clean, pos)
            if end_p != -1:
                _parse_params_block(clean[pos + 1 : end_p], params)
                pos = end_p + 1

    # 2. Doc danh sach cong (...)
    while pos < len(clean) and clean[pos].isspace():
        pos += 1
    port_block = ""
    if pos < len(clean) and clean[pos] == "(":
        end_p = _find_matching_paren(clean, pos)
        if end_p != -1:
            port_block = clean[pos + 1 : end_p]
            pos = end_p + 1

    semi = clean.find(";", pos)
    end_mod = re.search(r"\bendmodule\b", clean[pos:])
    body = clean[semi + 1 : pos + end_mod.start()] if (semi != -1 and end_mod) else ""

    # 3. Bo sung parameter / localparam khai bao trong than module
    for pm in re.finditer(r"\b(?:parameter|localparam)\b([^;]+);", body):
        _parse_params_block("parameter " + pm.group(1), params)

    ports: list[dict] = []
    seen_port_names: set[str] = set()
    is_ansi = bool(re.search(r"\b(?:input|output|inout)\b", port_block))

    dir_hdr_re = re.compile(
        r"^(input|output|inout)\b"
        r"(?:\s+(?:wire|reg|logic|tri|integer))*"
        r"(?:\s+(signed|unsigned))?"
        r"(?:\s+(?:wire|reg|logic|tri))*"
        r"(?:\s*(\[[^\]]+\]))?"
        r"\s*(.+)$",
        re.S,
    )

    def _clean_port_id(tok: str) -> str:
        tok = tok.split("=")[0].strip()
        # Bo unpacked dimension o duoi neu co (danh dau width None o ngoai)
        tok = re.sub(r"\[[^\]]+\]$", "", tok).strip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tok) and tok not in VERILOG_KEYWORDS:
            return tok
        return ""

    if is_ansi:
        cur_dir = None
        cur_width: int | None = 1
        cur_signed = False
        for item in _split_top_level(port_block, ","):
            item = item.strip()
            if not item:
                continue
            hm = dir_hdr_re.match(item)
            if hm:
                cur_dir = hm.group(1)
                cur_signed = hm.group(2) == "signed"
                cur_width, _ = _parse_range_width(hm.group(3), params)
                rest = hm.group(4).strip()
                has_unpacked = bool(re.search(r"\[[^\]]+\]", rest.split("=")[0]))
                pname = _clean_port_id(rest)
                w = None if has_unpacked else cur_width
            else:
                if cur_dir is None:
                    continue
                has_unpacked = bool(re.search(r"\[[^\]]+\]", item.split("=")[0]))
                pname = _clean_port_id(item)
                w = None if has_unpacked else cur_width
            if pname and pname not in seen_port_names:
                seen_port_names.add(pname)
                ports.append({"name": pname, "direction": cur_dir, "width": w, "signed": cur_signed})
    else:
        # Non-ANSI Verilog-1995: ten cong trong (...), kieu khai bao trong than module
        ordered_names = [_clean_port_id(x) for x in _split_top_level(port_block, ",")]
        ordered_names = [x for x in ordered_names if x]
        decl_map: dict[str, dict] = {}
        for dm in re.finditer(r"(?m)^\s*((?:input|output|inout)\b[^;]+);", body):
            stmt = dm.group(1).strip()
            hm = dir_hdr_re.match(stmt)
            if not hm:
                continue
            pdir = hm.group(1)
            psigned = hm.group(2) == "signed"
            pwidth, _ = _parse_range_width(hm.group(3), params)
            for raw_id in _split_top_level(hm.group(4), ","):
                has_unpacked = bool(re.search(r"\[[^\]]+\]", raw_id.split("=")[0]))
                pname = _clean_port_id(raw_id)
                if pname:
                    decl_map[pname] = {
                        "name": pname,
                        "direction": pdir,
                        "width": None if has_unpacked else pwidth,
                        "signed": psigned,
                    }
        for pname in ordered_names:
            if pname in decl_map and pname not in seen_port_names:
                seen_port_names.add(pname)
                ports.append(decl_map[pname])
        for pname, info in decl_map.items():
            if pname not in seen_port_names:
                seen_port_names.add(pname)
                ports.append(info)

    inputs = [p for p in ports if p["direction"] == "input"]
    outputs = [p for p in ports if p["direction"] == "output"]
    inouts = [p for p in ports if p["direction"] == "inout"]
    valid_widths = bool(ports) and all(isinstance(p["width"], int) and 1 <= p["width"] <= 512 for p in ports)
    return {
        "name": mod_name,
        "params": params,
        "ports": ports,
        "inputs": inputs,
        "outputs": outputs,
        "inouts": inouts,
        "valid_widths": valid_widths,
        "module_count": len(mod_matches),
    }


def extract_ports_simple(rtl: str) -> set[str]:
    """Tra ve tap hop ten cong chinh xac (da sua bug regex an lem tu khoa `input`)."""
    iface = parse_module_interface(rtl)
    return {p["name"] for p in iface["ports"]}


def rename_top_module(rtl: str, new_name: str) -> str:
    """Doi ten khai bao module dau tien (bo qua comment // va /* */)."""
    clean = strip_comments(rtl)
    m = re.search(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", clean)
    if not m:
        return rtl
    start, end = m.span(1)
    return rtl[:start] + new_name + rtl[end:]


def compile_iverilog(rtl: str, timeout: int = 8) -> tuple[bool, str]:
    """Bien dich kiem tra cu phap bang `iverilog -g2005 -Wall`."""
    iv, _ = find_eda_bins()
    if not iv:
        return False, "iverilog not found in PATH"
    with tempfile.TemporaryDirectory(prefix="rtl_chk_") as td:
        src = Path(td) / "dut.v"
        out = Path(td) / "dut.vvp"
        src.write_text(rtl, encoding="utf-8")
        try:
            proc = subprocess.run(
                [iv, "-g2005", "-Wall", "-o", str(out), str(src)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            err = (proc.stderr or proc.stdout or "").strip()
            return proc.returncode == 0, err[:600]
        except subprocess.TimeoutExpired:
            return False, "iverilog compile timeout"


def lint_rtl(rtl: str) -> tuple[bool, list[str]]:
    """Kiem tra tinh Verilog-2001 (cam SystemVerilog, kiem tra latch/loi linter)."""
    issues: list[str] = []
    clean = strip_comments(rtl)
    if SV_FORBIDDEN_RE.search(clean):
        issues.append("SystemVerilog keyword detected (must be pure IEEE 1364-2001)")
    if VerilogLinter is not None:
        try:
            linter = VerilogLinter()
            if hasattr(linter, "lint"):
                res = linter.lint(rtl)
                if isinstance(res, dict):
                    for err in res.get("errors") or []:
                        issues.append(str(err))
                elif isinstance(res, list):
                    issues.extend(str(x) for x in res)
        except Exception:
            pass
    return len(issues) == 0, issues


def _detect_clocks_and_resets(ref_rtl: str, inputs: list[dict]) -> tuple[list[tuple[str, str]], list[tuple[str, bool]]]:
    """Phat hien clock (`(name, 'posedge'|'negedge')`) va reset (`(name, active_low)`)."""
    clean = strip_comments(ref_rtl)
    in_1bit = {p["name"] for p in inputs if p["width"] == 1}
    clocks: dict[str, str] = {}
    resets: dict[str, bool] = {}

    for m in re.finditer(r"\balways\s*@\s*\(([^)]+)\)", clean):
        sens = m.group(1)
        for em in re.finditer(r"\b(posedge|negedge)\s+([A-Za-z_][A-Za-z0-9_]*)\b", sens):
            edge, sig = em.group(1), em.group(2)
            if sig not in in_1bit:
                continue
            if RESET_NAME_RE.match(sig):
                resets[sig] = (edge == "negedge") or bool(ACTIVE_LOW_RE.search(sig))
            elif sig not in clocks:
                clocks[sig] = edge

    # Reset dong bo (khong nam trong sensitivity list, chi nam trong if (rst) / if (!rst_n))
    if clocks:
        for sig in sorted(in_1bit):
            if sig in clocks or sig in resets:
                continue
            if RESET_NAME_RE.match(sig):
                is_low = bool(ACTIVE_LOW_RE.search(sig)) or bool(
                    re.search(r"\bif\s*\(\s*[!~]\s*" + re.escape(sig) + r"\b", clean)
                )
                resets[sig] = is_low

    return list(clocks.items()), list(resets.items())


def _corner_values(width: int, rng: random.Random, count: int) -> list[int]:
    mask = (1 << width) - 1
    if width == 1:
        base = [0, 1, 1, 0, 1, 0, 1, 1]
    else:
        alt_a = int(("10" * ((width + 1) // 2))[:width], 2) & mask
        alt_5 = int(("01" * ((width + 1) // 2))[:width], 2) & mask
        base = [0, mask, 1, mask - 1, 1 << (width - 1), (1 << (width - 1)) - 1, alt_a, alt_5]
    vals = base[:count]
    while len(vals) < count:
        vals.append(rng.getrandbits(width))
    return vals


def _fmt_hex(val: int, width: int) -> str:
    return f"{width}'h{val:x}"


def simulate_equivalence(
    cand_rtl: str,
    ref_rtl: str,
    seed: int = 2026,
    n_comb_vecs: int = 40,
    n_seq_cycles: int = 48,
    timeout: int = 8,
) -> dict:
    """Chay Differential Functional Testbench (`__cand_dut` vs `__golden_ref`) bang `iverilog + vvp`."""
    iv, vvp = find_eda_bins()
    if not iv or not vvp:
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_no_eda", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": "iverilog/vvp missing"}

    if not ref_rtl or not ref_rtl.strip():
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_no_ref", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": ""}

    ref_if = parse_module_interface(ref_rtl)
    cand_if = parse_module_interface(cand_rtl)

    if ref_if["module_count"] != 1 or not ref_if["valid_widths"] or not ref_if["outputs"]:
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_ref_complex", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": ""}
    if ref_if["inouts"] or cand_if["inouts"]:
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_inout", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": ""}
    if cand_if["module_count"] != 1 or not cand_if["valid_widths"]:
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_port_mismatch", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": "Candidate module header/widths invalid"}

    ref_sig = {(p["name"], p["direction"]): p["width"] for p in ref_if["ports"]}
    cand_sig = {(p["name"], p["direction"]): p["width"] for p in cand_if["ports"]}
    if ref_sig != cand_sig:
        diff_keys = sorted(set(ref_sig.keys()) ^ set(cand_sig.keys()))
        width_diffs = [
            f"{k[0]}({cand_sig[k]}b!={ref_sig[k]}b)"
            for k in sorted(set(ref_sig.keys()) & set(cand_sig.keys()))
            if ref_sig[k] != cand_sig[k]
        ]
        msg = "Port/width mismatch vs ref"
        if diff_keys:
            msg += f" names={diff_keys[:4]}"
        if width_diffs:
            msg += f" widths={width_diffs[:4]}"
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_port_mismatch", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": msg}

    clocks, resets = _detect_clocks_and_resets(ref_rtl, ref_if["inputs"])
    if len(clocks) > 1:
        return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_multiclock", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": ""}

    # Xay dung Differential Testbench Verilog-2001
    rng = random.Random(seed)
    lines = ["`timescale 1ns/1ps", "module __tb_diff;"]
    for p in ref_if["inputs"]:
        rng_decl = f"[{p['width'] - 1}:0] " if p["width"] > 1 else ""
        lines.append(f"  reg {rng_decl}{p['name']};")
    for p in ref_if["outputs"]:
        rng_decl = f"[{p['width'] - 1}:0] " if p["width"] > 1 else ""
        lines.append(f"  wire {rng_decl}__ref_{p['name']};")
        lines.append(f"  wire {rng_decl}__dut_{p['name']};")

    ref_conns = ", ".join(
        [f".{p['name']}({p['name']})" for p in ref_if["inputs"]]
        + [f".{p['name']}(__ref_{p['name']})" for p in ref_if["outputs"]]
    )
    dut_conns = ", ".join(
        [f".{p['name']}({p['name']})" for p in ref_if["inputs"]]
        + [f".{p['name']}(__dut_{p['name']})" for p in ref_if["outputs"]]
    )
    lines.append(f"  __golden_ref u_ref ({ref_conns});")
    lines.append(f"  __cand_dut   u_dut ({dut_conns});")
    lines.append("  integer __checks = 0;")
    lines.append("  integer __mismatches = 0;")
    lines.append("  integer __first_cyc = -1;")

    def _emit_check(cyc_idx: int, allow_ref_x_skip: bool) -> None:
        for p in ref_if["outputs"]:
            rn = f"__ref_{p['name']}"
            dn = f"__dut_{p['name']}"
            if allow_ref_x_skip:
                lines.append(f"    if (^{rn} !== 1'bx) begin")
                lines.append("      __checks = __checks + 1;")
                lines.append(f"      if ({dn} !== {rn}) begin")
                lines.append("        __mismatches = __mismatches + 1;")
                lines.append(f"        if (__first_cyc == -1) begin __first_cyc = {cyc_idx}; $display(\"FIRST_DIFF cyc={cyc_idx} port={p['name']} ref=%h dut=%h\", {rn}, {dn}); end")
                lines.append("      end")
                lines.append("    end")
            else:
                lines.append("    __checks = __checks + 1;")
                lines.append(f"    if ({dn} !== {rn}) begin")
                lines.append("      __mismatches = __mismatches + 1;")
                lines.append(f"      if (__first_cyc == -1) begin __first_cyc = {cyc_idx}; $display(\"FIRST_DIFF cyc={cyc_idx} port={p['name']} ref=%h dut=%h\", {rn}, {dn}); end")
                lines.append("    end")

    lines.append("  initial begin")
    if not clocks:
        # Mach to hop (Combinational)
        vec_map = {p["name"]: _corner_values(p["width"], rng, n_comb_vecs) for p in ref_if["inputs"]}
        for i in range(n_comb_vecs):
            assigns = " ".join(f"{p['name']} = {_fmt_hex(vec_map[p['name']][i], p['width'])};" for p in ref_if["inputs"])
            lines.append(f"    {assigns} #5;")
            _emit_check(i, allow_ref_x_skip=False)
    else:
        # Mach tuan tu 1 clock (Sequential)
        clk_name, clk_edge = clocks[0]
        rst_names = {r for r, _ in resets}
        data_inputs = [p for p in ref_if["inputs"] if p["name"] != clk_name and p["name"] not in rst_names]

        init_clk = 0 if clk_edge == "posedge" else 1
        active_clk = 1 - init_clk
        lines.append(f"    {clk_name} = 1'b{init_clk};")
        for rname, is_low in resets:
            lines.append(f"    {rname} = 1'b{0 if is_low else 1};")
        for p in data_inputs:
            lines.append(f"    {p['name']} = {_fmt_hex(0, p['width'])};")
        lines.append("    #5;")

        def _tick() -> None:
            lines.append(f"    {clk_name} = 1'b{active_clk}; #5; {clk_name} = 1'b{init_clk}; #5;")

        # 3 xung reset dau tien (neu co reset)
        if resets:
            for c in range(3):
                _tick()
            _emit_check(0, allow_ref_x_skip=True)
            for rname, is_low in resets:
                lines.append(f"    {rname} = 1'b{1 if is_low else 0};")

        vec_map = {p["name"]: _corner_values(p["width"], rng, n_seq_cycles) for p in data_inputs}
        mid_rst_cyc = n_seq_cycles // 2 if resets else -1
        for c in range(n_seq_cycles):
            if resets and c == mid_rst_cyc:
                for rname, is_low in resets:
                    lines.append(f"    {rname} = 1'b{0 if is_low else 1};")
            elif resets and c == mid_rst_cyc + 1:
                for rname, is_low in resets:
                    lines.append(f"    {rname} = 1'b{1 if is_low else 0};")

            assigns = []
            for p in data_inputs:
                val = vec_map[p["name"]][c]
                # Giu cac tin hieu enable/wen bat ~75% so chu ky de kich hoat nhieu trang thai/RAM
                if p["width"] == 1 and re.search(r"(?:^en$|enable|wen|wr_en|ce$)", p["name"], re.I):
                    val = 0 if (c in (5, 17, 33)) else 1
                assigns.append(f"{p['name']} = {_fmt_hex(val, p['width'])};")
            if assigns:
                lines.append("    " + " ".join(assigns))
            lines.append("    #2;")
            _tick()
            # Cho 4 chu ky warmup neu mach khong co reset (flush X o thanh ghi/pipeline)
            if resets or c >= 4:
                _emit_check(c + 1, allow_ref_x_skip=True)

    lines.append('    $display("DIFF_RESULT checks=%0d mismatches=%0d first_cyc=%0d", __checks, __mismatches, __first_cyc);')
    lines.append("    $finish;")
    lines.append("  end")
    lines.append("endmodule")

    tb_code = "\n".join(lines) + "\n"
    ref_renamed = rename_top_module(ref_rtl, "__golden_ref")
    cand_renamed = rename_top_module(cand_rtl, "__cand_dut")

    with tempfile.TemporaryDirectory(prefix="rtl_diff_") as td:
        tdir = Path(td)
        (tdir / "ref.v").write_text(ref_renamed, encoding="utf-8")
        (tdir / "dut.v").write_text(cand_renamed, encoding="utf-8")
        (tdir / "tb.v").write_text(tb_code, encoding="utf-8")
        vvp_out = tdir / "sim.vvp"
        try:
            cp = subprocess.run(
                [iv, "-g2005", "-o", str(vvp_out), str(tdir / "ref.v"), str(tdir / "dut.v"), str(tdir / "tb.v")],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            if cp.returncode != 0:
                err = (cp.stderr or cp.stdout or "").strip()[:300]
                return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_sim_compile", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": err}
            rp = subprocess.run(
                [vvp, str(vvp_out)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"sim_ran": True, "sim_ok": False, "sim_status": "sim_timeout", "match_ratio": 0.0, "checks": 1, "mismatches": 1, "sim_error": "vvp simulation timeout (possible combinational loop)"}

        out_txt = rp.stdout or ""
        m_res = re.search(r"DIFF_RESULT checks=(\d+) mismatches=(\d+) first_cyc=(-?\d+)", out_txt)
        if not m_res:
            return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_no_result", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": (rp.stderr or out_txt)[:250]}

        checks = int(m_res.group(1))
        mismatches = int(m_res.group(2))
        if checks == 0:
            return {"sim_ran": False, "sim_ok": False, "sim_status": "skipped_all_x", "match_ratio": 0.0, "checks": 0, "mismatches": 0, "sim_error": "reference outputs remained X"}

        ratio = max(0.0, (checks - mismatches) / float(checks))
        m_diff = re.search(r"FIRST_DIFF[^\n]+", out_txt)
        sim_err = "" if mismatches == 0 else f"Functional mismatch: {mismatches}/{checks} ({m_diff.group(0) if m_diff else ''})"
        return {
            "sim_ran": True,
            "sim_ok": mismatches == 0,
            "sim_status": "passed" if mismatches == 0 else "failed",
            "match_ratio": round(ratio, 4),
            "checks": checks,
            "mismatches": mismatches,
            "sim_error": sim_err,
        }


def verify_candidate(
    raw_output: str,
    expected_top: str = "",
    reference_rtl: str = "",
    run_sim: bool = True,
) -> dict:
    """Cham diem xac thuc mot ung vien RTL (ca tang Static lan Differential Functional Simulation)."""
    rtl, clean_fmt = extract_verilog(raw_output)
    has_module = bool(re.search(r"\bmodule\b", rtl) and re.search(r"\bendmodule\b", rtl))
    if not has_module:
        return {
            "passed": False,
            "static_passed": False,
            "compile_ok": False,
            "lint_ok": False,
            "clean_format": False,
            "top_ok": False,
            "port_match": 0.0,
            "sim_ran": False,
            "sim_ok": False,
            "sim_status": "not_run",
            "sim_match_ratio": 0.0,
            "reward": 0.0,
            "error": "No valid Verilog module...endmodule block found.",
            "rtl": rtl,
        }

    compile_ok, compile_err = compile_iverilog(rtl)
    lint_ok, lint_issues = lint_rtl(rtl)

    top_actual = extract_module_name(rtl)
    top_ok = (not expected_top) or (top_actual == expected_top)

    port_match = 1.0
    has_ref = bool(reference_rtl and reference_rtl.strip())
    if has_ref:
        ref_ports = extract_ports_simple(reference_rtl)
        cand_ports = extract_ports_simple(rtl)
        if ref_ports:
            # F1 overlap de phat ca thieu cong lan thua cong
            inter = len(ref_ports & cand_ports)
            port_match = (2.0 * inter) / float(len(ref_ports) + max(1, len(cand_ports)))

    static_passed = bool(compile_ok and lint_ok and top_ok and port_match >= 0.85)

    sim_res = {
        "sim_ran": False,
        "sim_ok": False,
        "sim_status": "not_run",
        "match_ratio": 0.0,
        "checks": 0,
        "mismatches": 0,
        "sim_error": "",
    }
    if run_sim and compile_ok and has_ref:
        sim_res = simulate_equivalence(rtl, reference_rtl)

    # Tinh reward tong hop [0.0, 1.0]
    if sim_res["sim_ran"]:
        reward = (
            (0.10 if clean_fmt else 0.0)
            + (0.10 if top_ok else 0.0)
            + (0.20 if compile_ok else 0.0)
            + (0.10 if lint_ok else 0.0)
            + 0.50 * sim_res["match_ratio"]
        )
        passed = bool(static_passed and sim_res["sim_ok"])
    elif has_ref and sim_res["sim_status"] == "skipped_port_mismatch":
        # Co reference nhung sai ten/chieu/do rong cong -> giu reward <= 0.65 de ORPO/GRPO phan biet ro
        reward = (
            (0.10 if clean_fmt else 0.0)
            + (0.10 if top_ok else 0.0)
            + (0.20 if compile_ok else 0.0)
            + (0.10 if lint_ok else 0.0)
            + 0.15 * port_match
        )
        passed = False
    else:
        reward = (
            (0.15 if clean_fmt else 0.0)
            + (0.15 if top_ok else 0.0)
            + (0.35 if compile_ok else 0.0)
            + (0.15 if lint_ok else 0.0)
            + (0.20 * port_match if (compile_ok and lint_ok) else 0.0)
        )
        passed = static_passed

    errors = []
    if not top_ok:
        errors.append(f"Module name mismatch: got '{top_actual}', expected '{expected_top}'")
    if not compile_ok:
        errors.append(f"iverilog: {compile_err}")
    if not lint_ok:
        errors.append("lint: " + "; ".join(lint_issues[:3]))
    if port_match < 0.85:
        errors.append(f"Port overlap low ({port_match:.2f})")
    if sim_res["sim_error"] and (sim_res["sim_ran"] or sim_res["sim_status"] == "skipped_port_mismatch"):
        errors.append(sim_res["sim_error"])

    return {
        "passed": passed,
        "static_passed": static_passed,
        "compile_ok": compile_ok,
        "lint_ok": lint_ok,
        "clean_format": clean_fmt,
        "top_ok": top_ok,
        "port_match": round(port_match, 3),
        "sim_ran": sim_res["sim_ran"],
        "sim_ok": sim_res["sim_ok"],
        "sim_status": sim_res["sim_status"],
        "sim_match_ratio": sim_res["match_ratio"],
        "reward": round(reward, 4),
        "error": " | ".join(errors),
        "rtl": rtl,
    }
