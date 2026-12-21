"""Turn a finite verification plan into a self-checking bench, without executing arbitrary model code.
Includes a restricted AST arithmetic/bitwise oracle evaluator so combinational expected outputs are
computed deterministically by Python rather than mental binary arithmetic by a small LLM.
"""
import ast
import math
import re
from spec_analyzer import remove_vietnamese_accents

VERILOG_KEYWORDS = {
    "always", "and", "assign", "automatic", "begin", "buf", "bufif0", "bufif1", "case", "casex", "casez",
    "cmos", "config", "deassign", "default", "defparam", "design", "disable", "edge", "else", "end",
    "endcase", "endconfig", "endfunction", "endgenerate", "endmodule", "endprimitive", "endspecify",
    "endtable", "endtask", "event", "for", "force", "forever", "fork", "function", "generate", "genvar",
    "highz0", "highz1", "if", "ifnone", "incdir", "include", "initial", "inout", "input", "instance",
    "integer", "join", "large", "liblist", "library", "localparam", "macromodule", "medium", "module",
    "nand", "negedge", "nmos", "nor", "noshowcancelled", "not", "notif0", "notif1", "or", "output",
    "parameter", "pmos", "posedge", "primitive", "pull0", "pull1", "pulldown", "pullup", "pulsestyle_onevent",
    "pulsestyle_ondetect", "rcmos", "real", "realtime", "reg", "release", "repeat", "rnmos", "rpmos",
    "rtran", "rtranif0", "rtranif1", "scalared", "showcancelled", "signed", "small", "specify", "specparam",
    "strong0", "strong1", "supply0", "supply1", "table", "task", "time", "tran", "tranif0", "tranif1",
    "tri", "tri0", "tri1", "triand", "trior", "trireg", "unsigned", "use", "uwire", "vectored", "wait",
    "wand", "weak0", "weak1", "while", "wire", "wor", "xnor", "xor", "logic", "bit", "byte", "int",
}

PLAN = """Read the user's Vietnamese or English hardware request. Return one JSON object, no markdown.
If a genuinely missing or contradictory behavioral requirement affects what outputs are correct, return ONLY
{"questions":["a specific short question in Vietnamese"]}. Infer the necessary ports from behavior.
Choose meaningful port names such as din, a, b, clk, rst, count, y unless the user explicitly supplied other names.
Do not ask the user to name ports, count ports or choose a module name.
NEVER ask confirmation questions about ports, widths, reset, or serial/parallel mode already stated in the prompt (e.g. never ask "Đầu vào X có phải là ... không?").
For UART TX/RX without an explicit baud rate or clock-divider ratio, default to 1 bit per clock cycle (bit-clock mode) instead of asking for baud rate.
For "đếm số bit 1 được nhập vào", ask about serial versus parallel ONLY if the user has not specified it.
If the user specifies "parallel" / "song song" without mentioning a clock, make it purely combinational (clock: null, no clk/rst ports, default din width 8 bits and count width 4 bits unless specified).
For conflicting clarifications, follow the latest explicit user requirement.
Support a single synthesizable Verilog-2001 module, combinational or single clock, with unsigned bit vectors.
For an unsupported design explain via questions what smaller block to specify.
Otherwise use exactly this shape:
{"top":"name","behavior":"short Vietnamese description matching combinational or clocked nature",
"inputs":{"din":8},"outputs":{"count":4},"clock":null,"synchronous_reset":null,"asynchronous_reset":null,
"oracle":{"count":"bit_count(din)"},
"cases":[{"in":{"din":0},"out":{"count":0}},{"in":{"din":7},"out":{"count":3}}]}
Values in inputs and outputs are integer bit widths. For sequential designs include the clock in inputs,
set clock to {"name":"clk","edge":"posedge","mhz":null} (use frequency only if specified), and set "oracle": null.
For purely combinational designs (clock is null), NEVER mention reset or cycle latency in behavior, and ALWAYS
provide "oracle" mapping EVERY output port to a symbolic expression over input names using +, -, *, //, %,
&, |, ^, ~, <<, >>, comparisons, ternary (cond ? x : y) or (x if cond else y), bit-select var[i], slice var[msb:lsb],
concatenation {a, b}, lookup case(var) ... endcase, and functions bit_count(x), min(a,b), max(a,b), abs(x), gray(x), gray_to_bin(x).
For synchronous reset set "synchronous_reset" to its input port name; otherwise set it to null.
For asynchronous reset set "asynchronous_reset" to {"name":"rst_n","edge":"negedge"} (or "posedge" for active-high); otherwise null.
Each case drives ALL non-clock inputs, then applies ONE active edge (unless combinational), then checks
ALL outputs. Values are unsigned JSON integers in range. Cases run in order from power-up; initialize
by reset if present. Optionally add "before":{"output":value} to check a known value just before
the active edge. For synchronous resets, include a before check when resetting a nonzero state.
Use 2-20 concrete cases. Do not output HDL, tests in prose or placeholders.
All cases form ONE continuous simulation. Never set an output or clock in "in". The initial outputs are unknown.
If the validator asks for a correction, return a complete corrected design JSON.
Preserve explicitly requested module and port names and widths verbatim (NEVER replace user-named ports like bcd, seg, coin, tx_data with generic din/dout)."""

INTERFACE_ONLY_PLAN = """Extract the Verilog-2001 module interface from the hardware request. Return ONE JSON object, no markdown, and NEVER ask questions.
Use exactly this shape:
{"top":"name","behavior":"concise Vietnamese description of exact logic and cycle/reset behavior",
"inputs":{"clk":1,"rst":1,"din":8},"outputs":{"dout":8},"clock":{"name":"clk","edge":"posedge","mhz":null},
"synchronous_reset":"rst","asynchronous_reset":null,"oracle":null,"cases":[]}
Rules:
- Preserve all user-specified module/port names and integer bit widths; choose sensible names/widths if omitted.
- Set clock to null (and resets to null) if purely combinational; otherwise include the 1-bit clock in inputs.
- Set synchronous_reset to the 1-bit sync reset input name (or null), or asynchronous_reset to {"name":"rst_n","edge":"negedge"|"posedge"} (or null).
- Always set "cases": []."""


def _gray_to_bin(val: int) -> int:
    v = max(0, int(val))
    res = 0
    while v:
        res ^= v
        v >>= 1
    return res


def identifier(value):
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", value)
        or value.lower() in VERILOG_KEYWORDS
    ):
        raise ValueError(f"Tên module/cổng Verilog không hợp lệ hoặc trùng từ khóa: {value!r}")


_SAFE_FUNCS = {
    "bit_count": lambda x: int(x).bit_count(),
    "popcount": lambda x: int(x).bit_count(),
    "min": min,
    "max": max,
    "abs": abs,
    "gray": lambda x: int(x) ^ (int(x) >> 1),
    "gray_to_bin": _gray_to_bin,
    "ternary": lambda c, t, f: int(t) if int(c) else int(f),
    "mux2": lambda s, a, b: int(b) if int(s) else int(a),
    "int": int,
}

_ALLOWED_AST = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.BoolOp,
    ast.Compare,
    ast.IfExp,
    ast.Call,
    ast.Name,
    ast.Load,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.FloorDiv,
    ast.Mod,
    ast.BitAnd,
    ast.BitOr,
    ast.BitXor,
    ast.Invert,
    ast.LShift,
    ast.RShift,
    ast.UAdd,
    ast.USub,
    ast.Not,
    ast.And,
    ast.Or,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
)


def _infer_piece_width(piece: str, port_widths: dict[str, int]) -> int | None:
    p = piece.strip()
    m_lit = re.fullmatch(r"(\d+)'[bBhHdD][0-9a-fA-F_]+", p)
    if m_lit:
        return int(m_lit.group(1))
    m_slc = re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*\s*\[\s*(\d+)\s*:\s*(\d+)\s*\]", p)
    if m_slc:
        msb, lsb = int(m_slc.group(1)), int(m_slc.group(2))
        if msb >= lsb:
            return msb - lsb + 1
    if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*\s*\[\s*[^:\]]+\s*\]", p):
        return 1
    if p in port_widths:
        return port_widths[p]
    return None


def _normalize_oracle_syntax(expr: str, port_widths: dict[str, int] | None = None) -> str:
    """Translate common Verilog/C arithmetic, bit-slice, concat, reduction, and case-LUT idioms
    into valid Python integer expressions before AST validation.
    """
    pw = port_widths or {}
    s = expr.strip()

    # 1. Expand Verilog concatenations `{a, b, ...}` when trailing element widths are known
    for _ in range(4):
        m_cat = re.search(r"\{([^{}]+)\}", s)
        if not m_cat:
            break
        parts = [p.strip() for p in m_cat.group(1).split(",") if p.strip()]
        if len(parts) < 2:
            break
        widths = [_infer_piece_width(p, pw) for p in parts]
        if any(w is None for w in widths[1:]):
            break
        acc = f"({parts[0]})"
        for p_next, w_next in zip(parts[1:], widths[1:]):
            mask = (1 << w_next) - 1
            acc = f"(({acc} << {w_next}) | (({p_next}) & {mask}))"
        s = s[: m_cat.start()] + acc + s[m_cat.end() :]

    # 2. Convert constant part-select `var[msb:lsb]` and bit-index `var[idx]`
    def _repl_slice(m: re.Match) -> str:
        var, msb, lsb = m.group(1), int(m.group(2)), int(m.group(3))
        w = max(1, msb - lsb + 1)
        return f"((({var}) >> {lsb}) & {(1 << w) - 1})"

    s = re.sub(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\[\s*(\d+)\s*:\s*(\d+)\s*\]", _repl_slice, s)
    s = re.sub(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\[\s*([^:\]]+)\s*\]", r"(((\1) >> (\2)) & 1)", s)

    # 3. Convert unary Verilog reduction operators (^var, |var, &var)
    s = re.sub(r"(^|[(\[,?:=+\-!~])\s*\^\s*([a-zA-Z_][a-zA-Z0-9_]*)\b", r"\1(bit_count(\2) & 1)", s)
    s = re.sub(r"(^|[(\[,?:=+\-!~])\s*\|\s*([a-zA-Z_][a-zA-Z0-9_]*)\b", r"\1(1 if (\2) != 0 else 0)", s)

    def _repl_red_and(m: re.Match) -> str:
        pre, var = m.group(1), m.group(2)
        if var in pw:
            mask = (1 << pw[var]) - 1
            return f"{pre}(1 if (({var}) & {mask}) == {mask} else 0)"
        return m.group(0)

    s = re.sub(r"(^|[(\[,?:=+\-!~])\s*&\s*([a-zA-Z_][a-zA-Z0-9_]*)\b", _repl_red_and, s)

    # 4. Convert sized Verilog literals: 8'd255, 4'hF, 4'b1010
    s = re.sub(r"\b\d+'[dD]([0-9_]+)\b", lambda m: str(int(m.group(1).replace("_", ""), 10)), s)
    s = re.sub(r"\b\d+'[hH]([0-9a-fA-F_]+)\b", lambda m: str(int(m.group(1).replace("_", ""), 16)), s)
    s = re.sub(r"\b\d+'[bB]([01_]+)\b", lambda m: str(int(m.group(1).replace("_", ""), 2)), s)

    # 5. Translate Verilog/VHDL/pseudo LUT `case(var) ... endcase` or `case var of ... endcase`
    m_case = re.fullmatch(
        r"(?:case|match)\s*(?:\(\s*([^)]+)\s*\)|([a-zA-Z_][a-zA-Z0-9_]*)\s+(?:of|is))\s*(.*?)\s*(?:endcase|end)\b;?",
        s,
        flags=re.I | re.S,
    )
    if m_case:
        sel_expr = (m_case.group(1) or m_case.group(2)).strip()
        body = m_case.group(3).strip()
        pairs = re.findall(r"(default|others|[0-9a-zA-Z_]+)\s*(?::|=>)\s*([^,;\n]+)", body, flags=re.I)
        if pairs:
            default_val = "0"
            branches = []
            for k_str, v_str in pairs:
                if k_str.lower() in ("default", "others"):
                    default_val = v_str.strip()
                else:
                    branches.append((k_str.strip(), v_str.strip()))
            acc = f"({default_val})"
            for k_str, v_str in reversed(branches):
                acc = f"(({v_str}) if (({sel_expr}) == ({k_str})) else {acc})"
            s = acc

    # 6. Convert C/Verilog logical operators and single slash integer division
    s = s.replace("&&", " and ").replace("||", " or ")
    s = re.sub(r"!(?!=)", " not ", s)
    s = re.sub(r"(?<!/)/(?!/|=)", "//", s)

    # 7. Convert nested C/Verilog ternaries `cond ? a : b` (supports up to 20 branches for 8-to-1 MUX / Priority Encoder / ALU)
    for _ in range(20):
        if "?" not in s or ":" not in s:
            break
        m = re.search(r"([^?:]+)\?([^?:]+):([^?:]+)$", s)
        if not m:
            break
        cond, tr, fa = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        s = s[: m.start()] + f"(({tr}) if ({cond}) else ({fa}))"
    # Trim accidental extra trailing ')' from nested function calls like `ternary(..., 0)))))`
    while s.endswith(")") and s.count(")") > s.count("("):
        s = s[:-1].rstrip()
    return s


def safe_eval_expr(expr: str, env: dict[str, int], port_widths: dict[str, int] | None = None) -> int:
    """Safely evaluate a restricted integer arithmetic/bitwise/LUT AST expression without `eval` risks."""
    if not isinstance(expr, str) or len(expr) > 2400:
        raise ValueError("Biểu thức oracle không hợp lệ.")
    norm_expr = _normalize_oracle_syntax(expr, port_widths=port_widths)
    tree = ast.parse(norm_expr, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_AST):
            raise ValueError(f"Phép toán không được phép trong oracle: {type(node).__name__}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_FUNCS or node.keywords:
                raise ValueError("Hàm gọi trong oracle không nằm trong danh sách an toàn.")
        elif isinstance(node, ast.Name):
            if node.id not in env and node.id not in _SAFE_FUNCS:
                raise ValueError(f"Biến không xác định trong oracle: {node.id}")
        elif isinstance(node, ast.Constant):
            if not isinstance(node.value, (int, bool)):
                raise ValueError("Oracle chỉ chấp nhận hằng số nguyên.")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant):
            return int(n.value)
        if isinstance(n, ast.Name):
            return int(env[n.id])
        if isinstance(n, ast.UnaryOp):
            v = _eval(n.operand)
            if isinstance(n.op, ast.Invert):
                return ~v
            if isinstance(n.op, ast.USub):
                return -v
            if isinstance(n.op, ast.UAdd):
                return +v
            if isinstance(n.op, ast.Not):
                return int(not v)
        if isinstance(n, ast.BinOp):
            l, r = _eval(n.left), _eval(n.right)
            if isinstance(n.op, (ast.LShift, ast.RShift)) and not (0 <= r <= 256):
                raise ValueError("Độ dịch bit vượt giới hạn.")
            if isinstance(n.op, ast.Add):
                return l + r
            if isinstance(n.op, ast.Sub):
                return l - r
            if isinstance(n.op, ast.Mult):
                return l * r
            if isinstance(n.op, ast.FloorDiv):
                return 0 if r == 0 else l // r
            if isinstance(n.op, ast.Mod):
                return 0 if r == 0 else l % r
            if isinstance(n.op, ast.BitAnd):
                return l & r
            if isinstance(n.op, ast.BitOr):
                return l | r
            if isinstance(n.op, ast.BitXor):
                return l ^ r
            if isinstance(n.op, ast.LShift):
                return l << r
            if isinstance(n.op, ast.RShift):
                return l >> r
        if isinstance(n, ast.BoolOp):
            vals = [_eval(v) for v in n.values]
            return int(all(vals) if isinstance(n.op, ast.And) else any(vals))
        if isinstance(n, ast.Compare):
            cur = _eval(n.left)
            for op, comp in zip(n.ops, n.comparators):
                nxt = _eval(comp)
                ok = (
                    (cur == nxt) if isinstance(op, ast.Eq) else
                    (cur != nxt) if isinstance(op, ast.NotEq) else
                    (cur < nxt) if isinstance(op, ast.Lt) else
                    (cur <= nxt) if isinstance(op, ast.LtE) else
                    (cur > nxt) if isinstance(op, ast.Gt) else
                    (cur >= nxt)
                )
                if not ok:
                    return 0
                cur = nxt
            return 1
        if isinstance(n, ast.IfExp):
            return _eval(n.body) if _eval(n.test) else _eval(n.orelse)
        if isinstance(n, ast.Call):
            fn = _SAFE_FUNCS[n.func.id]
            return int(fn(*[_eval(a) for a in n.args]))
        raise ValueError("Không tính được biểu thức oracle.")

    return int(_eval(tree))


def reconcile_combinational_oracle(c: dict, request_text: str = "") -> bool:
    """Recompute combinational case outputs deterministically using an explicit or inferred safe oracle,
    eliminating small-LLM binary counting / arithmetic hallucinations in testbench vectors.
    """
    if not isinstance(c, dict) or c.get("clock") is not None:
        return False
    inputs = c.get("inputs") or {}
    outputs = c.get("outputs") or {}
    cases = c.get("cases")
    if not isinstance(inputs, dict) or not isinstance(outputs, dict) or not isinstance(cases, list):
        return False

    oracle = c.get("oracle")
    sample_env = {k: 0 for k in inputs}
    # Validate explicit LLM oracle first; if missing or unparseable, fall back to deterministic inference
    if isinstance(oracle, dict) and set(oracle.keys()) == set(outputs.keys()):
        try:
            for out_k, expr in oracle.items():
                safe_eval_expr(expr, sample_env, port_widths=inputs)
        except Exception:
            oracle = None
    else:
        oracle = None

    # Infer deterministic oracle for canonical combinational patterns when LLM omitted or miswrote `oracle`
    norm_text = remove_vietnamese_accents(f"{request_text} {c.get('behavior', '')}").lower()
    if oracle is None and len(outputs) == 1:
        out_name, out_w = next(iter(outputs.items()))
        max_out = (1 << out_w) - 1
        if len(inputs) == 1:
            in_name, in_w = next(iter(inputs.items()))
            if re.search(r"dem so (?:luong )?bit 1|popcount|population count|count.*ones", norm_text):
                oracle = {out_name: f"bit_count({in_name})"}
            elif re.search(r"nhi phan sang gray|binary to gray", norm_text):
                oracle = {out_name: f"gray({in_name})"}
            elif re.search(r"gray sang nhi phan|gray to binary", norm_text):
                oracle = {out_name: f"gray_to_bin({in_name})"}
            elif out_w == 1 and re.search(r"parity chan|even parity", norm_text):
                oracle = {out_name: f"bit_count({in_name}) & 1"}
            elif out_w == 1 and re.search(r"parity le|odd parity", norm_text):
                oracle = {out_name: f"(bit_count({in_name}) & 1) ^ 1"}
            elif out_w == (1 << in_w) and re.search(r"decoder|giai ma|one[- ]?hot", norm_text) and not re.search(r"thap|low|7\s*(?:doan|thanh)|bcd", norm_text):
                oracle = {out_name: f"1 << {in_name}"}
            else:
                # Extract explicit single-input lookup tables from prompt (handles renamed single input like bcd -> din)
                lut_pairs = re.findall(
                    r"(?:\b[a-zA-Z_]\w*\s*=\s*|(?<![\w']))(\d+)\s*(?:->|:)\s*(?:[a-zA-Z_]\w*\s*=\s*)?(\d+'[bBhHdD][0-9a-fA-F_]+)",
                    request_text,
                )
                if len(lut_pairs) >= 4:
                    def_m = re.search(r"(?:default|con lai|>\s*\d+|khac)[^.;\n]{0,40}?(\d+'[bBhHdD][0-9a-fA-F_]+)", request_text, re.I)
                    def_lit = def_m.group(1) if def_m else "0"
                    body = ", ".join(f"{k}: {v}" for k, v in lut_pairs) + f", default: {def_lit}"
                    oracle = {out_name: f"case({in_name}) {body} endcase"}
        elif len(inputs) == 2:
            p1, p2 = list(inputs.keys())
            if re.search(r"cong bao hoa|saturating add|\ba\s*\+\s*b\b.*bao hoa", norm_text):
                oracle = {out_name: f"min({max_out}, {p1} + {p2})"}
            elif re.search(r"tru bao hoa|saturating sub|chan duoi o 0", norm_text):
                oracle = {out_name: f"max(0, {p1} - {p2})"}
            elif re.search(r"hieu tuyet doi|chenh tuyet doi|absolute diff", norm_text):
                oracle = {out_name: f"abs({p1} - {p2})"}
            elif re.search(r"decoder|giai ma", norm_text) and not re.search(r"thap|low", norm_text):
                en_cands = [p for p in (p1, p2) if inputs[p] == 1 and re.fullmatch(r"en|enable", p, re.I)]
                if len(en_cands) == 1:
                    en_p = en_cands[0]
                    d_p = p2 if en_p == p1 else p1
                    if out_w == (1 << inputs[d_p]):
                        oracle = {out_name: f"(1 << {d_p}) if {en_p} else 0"}

    if not isinstance(oracle, dict) or set(oracle.keys()) != set(outputs.keys()):
        return False

    # Verify every expression parses cleanly over input names
    try:
        for out_k, expr in oracle.items():
            safe_eval_expr(expr, sample_env, port_widths=inputs)
    except Exception:
        return False

    # Add informative boundary vectors (all-0, all-1, alternating 0x55/0xAA, multi-input corners)
    if len(inputs) == 1:
        in_name, w = next(iter(inputs.items()))
        mask = (1 << w) - 1
        seen_ins = {case.get("in", {}).get(in_name) for case in cases if isinstance(case, dict)}
        for extra in (0, 1, mask, mask & 0x55555555, mask & 0xAAAAAAAA):
            if 0 <= extra <= mask and extra not in seen_ins and len(cases) < 20:
                cases.append({"in": {in_name: extra}, "out": {k: 0 for k in outputs}})
                seen_ins.add(extra)
    elif 2 <= len(inputs) <= 6 and len(cases) < 8:
        in_keys = list(inputs.keys())
        seen_tuples = {
            tuple(case.get("in", {}).get(k, 0) for k in in_keys)
            for case in cases
            if isinstance(case, dict) and isinstance(case.get("in"), dict)
        }
        for s_idx in range(8):
            cand = {
                k: (((s_idx * (17 + 7 * ki)) + (0 if s_idx == 0 else ((1 << inputs[k]) - 1 if s_idx == 1 else ki + s_idx))) & ((1 << inputs[k]) - 1))
                for ki, k in enumerate(in_keys)
            }
            tup = tuple(cand[k] for k in in_keys)
            if tup not in seen_tuples and len(cases) < 16:
                cases.append({"in": cand, "out": {k: 0 for k in outputs}})
                seen_tuples.add(tup)

    reconciled_any = False
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("in"), dict):
            continue
        env = {k: int(case["in"][k]) for k in inputs if k in case["in"]}
        if len(env) != len(inputs):
            continue
        new_out = {}
        for out_k, expr in oracle.items():
            ow = outputs[out_k]
            val = safe_eval_expr(expr, env, port_widths=inputs) & ((1 << ow) - 1)
            new_out[out_k] = val
        case["out"] = new_out
        reconciled_any = True
    c["oracle"] = oracle
    return reconciled_any


def reconcile_sequential_oracle(c: dict, request_text: str = "") -> bool:
    """Deterministically synthesize or repair sequential/FSM test vectors when a small LLM
    produces degenerate (all-zero) or miscounted state transitions.
    """
    if not isinstance(c, dict) or not isinstance(c.get("clock"), dict):
        return False
    inputs = c.get("inputs") or {}
    outputs = c.get("outputs") or {}
    clk_name = c["clock"].get("name")
    rst_name = c.get("synchronous_reset")
    cases = c.get("cases")
    if not isinstance(inputs, dict) or not isinstance(outputs, dict) or not clk_name:
        return False

    raw_text = f"{c.get('top', '')}\n{request_text}\n{c.get('behavior', '')}"
    norm_text = remove_vietnamese_accents(raw_text).lower()
    drives = [k for k in inputs if k != clk_name]

    # Check if existing cases are empty or degenerate (every output stays 0 across all steps)
    all_zero_outputs = (
        isinstance(cases, list)
        and len(cases) >= 2
        and all(
            isinstance(cs, dict)
            and isinstance(cs.get("out"), dict)
            and all(v == 0 for v in cs["out"].values())
            for cs in cases
        )
    )
    needs_cases = (not isinstance(cases, list)) or (len(cases) == 0) or all_zero_outputs
    async_rst_cfg = c.get("asynchronous_reset") if isinstance(c.get("asynchronous_reset"), dict) else None
    any_rst = rst_name or (async_rst_cfg.get("name") if async_rst_cfg else None)
    rst_active = (0 if async_rst_cfg.get("edge") == "negedge" else 1) if (not rst_name and async_rst_cfg) else 1
    rst_idle = 1 - rst_active

    # 1. Vending Machine FSM pattern (2-bit coin input + dispense [& optional change] outputs)
    coin_ports = [p for p in drives if p != rst_name and inputs.get(p) == 2]
    disp_ports = [p for p in outputs if re.search(r"dispense|nha|out|ban|hang|nuoc", p, re.I)]
    chg_ports = [p for p in outputs if re.search(r"change|thoi|du|refund", p, re.I)]
    if (
        rst_name
        and len(coin_ports) == 1
        and disp_ports
        and re.search(r"ban hang|ban nuoc|vending|lon nuoc|thoi tien|menh gia|\bcoin\b", norm_text)
    ):
        coin_p = coin_ports[0]
        disp_p = disp_ports[0]
        chg_p = chg_ports[0] if chg_ports else None

        # Extract coin denominations (default 5, 10) and price (default v1 + v2)
        m_v1 = re.search(r"01\s*[:=-]\s*(?:bo\s*|nhan\s*)?(\d+)", norm_text)
        m_v2 = re.search(r"10\s*[:=-]\s*(?:bo\s*|nhan\s*)?(\d+)", norm_text)
        m_price = (
            re.search(r"gia\b[^.;,\n]{0,30}?(?:la|=|:)\s*(\d+)", norm_text)
            or re.search(r"dat\s+(\d+)\s*k?\s+thi\s+(?:bat\s+)?dispense", norm_text)
            or re.search(r"gia\s+(\d+)\s*(?:k|dong|xu)\b", norm_text)
        )
        v1 = max(1, int(m_v1.group(1)) if m_v1 else 5)
        v2 = max(1, int(m_v2.group(1)) if m_v2 else 10)
        price = max(1, int(m_price.group(1)) if m_price else (v1 + v2))

        # Dynamically construct a chronological stimulus guaranteed to exercise:
        # 1) sync reset, 2) exact/threshold dispense, 3) idle hold, 4) overpayment change (if possible), 5) reset priority
        stim = [(1, 0)]
        # Sequence A: reach >= price using v1 followed by v2s
        cur_s = v1
        stim.append((0, 1))
        while cur_s < price and len(stim) < 10:
            cur_s += v2
            stim.append((0, 2))
        stim.append((0, 0))  # idle cycle after dispense
        # Sequence B: reach overpayment (> price) by approaching price with v1s/v2s then inserting max(v1, v2)
        big_c = 2 if v2 >= v1 else 1
        big_v = max(v1, v2)
        small_c = 1 if v1 <= v2 else 2
        small_v = min(v1, v2)
        cur_s = 0
        while cur_s + big_v <= price and len(stim) < 18:
            step_c = small_c if (cur_s + small_v < price and (cur_s + small_v + big_v) > price) else big_c
            cur_s += small_v if step_c == small_c else big_v
            stim.append((0, step_c))
            if cur_s >= price:
                cur_s = 0
                break
        if cur_s < price and len(stim) < 19:
            stim.append((0, big_c))  # triggers tot = cur_s + big_v > price when possible
        stim.extend([(0, small_c), (0, 0), (1, big_c)])  # partial accumulate -> hold -> sync reset priority
        acc = 0
        prev_disp, prev_chg = 0, 0
        rebuilt = []
        for idx, (r_val, c_val) in enumerate(stim):
            in_map = {p: 0 for p in drives}
            in_map[rst_name] = r_val
            in_map[coin_p] = c_val
            if r_val == 1:
                acc = 0
                d_val, ch_val = 0, 0
            else:
                add = v1 if c_val == 1 else (v2 if c_val == 2 else 0)
                tot = acc + add
                if tot >= price:
                    d_val = 1
                    ch_val = 1 if tot > price else 0
                    acc = 0
                else:
                    d_val = 0
                    ch_val = 0
                    acc = tot
            out_map = {k: 0 for k in outputs}
            out_map[disp_p] = d_val
            if chg_p:
                out_map[chg_p] = ch_val
            step_obj = {"in": in_map, "out": out_map}
            if idx == 3:
                # Verify synchronous output holds until active edge
                bef = {disp_p: prev_disp}
                if chg_p:
                    bef[chg_p] = prev_chg
                step_obj["before"] = bef
            prev_disp, prev_chg = d_val, ch_val
            rebuilt.append(step_obj)

        c["cases"] = rebuilt
        chg_rule = f", {chg_p}=1 nếu tổng mới > {price} (ngược lại {chg_p}=0)" if chg_p else ""
        c["behavior"] = (
            f"Mạch tuần tự đồng bộ tại cạnh lên {clk_name} (dùng trực tiếp thanh ghi tích lũy acc, KHÔNG tách state IDLE/ACCEPTING/DISPENSING gây trễ 1 chu kỳ): "
            f"nếu {rst_name}=1 thì acc=0, {disp_p}=0"
            + (f", {chg_p}=0" if chg_p else "")
            + f". Khi {rst_name}=0, tính ngay tổng mới = acc + mệnh giá {coin_p} (00->0, 01->{v1}, 10->{v2}, 11->0): "
            f"ngay tại cạnh lên {clk_name} đó, nếu tổng mới >= {price} thì gán {disp_p}<=1{chg_rule} và đưa acc<=0; "
            f"nếu tổng mới < {price} thì lưu acc<=tổng mới và gán {disp_p}<=0"
            + (f", {chg_p}<=0." if chg_p else ".")
        )
        return True

    # 2. Sequence Detector Moore FSM pattern (1-output or 2-output with state_out, overlapping or non-overlapping)
    pat_m = re.search(r"chuoi(?:\s+bit)?(?:\s+noi tiep)?\s+['\"]?([01]{3,8})['\"]?|sequence\s+['\"]?([01]{3,8})['\"]?", norm_text)
    din_ports = [p for p in drives if p != any_rst and inputs.get(p) == 1]
    if any_rst in drives and pat_m and len(din_ports) == 1:
        bits = pat_m.group(1) or pat_m.group(2)
        L = len(bits)
        din_p = din_ports[0]
        non_overlap = bool(re.search(r"non[- ]?overlapping|khong chong lap", norm_text))

        def _next_moore_state(st_cur: int, b_ch: str) -> int:
            if st_cur == L and non_overlap:
                return 0
            cand = bits[:st_cur] + b_ch
            for k in range(min(L, len(cand)), -1, -1):
                if cand.endswith(bits[:k]):
                    return k
            return 0

        if len(outputs) == 1 and list(outputs.values()) == [1]:
            out_p = next(iter(outputs))
            if not non_overlap:
                stream = [int(ch) for ch in (bits + bits[-2:] + "0" + bits)]
                rebuilt = [{"in": {any_rst: rst_active, din_p: 0}, "out": {out_p: 0}}]
                hist = ""
                for b in stream[:18]:
                    hist += str(b)
                    exp = int(hist.endswith(bits))
                    rebuilt.append({"in": {any_rst: rst_idle, din_p: b}, "out": {out_p: exp}})
            else:
                stream_str = (bits + "0" + bits[:1] + bits[:1] + "00" + bits + "1" + bits + "0")[:18]
                rebuilt = [{"in": {any_rst: rst_active, din_p: 0}, "out": {out_p: 0}}]
                st = 0
                for ch in stream_str:
                    st = _next_moore_state(st, ch)
                    rebuilt.append({"in": {any_rst: rst_idle, din_p: int(ch)}, "out": {out_p: int(st == L)}})
                trans = ", ".join(
                    f"S{s}:({din_p}=0->S{_next_moore_state(s, '0')},{din_p}=1->S{_next_moore_state(s, '1')})"
                    for s in range(L + 1)
                )
                sw_min = max(1, L.bit_length())
                c["behavior"] = (
                    f"FSM Moore khong chong lap (non-overlapping) phat hien chuoi '{bits}' tai canh {c['clock']['edge']} {clk_name}: "
                    f"dung {L + 1} trang thai reg [{sw_min - 1}:0] state (S0..S{L}), "
                    f"khi {any_rst}={rst_active} thi state<=S0; assign {out_p}=(state==S{L}). "
                    f"Bang chuyen trang thai: {trans}."
                )
            c["cases"] = rebuilt
            return True

        if len(outputs) == 2:
            det_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"detect|match|found|hit|valid|out|y", p, re.I)]
            state_cands = [p for p in outputs if p not in det_cands and outputs.get(p, 0) >= 2 and re.search(r"state", p, re.I)]
            if len(det_cands) == 1 and len(state_cands) == 1 and (1 << outputs[state_cands[0]]) > L:
                det_p = det_cands[0]
                state_p = state_cands[0]
                sw = outputs[state_p]
                stream_str = (bits + "0" + bits[:1] + bits[:1] + "00" + bits + "1" + bits + "0")[:18]
                rebuilt = [{"in": {any_rst: rst_active, din_p: 0}, "out": {det_p: 0, state_p: 0}}]
                st = 0
                for ch in stream_str:
                    st = _next_moore_state(st, ch)
                    rebuilt.append({"in": {any_rst: rst_idle, din_p: int(ch)}, "out": {det_p: int(st == L), state_p: st}})
                enc_str = ", ".join(f"S{s}={sw}'d{s}" for s in range(L + 1))
                trans = ", ".join(
                    f"S{s}:({din_p}=0->S{_next_moore_state(s, '0')},{din_p}=1->S{_next_moore_state(s, '1')})"
                    for s in range(L + 1)
                )
                mode_lbl = "khong chong lap (non-overlapping)" if non_overlap else "chong lap (overlapping)"
                c["cases"] = rebuilt
                c["behavior"] = (
                    f"FSM Moore {mode_lbl} phat hien chuoi '{bits}' tai canh {c['clock']['edge']} {clk_name}: "
                    f"dung localparam [{sw - 1}:0] {enc_str}; "
                    f"khi {any_rst}={rst_active} thi state<=S0; "
                    f"ngo ra to hop assign {state_p}=state; assign {det_p}=(state==S{L}); (khong tre 1 chu ky). "
                    f"Bang chuyen trang thai: {trans}."
                )
                return True

    # 3. Asynchronous-reset binary counter with optional enable (prevents off-by-one case tables)
    async_rst = c.get("asynchronous_reset")
    if (
        isinstance(async_rst, dict)
        and async_rst.get("name") in drives
        and len(outputs) == 1
        and re.search(r"\b(?:bo dem|mach dem|dem|counter)\b", norm_text)
        and not re.search(r"\b(?:len xuong|up down|gray|bcd|mod)\b", norm_text)
    ):
        ar_name = async_rst["name"]
        ar_active = 0 if async_rst.get("edge") == "negedge" else 1
        ar_idle = 1 - ar_active
        other_in = [p for p in drives if p != ar_name]
        if len(other_in) <= 1:
            en_p = other_in[0] if other_in else None
            out_p, out_w = next(iter(outputs.items()))
            mask = (1 << out_w) - 1
            seq_steps = [
                (ar_active, 0),
                (ar_idle, 0),
                (ar_idle, 1),
                (ar_idle, 1),
                (ar_idle, 0),
                (ar_idle, 1),
                (ar_active, 1),
            ]
            cnt_v = 0
            rebuilt = []
            for r_v, e_v in seq_steps:
                in_d = {ar_name: r_v}
                if en_p:
                    in_d[en_p] = e_v
                if r_v == ar_active:
                    cnt_v = 0
                elif (en_p is None) or e_v == 1:
                    cnt_v = (cnt_v + 1) & mask
                rebuilt.append({"in": in_d, "out": {out_p: cnt_v}})
            c["cases"] = rebuilt
            return True

    # 4. Standard UART TX 8-N-1 (1 bit per clock cycle / bit-clock mode when no multi-cycle baud divider is requested)
    if (
        any_rst in drives
        and re.search(r"\buart\b|\b8[- ]?n[- ]?1\b|\btx_serial\b", norm_text)
        and not re.search(r"\buart[_\s]*rx\b|\bbo thu\b|\brx_serial\b|\brx_data\b|\bparity chan\b|\bparity le\b", norm_text)
        and not re.search(
            r"\b(?:9600|19200|38400|57600|115200|\d+\s*div|chia\s*(?:tan|he so)\s*[2-9]|clks_per_bit\s*[:=]\s*[2-9])\b",
            norm_text,
        )
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        start_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.search(r"start|en|wr|send|trig|go", p, re.I)]
        data_cands = [p for p in non_rst_in if 5 <= inputs.get(p, 0) <= 9]
        tx_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"tx_serial|^tx$|serial|dout|txd", p, re.I)]
        busy_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"busy|active", p, re.I)]
        allowed_outs = set(tx_cands[:1]) | set(busy_cands[:1])
        if (
            len(start_cands) == 1
            and len(data_cands) == 1
            and len(non_rst_in) == 2
            and tx_cands
            and set(outputs.keys()) == allowed_outs
        ):
            st_p = start_cands[0]
            dt_p = data_cands[0]
            dt_w = inputs[dt_p]
            tx_p = tx_cands[0]
            bz_p = busy_cands[0] if busy_cands else None
            sample_val = 0xA5 & ((1 << dt_w) - 1)
            frame_bits = [0] + [(sample_val >> bi) & 1 for bi in range(dt_w)] + [1]

            def _mk_out(tx_v: int, bz_v: int) -> dict:
                d_o = {tx_p: tx_v}
                if bz_p:
                    d_o[bz_p] = bz_v
                return d_o

            rebuilt = [
                {"in": {any_rst: rst_active, st_p: 0, dt_p: 0}, "out": _mk_out(1, 0)},
                {"in": {any_rst: rst_idle, st_p: 0, dt_p: sample_val}, "out": _mk_out(1, 0)},
                {"in": {any_rst: rst_idle, st_p: 1, dt_p: sample_val}, "out": _mk_out(frame_bits[0], 1)},
            ]
            for fbit in frame_bits[1:]:
                rebuilt.append({"in": {any_rst: rst_idle, st_p: 0, dt_p: 0}, "out": _mk_out(fbit, 1)})
            # Cycle immediately after Stop bit returns to IDLE (tx=1, busy=0)
            rebuilt.append({"in": {any_rst: rst_idle, st_p: 0, dt_p: 0}, "out": _mk_out(1, 0)})
            c["cases"] = rebuilt
            bz_desc = f", giữ {bz_p}=1 xuyên suốt đủ {dt_w + 2} chu kỳ truyền rồi hạ {bz_p}=0 khi về IDLE" if bz_p else ""
            c["behavior"] = (
                f"Bộ phát UART TX {dt_w}-N-1 đồng bộ cạnh {c['clock']['edge']} {clk_name} (1 bit mỗi chu kỳ clock): "
                f"khi {any_rst}={rst_active} hoặc đang rảnh thì {tx_p}=1"
                + (f", {bz_p}=0" if bz_p else "")
                + f". Khi đang rảnh và {st_p}=1: chốt {dt_p}, phát ngay Start bit ({tx_p}=0) ở chu kỳ 1, "
                f"8 chu kỳ tiếp theo lần lượt phát {dt_p}[0] đến {dt_p}[{dt_w - 1}] (LSB trước), "
                f"chu kỳ thứ {dt_w + 2} phát Stop bit ({tx_p}=1){bz_desc}."
            )
            return True

    # 5. Synchronous Binary / Modulo-N Counter when planner cases are empty or degenerate
    if (
        needs_cases
        and rst_name
        and len(outputs) == 1
        and re.search(r"\b(?:bo dem|mach dem|counter|dem thap phan|dem mod)\b", norm_text)
        and not re.search(r"\b(?:len xuong|up down|gray|bit 1|johnson|ring|lfsr)\b|nhap nhay|blink|debounc|chong\s*(?:doi|rung)|khu\s*rung", norm_text)
    ):
        other_in = [p for p in drives if p != rst_name]
        if len(other_in) <= 1 and (not other_in or inputs.get(other_in[0]) == 1):
            en_p = other_in[0] if other_in else None
            out_p, out_w = next(iter(outputs.items()))
            m_mod = re.search(r"\bmod(?:ulo)?[- _]?(\d+)\b|0\s*den\s*(\d+)", norm_text)
            if m_mod:
                mod_n = int(m_mod.group(1)) if m_mod.group(1) else (int(m_mod.group(2)) + 1)
            elif "thap phan" in norm_text or "decade" in norm_text:
                mod_n = 10
            else:
                mod_n = 1 << out_w
            mod_n = max(2, min(mod_n, 1 << out_w))
            rebuilt = []
            cnt_v = 0
            steps = [(1, 0)] + [(0, 1)] * min(12, mod_n + 2)
            for r_v, e_v in steps:
                in_d = {rst_name: r_v}
                if en_p:
                    in_d[en_p] = e_v
                if r_v == 1:
                    cnt_v = 0
                elif en_p is None or e_v == 1:
                    cnt_v = 0 if (cnt_v + 1 >= mod_n) else (cnt_v + 1)
                rebuilt.append({"in": in_d, "out": {out_p: cnt_v}})
            c["cases"] = rebuilt
            return True

    # 6. Rising-Edge Detector when planner cases are empty or degenerate
    if (
        needs_cases
        and any_rst in drives
        and len(outputs) == 1
        and re.search(r"phat hien canh len|tach canh len|rising edge detect", norm_text)
    ):
        other_in = [p for p in drives if p != any_rst]
        if len(other_in) == 1 and inputs.get(other_in[0]) == 1:
            d_p = other_in[0]
            out_p = next(iter(outputs))
            rebuilt = [
                {"in": {any_rst: rst_active, d_p: 0}, "out": {out_p: 0}},
                {"in": {any_rst: rst_idle, d_p: 0}, "out": {out_p: 0}},
                {"in": {any_rst: rst_idle, d_p: 1}, "out": {out_p: 1}},
                {"in": {any_rst: rst_idle, d_p: 1}, "out": {out_p: 0}},
                {"in": {any_rst: rst_idle, d_p: 0}, "out": {out_p: 0}},
                {"in": {any_rst: rst_idle, d_p: 1}, "out": {out_p: 1}},
            ]
            c["cases"] = rebuilt
            return True

    # 7. Synchronous FIFO (wr_en, rd_en, din -> dout, full, empty)
    if (
        any_rst in drives
        and re.search(r"\bfifo\b|hang doi", norm_text)
        and not re.search(r"\basyn\w*\b|bat dong bo fifo|2\s*clock", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        wr_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.search(r"wr|write|push|en_w", p, re.I)]
        rd_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.search(r"rd|read|pop|en_r", p, re.I)]
        din_cands = [p for p in non_rst_in if inputs.get(p, 0) >= 2 and p not in wr_cands and p not in rd_cands]
        dout_cands = [p for p in outputs if outputs.get(p, 0) >= 2]
        full_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"full|day", p, re.I)]
        empty_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"empty|rong", p, re.I)]
        if (
            len(wr_cands) == 1
            and len(rd_cands) == 1
            and len(din_cands) == 1
            and len(non_rst_in) == 3
            and len(dout_cands) == 1
            and len(full_cands) == 1
            and len(empty_cands) == 1
            and len(outputs) == 3
            and inputs[din_cands[0]] == outputs[dout_cands[0]]
        ):
            wr_p, rd_p, di_p = wr_cands[0], rd_cands[0], din_cands[0]
            do_p, fu_p, em_p = dout_cands[0], full_cands[0], empty_cands[0]
            dw = inputs[di_p]
            m_dep = re.search(r"(?:sau|depth|kich thuoc)\s*(\d+)|\b(\d+)\s*x\s*\d+\b", norm_text)
            depth = int(m_dep.group(1) or m_dep.group(2)) if m_dep else 8
            depth = max(2, min(depth, 64))
            v1 = 0xA5 & ((1 << dw) - 1) or 1
            v2 = 0x3C & ((1 << dw) - 1) or min(2, (1 << dw) - 1)

            rebuilt = [
                {"in": {any_rst: rst_active, wr_p: 0, rd_p: 0, di_p: 0}, "out": {do_p: 0, fu_p: 0, em_p: 1}},
                {"in": {any_rst: rst_idle, wr_p: 1, rd_p: 0, di_p: v1}, "out": {do_p: 0, fu_p: int(1 == depth), em_p: 0}},
                {"in": {any_rst: rst_idle, wr_p: 1, rd_p: 0, di_p: v2}, "out": {do_p: 0, fu_p: int(2 == depth), em_p: 0}},
                {"in": {any_rst: rst_idle, wr_p: 0, rd_p: 1, di_p: 0}, "out": {do_p: v1, fu_p: 0, em_p: 0}},
                {"in": {any_rst: rst_idle, wr_p: 0, rd_p: 1, di_p: 0}, "out": {do_p: v2, fu_p: 0, em_p: 1}},
                {"in": {any_rst: rst_idle, wr_p: 0, rd_p: 0, di_p: 0}, "out": {do_p: v2, fu_p: 0, em_p: 1}},
            ]
            c["cases"] = rebuilt
            c["behavior"] = (
                f"Bộ đệm Synchronous FIFO sâu {depth} phần tử {dw}-bit tại cạnh {c['clock']['edge']} {clk_name}: "
                f"khi {any_rst}={rst_active} thì con trỏ wr_ptr=0, rd_ptr=0, cnt=0, thanh ghi {do_p}=0 ({em_p}=1, {fu_p}=0). "
                f"Khi {any_rst}={rst_idle}: nếu {wr_p}=1 và !{fu_p} thì ghi {di_p} vào mem[wr_ptr] và tăng wr_ptr; "
                f"nếu {rd_p}=1 và !{em_p} thì chốt đồng bộ {do_p} <= mem[rd_ptr] và tăng rd_ptr; "
                f"cập nhật cnt (+1 khi chỉ ghi, -1 khi chỉ đọc), {fu_p}=(cnt=={depth}), {em_p}=(cnt==0)."
            )
            return True

    # 7b. Synchronous Simple Dual-Port RAM (wr_en, wr_addr, rd_addr, din, [rd_en] -> dout)
    if re.search(r"\bram\b|dual[- _]?port|bo nho|sram|bram", norm_text) and not re.search(r"\bfifo\b|hang doi", norm_text):
        non_rst_in = [p for p in drives if p != any_rst]
        wr_en_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.fullmatch(r"wr_en|we|write_en|we_a|en_w", p, re.I)]
        rd_en_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.fullmatch(r"rd_en|re|read_en|en_r", p, re.I)]
        wr_addr_cands = [p for p in non_rst_in if re.fullmatch(r"wr_addr|waddr|addr_a", p, re.I)]
        rd_addr_cands = [p for p in non_rst_in if re.fullmatch(r"rd_addr|raddr|addr_b", p, re.I)]
        din_cands = [p for p in non_rst_in if inputs.get(p, 0) >= 2 and re.fullmatch(r"din|data_in|wdata|din_a", p, re.I)]
        dout_cands = [p for p in outputs if outputs.get(p, 0) >= 2 and re.fullmatch(r"dout|data_out|rdata|dout_b|q", p, re.I)]
        if (
            len(wr_en_cands) == 1
            and len(wr_addr_cands) == 1
            and len(rd_addr_cands) == 1
            and len(din_cands) == 1
            and len(dout_cands) == 1
            and len(outputs) == 1
            and inputs[din_cands[0]] == outputs[dout_cands[0]]
            and inputs[wr_addr_cands[0]] == inputs[rd_addr_cands[0]]
            and len(rd_en_cands) <= 1
            and len(non_rst_in) == (4 + len(rd_en_cands))
        ):
            we_p = wr_en_cands[0]
            re_p = rd_en_cands[0] if rd_en_cands else None
            wa_p, ra_p = wr_addr_cands[0], rd_addr_cands[0]
            di_p, do_p = din_cands[0], dout_cands[0]
            dw, aw = inputs[di_p], inputs[wa_p]
            mask_d = (1 << dw) - 1
            a1, a2 = 1 & ((1 << aw) - 1), 2 & ((1 << aw) - 1)
            v1 = (0xA5 & mask_d) or 1
            v2 = (0x3C & mask_d) or min(2, mask_d)

            def _mk_in(we_v, wa_v, ra_v, di_v, re_v=0, rst_v=None):
                d = {we_p: we_v, wa_p: wa_v, ra_p: ra_v, di_p: di_v}
                if re_p:
                    d[re_p] = re_v
                if any_rst and rst_v is not None:
                    d[any_rst] = rst_v
                return d

            if needs_cases:
                rebuilt = [
                    {"in": _mk_in(1, a1, a1, v1, 0, rst_idle), "out": {do_p: 0}},
                    {"in": _mk_in(1, a2, a1, v2, 1, rst_idle), "out": {do_p: v1}},
                    {"in": _mk_in(0, a2, a2, 0, 1, rst_idle), "out": {do_p: v2}},
                    {"in": _mk_in(0, a1, a1, 0, 1, rst_idle), "out": {do_p: v1}},
                ]
                if any_rst:
                    rebuilt.insert(0, {"in": _mk_in(0, 0, 0, 0, 0, rst_active), "out": {do_p: 0}})
                c["cases"] = rebuilt
                c["verification_mode"] = "smoke_vectors"
                c["behavior"] = (
                    f"Bộ nhớ Dual-Port RAM đồng bộ {1 << aw}x{dw}-bit tại cạnh {c['clock']['edge']} {clk_name}: "
                    f"sử dụng MỘT khối always duy nhất để ghi mem[{wa_p}] <= {di_p} khi {we_p}=1 (tránh lỗi Quartus 10028); "
                    f"đọc đồng bộ {do_p} <= mem[{ra_p}]"
                    + (f" khi {re_p}=1." if re_p else ".")
                )
                return True

    # 8. 1-Way Traffic Light FSM (clk, rst -> xanh/green, vang/yellow, do/red)
    if (
        any_rst in drives
        and len(drives) == 1
        and len(outputs) == 3
        and all(w == 1 for w in outputs.values())
        and re.search(r"den giao thong|traffic light", norm_text)
    ):
        g_cands = [p for p in outputs if re.search(r"xanh|green", p, re.I)]
        y_cands = [p for p in outputs if re.search(r"vang|yellow|amber", p, re.I)]
        r_cands = [p for p in outputs if re.search(r"^do$|_do$|red", p, re.I)]
        if len(g_cands) == 1 and len(y_cands) == 1 and len(r_cands) == 1:
            gp, yp, rp = g_cands[0], y_cands[0], r_cands[0]
            tl_text = re.sub(r"\([^)]*\)", " ", norm_text)
            mg = re.search(r"(?:\bxanh\b|\bgreen\b)(?:\s+(?:trong|la|du))?\s*(\d+)\s*chu\s*ky", tl_text)
            my = re.search(r"(?:\bvang\b|\byellow\b)(?:\s+(?:trong|la|du))?\s*(\d+)\s*chu\s*ky", tl_text)
            mr = re.search(r"(?:\bdo\b|\bred\b)(?:\s+(?:trong|la|du))?\s*(\d+)\s*chu\s*ky", tl_text)
            g_cyc = max(1, int(mg.group(1)) if mg else 3)
            y_cyc = max(1, int(my.group(1)) if my else 1)
            r_cyc = max(1, int(mr.group(1)) if mr else 3)
            if g_cyc + y_cyc + r_cyc <= 24:
                def _tl_out(color: str) -> dict:
                    return {gp: int(color == "G"), yp: int(color == "Y"), rp: int(color == "R")}

                cyc_map = {"G": g_cyc, "Y": y_cyc, "R": r_cyc}
                lbl_map = {"G": ("S_XANH", "XANH", gp), "Y": ("S_VANG", "VÀNG", yp), "R": ("S_DO", "ĐỎ", rp)}
                # Infer color transition order dynamically from the cycle clause (falls back to G -> Y -> R)
                m_cycle = re.search(r"(?:chu trinh|thu tu|lan luot|giu\s+(?:do|xanh|vang)|lap\s+tuan\s+tu).*", tl_text)
                ord_src = m_cycle.group(0) if m_cycle else tl_text
                pos_hits = []
                for code, pat in (("R", r"\b(?:do|red)\b"), ("Y", r"\b(?:vang|yellow)\b"), ("G", r"\b(?:xanh|green)\b")):
                    mh = re.search(pat, ord_src)
                    if mh:
                        pos_hits.append((mh.start(), code))
                if len(pos_hits) == 3:
                    pos_hits.sort(key=lambda x: x[0])
                    order = [code for _, code in pos_hits]
                else:
                    order = ["G", "Y", "R"]
                c0, c1, c2 = order
                rebuilt = [{"in": {any_rst: rst_active}, "out": _tl_out(c0)}]
                for _ in range(cyc_map[c0] - 1):
                    rebuilt.append({"in": {any_rst: rst_idle}, "out": _tl_out(c0)})
                for _ in range(cyc_map[c1]):
                    rebuilt.append({"in": {any_rst: rst_idle}, "out": _tl_out(c1)})
                for _ in range(cyc_map[c2]):
                    rebuilt.append({"in": {any_rst: rst_idle}, "out": _tl_out(c2)})
                rebuilt.append({"in": {any_rst: rst_idle}, "out": _tl_out(c0)})
                c["cases"] = rebuilt
                s0, n0, p0 = lbl_map[c0]
                s1, n1, p1 = lbl_map[c1]
                s2, n2, p2 = lbl_map[c2]
                c["behavior"] = (
                    f"FSM đèn giao thông kiểu Moore tại cạnh {c['clock']['edge']} {clk_name} "
                    f"(giải mã ngõ ra tổ hợp từ thanh ghi state: assign {gp}=(state==S_XANH); assign {yp}=(state==S_VANG); assign {rp}=(state==S_DO) để không bị trễ 1 chu kỳ): "
                    f"khi {any_rst}={rst_active} thì state<={s0}, cnt<=0 ({p0}=1, 2 đèn còn lại=0, tính là chu kỳ 1/{cyc_map[c0]} của {n0}). "
                    f"Khi {any_rst}={rst_idle}, chuyển theo đúng thứ tự {n0} -> {n1} -> {n2} -> {n0}: "
                    f"giữ {s0} đủ {cyc_map[c0]} chu kỳ (chuyển {s1} khi cnt=={cyc_map[c0] - 1}), "
                    f"giữ {s1} đủ {cyc_map[c1]} chu kỳ (chuyển {s2} khi cnt=={cyc_map[c1] - 1}), "
                    f"giữ {s2} đủ {cyc_map[c2]} chu kỳ (quay lại {s0} khi cnt=={cyc_map[c2] - 1})."
                )
                return True

    # 9. Up/Down Binary Counter (clk, rst, up/dir [& optional en] -> q)
    if (
        any_rst in drives
        and len(outputs) == 1
        and re.search(r"len[_ ]?xuong|up[- _/]?down|(?:tang|len)[^.;\n]{0,25}(?:giam|xuong)", norm_text)
        and not re.search(r"\b(?:load|nap)\b", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        up_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.search(r"up|dir|mode|ud", p, re.I)]
        en_cands = [p for p in non_rst_in if inputs.get(p) == 1 and p not in up_cands and re.search(r"en|ce", p, re.I)]
        if len(up_cands) == 1 and len(non_rst_in) == (1 + len(en_cands)) and len(en_cands) <= 1:
            up_p = up_cands[0]
            en_p = en_cands[0] if en_cands else None
            out_p, out_w = next(iter(outputs.items()))
            mask = (1 << out_w) - 1
            up_is_one = not bool(re.search(rf"\b{re.escape(up_p)}\s*=\s*0\s*(?:thi\s*)?(?:dem\s*)?(?:tang|len)", norm_text))
            u_inc, u_dec = (1, 0) if up_is_one else (0, 1)
            steps = [
                (rst_active, 0, u_inc),
                (rst_idle, 1, u_inc),
                (rst_idle, 1, u_inc),
                (rst_idle, 0, u_inc),
                (rst_idle, 1, u_dec),
                (rst_idle, 1, u_dec),
                (rst_idle, 1, u_dec),
            ]
            cnt_v = 0
            rebuilt = []
            for r_v, e_v, u_v in steps:
                in_d = {any_rst: r_v, up_p: u_v}
                if en_p:
                    in_d[en_p] = e_v
                if r_v == rst_active:
                    cnt_v = 0
                elif en_p is None or e_v == 1:
                    cnt_v = ((cnt_v + 1) if u_v == u_inc else (cnt_v - 1)) & mask
                rebuilt.append({"in": in_d, "out": {out_p: cnt_v}})
            c["cases"] = rebuilt
            return True

    # 10. PWM Generator (clk, rst, duty[W-1:0] -> pwm_out) when cases are empty or degenerate
    if (
        needs_cases
        and any_rst in drives
        and len(outputs) == 1
        and list(outputs.values()) == [1]
        and re.search(r"\bpwm\b|do rong xung", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        if len(non_rst_in) == 1 and 2 <= inputs.get(non_rst_in[0], 0) <= 8:
            duty_p = non_rst_in[0]
            dw = inputs[duty_p]
            out_p = next(iter(outputs))
            half_d = 1 << (dw - 1)
            # Use smoke_vectors so both combinational `(cnt < duty)` and registered `pwm_out <= (cnt < duty)` pass cleanly!
            c["cases"] = []
            c["verification_mode"] = "smoke_vectors"
            return True

    # 11. N-Digit Password / Combination Door Lock FSM (clk, rst, valid/enter, key_in[W-1:0] -> unlock/mo_cua)
    if (
        any_rst in drives
        and len(outputs) == 1
        and list(outputs.values()) == [1]
        and re.search(r"khoa\s*(?:cua|so|ma)|mat khau|password|safe\s*lock|digital\s*lock|combination\s*lock", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        val_cands = [p for p in non_rst_in if inputs.get(p) == 1 and re.search(r"valid|enter|nhap|strobe|en|btn|press", p, re.I)]
        key_cands = [p for p in non_rst_in if 3 <= inputs.get(p, 0) <= 8 and p not in val_cands]
        if len(val_cands) == 1 and len(key_cands) == 1 and len(non_rst_in) == 2:
            val_p, key_p = val_cands[0], key_cands[0]
            key_w = inputs[key_p]
            out_p = next(iter(outputs))
            m_seq = (
                re.search(r"(\d+(?:\s*->\s*\d+){2,7})", norm_text)
                or re.search(r"(?:mat khau|day|lien tiep|co dinh)[^.;\n]{0,50}?(?:la|:)\s*(\d+(?:\s*(?:,|->|-|roi)\s*\d+){2,7})", norm_text)
            )
            if m_seq:
                digits = [int(x) for x in re.findall(r"\d+", m_seq.group(1))]
                max_key = (1 << key_w) - 1
                if 2 <= len(digits) <= 8 and all(0 <= d <= max_key for d in digits):
                    wrong_v = next((v for v in range(max_key, -1, -1) if v not in digits), 0)
                    seq_stim = [
                        (rst_active, 0, 0, 0),
                        (rst_idle, 1, wrong_v, 0),
                        (rst_idle, 1, digits[0], 0),
                        (rst_idle, 1, wrong_v, 0),
                        (rst_idle, 1, digits[0], 0),
                        (rst_idle, 0, wrong_v, 0),
                    ]
                    for d_mid in digits[1:-1]:
                        seq_stim.append((rst_idle, 1, d_mid, 0))
                    seq_stim.extend([
                        (rst_idle, 1, digits[-1], 1),
                        (rst_idle, 0, 0, 1),
                        (rst_idle, 1, wrong_v, 1),
                        (rst_active, 0, 0, 0),
                    ])
                    rebuilt = [
                        {"in": {any_rst: rv, val_p: vv, key_p: kv}, "out": {out_p: ov}}
                        for rv, vv, kv, ov in seq_stim
                    ]
                    n_states = len(digits) + 1
                    sw = max(1, (n_states - 1).bit_length())
                    seq_str = " -> ".join(str(d) for d in digits)
                    c["cases"] = rebuilt
                    c["behavior"] = (
                        f"FSM khóa mật khẩu {len(digits)} ký tự ({seq_str}) dùng ĐÚNG MỘT khối always @({c['clock']['edge']} {clk_name}) "
                        f"với thanh ghi state rộng {sw} bit (reg [{sw - 1}:0] state; localparam [{sw - 1}:0] S0..S{len(digits)} mang giá trị riêng biệt 0..{len(digits)}, KHÔNG dùng 2 khối always lái {out_p}): "
                        f"khi {any_rst}={rst_active} thì state<=S0, {out_p}<=0. Khi {any_rst}={rst_idle} và {val_p}=1: "
                        f"khớp lần lượt {seq_str}; ngay tại cạnh {c['clock']['edge']} {clk_name} nhận đúng ký tự cuối ({digits[-1]}) ở trạng thái S{len(digits)-1} "
                        f"thì chuyển state<=S{len(digits)} và chốt ngay {out_p}<=1, giữ nguyên S{len(digits)} ({out_p}=1) cho tới khi {any_rst}={rst_active}; "
                        f"nhập sai khi chưa mở thì quay về S0 ({out_p}<=0); khi {val_p}=0 thì giữ nguyên trạng thái."
                    )
                    return True

    # 12. Synchronous Button Debouncer + Optional 1-Cycle Rising-Edge Pulse
    if (
        any_rst in drives
        and 1 <= len(outputs) <= 2
        and all(w == 1 for w in outputs.values())
        and re.search(r"debounc|chong\s*(?:doi|rung)|khu\s*rung", norm_text)
        and not re.search(r"2\s*(?:flip[- ]?flop|ff|tang\s*dong\s*bo)|synchronizer", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        if len(non_rst_in) == 1 and inputs.get(non_rst_in[0]) == 1:
            btn_p = non_rst_in[0]
            clean_p, pulse_p = None, None
            if len(outputs) == 1:
                clean_p = next(iter(outputs))
            else:
                pulse_cands = [p for p in outputs if re.search(r"pulse|xung|press|edge|rise|trig", p, re.I)]
                if len(pulse_cands) == 1:
                    pulse_p = pulse_cands[0]
                    clean_p = [p for p in outputs if p != pulse_p][0]
            if clean_p:
                m_cyc = re.search(
                    r"(?:nguong|du|trong|lien tiep)[^\d\n]{0,20}(\d+)\s*chu\s*ky|(\d+)\s*chu\s*ky\s*lien\s*tiep",
                    norm_text,
                )
                stab_n = int(m_cyc.group(1) or m_cyc.group(2)) if m_cyc else 4
                if 2 <= stab_n <= 12:
                    cw = max(1, (stab_n - 1).bit_length())
                    seq_stim = [(rst_active, 0)]
                    seq_stim.extend([(rst_idle, 1)] * max(1, stab_n - 2))
                    seq_stim.append((rst_idle, 0))
                    seq_stim.extend([(rst_idle, 1)] * stab_n)
                    seq_stim.extend([(rst_idle, 1), (rst_idle, 1)])
                    seq_stim.extend([(rst_idle, 0), (rst_idle, 1)])
                    seq_stim.extend([(rst_idle, 0)] * stab_n)
                    seq_stim.append((rst_active, 1))

                    clean_v = 0
                    cnt_v = 0
                    rebuilt = []
                    for rv, bv in seq_stim:
                        pulse_v = 0
                        if rv == rst_active:
                            clean_v = 0
                            cnt_v = 0
                            pulse_v = 0
                        elif bv != clean_v:
                            if cnt_v >= stab_n - 1:
                                pulse_v = 1 if (clean_v == 0 and bv == 1) else 0
                                clean_v = bv
                                cnt_v = 0
                            else:
                                cnt_v += 1
                        else:
                            cnt_v = 0
                        out_map = {clean_p: clean_v, pulse_p: pulse_v} if pulse_p else {clean_p: clean_v}
                        rebuilt.append({"in": {any_rst: rv, btn_p: bv}, "out": out_map})

                    c["cases"] = rebuilt
                    pulse_desc = (
                        f" Đặt mặc định {pulse_p} <= 1'b0 ở đầu nhánh else; CHỈ gán {pulse_p} <= ({btn_p} == 1'b1 && {clean_p} == 1'b0) bên trong nhánh (cnt == {cw}'d{stab_n - 1}) "
                        f"(TUYỆT ĐỐI KHÔNG dùng biểu thức tổ hợp/mức ({clean_p} == 0 && {btn_p} == 1) trong khi đang đếm)."
                        if pulse_p
                        else ""
                    )
                    c["behavior"] = (
                        f"Mạch khử rung nút bấm đồng bộ tại cạnh {c['clock']['edge']} {clk_name} "
                        f"(lấy mẫu trực tiếp {btn_p}, KHÔNG thêm tầng trễ đồng bộ sync_0/sync_1 gây lệch số chu kỳ): "
                        f"dùng bộ đếm {cw} bit reg [{cw - 1}:0] cnt với ngưỡng cnt == {cw}'d{stab_n - 1} (đủ {stab_n} chu kỳ liên tiếp). "
                        f"Khi {any_rst}={rst_active} thì cnt<=0, {clean_p}<=0"
                        + (f", {pulse_p}<=0" if pulse_p else "")
                        + f". Khi {any_rst}={rst_idle}: nếu {btn_p} != {clean_p}, tăng cnt tới {cw}'d{stab_n - 1}; đúng chu kỳ đạt {cw}'d{stab_n - 1} thì cập nhật {clean_p}<={btn_p} và đặt cnt<=0; "
                        f"nếu {btn_p} == {clean_p} thì xóa cnt<=0.{pulse_desc}"
                    )
                    return True

    # 13. Synchronous LED Blinker / 1-Speed or 2-Speed Clock-Divider Toggle (clk, rst, [en], [mode] -> led)
    if (
        any_rst in drives
        and len(outputs) == 1
        and list(outputs.values()) == [1]
        and re.search(r"nhap nhay|blink|dao\s*(?:trang thai|ngo ra)?\s*led|toggle\s*led", norm_text)
    ):
        non_rst_in = [p for p in drives if p != any_rst]
        if len(non_rst_in) <= 2 and all(inputs.get(p) == 1 for p in non_rst_in):
            out_p = next(iter(outputs))
            en_cands = [p for p in non_rst_in if re.fullmatch(r"en|enable|ce|run", p, re.I)]
            en_p = en_cands[0] if len(en_cands) == 1 else None
            mode_cands = [p for p in non_rst_in if p != en_p]
            mode_p = mode_cands[0] if len(mode_cands) == 1 else None

            def _parse_lim(clause: str) -> int | None:
                md = re.search(r"dat\s*(?:gia tri\s*)?(\d+)", clause)
                if md:
                    return int(md.group(1))
                mc = re.search(r"(?:sau\s*moi|moi)\s*(\d+)\s*chu\s*ky", clause)
                if mc:
                    return int(mc.group(1)) - 1
                return None

            fast_lim, slow_lim = None, None
            if mode_p:
                for m_hi in re.finditer(rf"(?:{re.escape(mode_p.lower())}\s*=\s*1|nhay nhanh)[^.;\n]{{0,110}}", norm_text):
                    fast_lim = _parse_lim(m_hi.group(0))
                    if fast_lim is not None:
                        break
                for m_lo in re.finditer(rf"(?:{re.escape(mode_p.lower())}\s*=\s*0|nhay cham)[^.;\n]{{0,110}}", norm_text):
                    slow_lim = _parse_lim(m_lo.group(0))
                    if slow_lim is not None:
                        break
            else:
                slow_lim = _parse_lim(norm_text)

            valid_single = (not mode_p) and (slow_lim is not None and 1 <= slow_lim <= 15)
            valid_dual = bool(mode_p) and (
                fast_lim is not None and slow_lim is not None and 1 <= fast_lim <= 15 and 1 <= slow_lim <= 15
            )
            if valid_single or valid_dual:
                max_lim = max(slow_lim, fast_lim or slow_lim)
                cw = max(2, max_lim.bit_length())
                stim = [(rst_active, 0, 0)]
                stim.extend([(rst_idle, 1, 0)] * (slow_lim + 1))
                if en_p:
                    stim.extend([(rst_idle, 0, 0), (rst_idle, 0, 0)])
                if mode_p:
                    # Mode switches right when cnt == 0 so both `cnt == lim` and `cnt >= lim` match identically
                    stim.extend([(rst_idle, 1, 1)] * (2 * (fast_lim + 1)))
                else:
                    stim.extend([(rst_idle, 1, 0)] * (slow_lim + 1))
                stim.append((rst_active, 1, 1 if mode_p else 0))

                cnt_v, led_v = 0, 0
                rebuilt = []
                for rv, ev, mv in stim:
                    if rv == rst_active:
                        cnt_v, led_v = 0, 0
                    elif en_p is None or ev == 1:
                        lim = fast_lim if (mode_p and mv == 1) else slow_lim
                        if cnt_v >= lim:
                            led_v ^= 1
                            cnt_v = 0
                        else:
                            cnt_v += 1
                    in_d = {any_rst: rv}
                    if en_p:
                        in_d[en_p] = ev
                    if mode_p:
                        in_d[mode_p] = mv
                    rebuilt.append({"in": in_d, "out": {out_p: led_v}})

                c["cases"] = rebuilt
                en_desc = f" và {en_p}=1" if en_p else ""
                hold_desc = f" Khi {en_p}=0 thì giữ nguyên cnt và {out_p}." if en_p else ""
                if mode_p:
                    lim_desc = (
                        f"nếu {mode_p}=1 thì ngưỡng là {fast_lim} (đảo {out_p} mỗi {fast_lim + 1} chu kỳ), "
                        f"nếu {mode_p}=0 thì ngưỡng là {slow_lim} (đảo {out_p} mỗi {slow_lim + 1} chu kỳ); "
                        f"khi cnt >= ngưỡng thì đảo {out_p} <= ~{out_p} và đặt cnt <= 0, ngược lại cnt <= cnt + 1."
                    )
                else:
                    lim_desc = (
                        f"khi cnt >= {slow_lim} thì đảo {out_p} <= ~{out_p} và đặt cnt <= 0 (đảo mỗi {slow_lim + 1} chu kỳ), "
                        f"ngược lại cnt <= cnt + 1."
                    )
                c["behavior"] = (
                    f"Mạch đèn nhấp nháy đồng bộ tại cạnh {c['clock']['edge']} {clk_name} dùng bộ đếm reg [{cw - 1}:0] cnt: "
                    f"khi {any_rst}={rst_active} thì cnt<=0, {out_p}<=0. Khi {any_rst}={rst_idle}{en_desc}: {lim_desc}{hold_desc}"
                )
                return True

    # Effective reset fallback for IP specs that declare a 1-bit reset port without explicitly repeating "synchronous"
    eff_rst = any_rst
    if not eff_rst:
        rst_cands = [p for p in drives if inputs.get(p) == 1 and re.fullmatch(r"(?:a?rst|reset)(?:_?[nlb])?", p, re.I)]
        if len(rst_cands) == 1:
            eff_rst = rst_cands[0]
            if not rst_name and not async_rst_cfg and not eff_rst.lower().endswith(("_n", "n", "_b", "_l")):
                c["synchronous_reset"] = eff_rst
                rst_name = eff_rst
    eff_act = (
        (0 if async_rst_cfg.get("edge") == "negedge" else 1)
        if async_rst_cfg
        else (0 if (eff_rst and eff_rst.lower().endswith(("_n", "_b", "_l"))) else 1)
    )
    eff_idle = 1 - eff_act

    # 14. Synchronous Priority Encoder (clk, rst, d_in[2^K-1:0] -> binary_out[K-1:0], valid)
    if (
        eff_rst in drives
        and len(drives) == 2
        and len(outputs) == 2
        and re.search(r"priority encoder|ma hoa uu tien", norm_text)
    ):
        d_p = [p for p in drives if p != eff_rst][0]
        nw = inputs.get(d_p, 0)
        val_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"valid|vld|any", p, re.I)]
        bin_cands = [p for p in outputs if p not in val_cands]
        if nw >= 4 and (nw & (nw - 1)) == 0 and len(val_cands) == 1 and len(bin_cands) == 1 and (1 << outputs[bin_cands[0]]) == nw:
            val_p, bin_p = val_cands[0], bin_cands[0]
            kw = outputs[bin_p]
            lsb_first = bool(re.search(r"bit 0.{0,20}uu tien cao nhat|lsb.{0,20}highest", norm_text))
            mask = (1 << nw) - 1
            test_vals = [0, 1, 2, (1 << (nw // 2)) | 1, (1 << (nw - 2)) | 2, (1 << (nw - 1)) | 1, mask, 0]
            stim = [(eff_act, 0)] + [(eff_idle, v) for v in test_vals] + [(eff_act, mask)]
            rebuilt = []
            for rv, dv in stim:
                if rv == eff_act or dv == 0:
                    bv, vv = 0, 0
                else:
                    vv = 1
                    bv = ((dv & -dv).bit_length() - 1) if lsb_first else (dv.bit_length() - 1)
                rebuilt.append({"in": {eff_rst: rv, d_p: dv}, "out": {bin_p: bv, val_p: vv}})
            pri_desc = "bit 0 (LSB) cao nhất" if lsb_first else f"bit {nw - 1} (MSB) cao nhất"
            c["cases"] = rebuilt
            c["behavior"] = (
                f"Bộ mã hóa ưu tiên {nw} sang {kw} đồng bộ tại cạnh {c['clock']['edge']} {clk_name} (ưu tiên {pri_desc}): "
                f"khi {eff_rst}={eff_act} thì {bin_p}<={kw}'d0, {val_p}<=1'b0. Khi {eff_rst}={eff_idle}: "
                f"nếu {d_p}==0 thì {val_p}<=1'b0, {bin_p}<={kw}'d0; ngược lại {val_p}<=1'b1 và chốt vị trí bit 1 ưu tiên cao nhất vào {bin_p}."
            )
            return True

    # 15. Synchronous Barrel Shifter / Rotator (clk, rst, data_in[W-1:0], shift_amt[log2W-1:0], dir -> data_out[W-1:0])
    if (
        eff_rst in drives
        and len(outputs) == 1
        and re.search(r"barrel.?shifter|dich vong|xoay tron|rotator", norm_text)
    ):
        out_p, w = next(iter(outputs.items()))
        if w >= 4 and (w & (w - 1)) == 0:
            sw = w.bit_length() - 1
            non_rst = [p for p in drives if p != eff_rst]
            din_cands = [p for p in non_rst if inputs.get(p) == w]
            sh_cands = [p for p in non_rst if inputs.get(p) == sw and p not in din_cands]
            dir_cands = [p for p in non_rst if inputs.get(p) == 1 and p not in din_cands and p not in sh_cands]
            if len(non_rst) == 3 and len(din_cands) == 1 and len(sh_cands) == 1 and len(dir_cands) == 1:
                din_p, sh_p, dir_p = din_cands[0], sh_cands[0], dir_cands[0]
                dir_right_val = 0 if re.search(rf"(?:\b{re.escape(dir_p.lower())}|\bdir)\s*=\s*0[^.;\n]{{0,20}}(?:phai|right)", norm_text) else 1
                dir_left_val = 1 - dir_right_val
                mask = (1 << w) - 1
                sample = (0xA5B & mask) or 1

                def _rot(val: int, sh: int, is_right: bool) -> int:
                    sh_m = sh % w
                    if is_right:
                        return ((val >> sh_m) | ((val << (w - sh_m)) & mask)) & mask
                    return (((val << sh_m) & mask) | (val >> (w - sh_m))) & mask

                stim = [(eff_act, 0, 0, 0)]
                for s in range(min(4, w)):
                    stim.append((eff_idle, sample, s, dir_left_val))
                for s in range(min(4, w)):
                    stim.append((eff_idle, sample, s, dir_right_val))
                stim.append((eff_act, sample, 1, dir_right_val))

                rebuilt = []
                for rv, dv, sv, dirv in stim:
                    out_v = 0 if rv == eff_act else _rot(dv, sv, dirv == dir_right_val)
                    rebuilt.append({"in": {eff_rst: rv, din_p: dv, sh_p: sv, dir_p: dirv}, "out": {out_p: out_v}})
                c["cases"] = rebuilt
                c["behavior"] = (
                    f"Bộ dịch vòng {w}-bit đồng bộ thanh ghi tại cạnh {c['clock']['edge']} {clk_name}: "
                    f"khi {eff_rst}={eff_act} thì {out_p}<={w}'d0. Khi {eff_rst}={eff_idle}: "
                    f"nếu {dir_p}=={dir_left_val} thì dịch vòng trái {din_p} theo {sh_p} bit vào {out_p}; "
                    f"nếu {dir_p}=={dir_right_val} thì dịch vòng phải {din_p} theo {sh_p} bit vào {out_p}."
                )
                return True

    # 16. Synchronous 8-Operation Standard ALU (clk, rst, a, b, opcode -> alu_out, zero, [carry])
    alu_op_hits = sum(
        1
        for pat in (r"3'b000|\b000\b", r"3'b001|\b001\b", r"a\s*\+\s*b", r"a\s*-\s*b", r"a\s*&\s*b", r"a\s*\|\s*b", r"a\s*\^\s*b", r"~a", r"<<\s*1", r"a\s*==\s*b")
        if re.search(pat, norm_text)
    )
    if (
        eff_rst in drives
        and re.search(r"\balu\b|so hoc va logic", norm_text)
        and alu_op_hits >= 5
    ):
        non_rst = [p for p in drives if p != eff_rst]
        op_cands = [p for p in non_rst if inputs.get(p) == 3 and re.search(r"op|sel|cmd|func", p, re.I)]
        ab_cands = [p for p in non_rst if p not in op_cands]
        zero_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"zero|zf", p, re.I)]
        carry_cands = [p for p in outputs if outputs.get(p) == 1 and re.search(r"carry|cout|cf", p, re.I)]
        res_cands = [p for p in outputs if p not in zero_cands and p not in carry_cands]
        if (
            len(non_rst) == 3
            and len(op_cands) == 1
            and len(ab_cands) == 2
            and inputs.get(ab_cands[0], 0) >= 4
            and inputs[ab_cands[0]] == inputs[ab_cands[1]]
            and len(res_cands) == 1
            and outputs.get(res_cands[0]) == inputs[ab_cands[0]]
            and len(zero_cands) == 1
            and len(carry_cands) <= 1
        ):
            op_p = op_cands[0]
            a_p, b_p = (ab_cands[1], ab_cands[0]) if ab_cands[1].lower() == "a" else (ab_cands[0], ab_cands[1])
            w = inputs[a_p]
            mask = (1 << w) - 1
            res_p, zero_p = res_cands[0], zero_cands[0]
            carry_p = carry_cands[0] if carry_cands else None
            stim_alu = [
                (eff_act, 0, 0, 0),
                (eff_idle, 0, 3, 4),
                (eff_idle, 0, mask - 3, 7),
                (eff_idle, 1, 9 & mask, 4),
                (eff_idle, 1, 3, 5),
                (eff_idle, 1, 5, 5),
                (eff_idle, 2, 0xC & mask, 0xA & mask),
                (eff_idle, 3, 0xC & mask, 0x3 & mask),
                (eff_idle, 4, 0xA & mask, 0xA & mask),
                (eff_idle, 5, 0x5 & mask, 0),
                (eff_idle, 6, 0x5 & mask, 0),
                (eff_idle, 7, 7 & mask, 7 & mask),
                (eff_idle, 7, 7 & mask, 6 & mask),
                (eff_act, 0, 1, 2),
            ]
            rebuilt = []
            for rv, opv, av, bv in stim_alu:
                if rv == eff_act:
                    res_v, c_v = 0, 0
                elif opv == 0:
                    s = av + bv
                    res_v, c_v = s & mask, (s >> w) & 1
                elif opv == 1:
                    res_v, c_v = (av - bv) & mask, int(av < bv)
                elif opv == 2:
                    res_v, c_v = av & bv, 0
                elif opv == 3:
                    res_v, c_v = av | bv, 0
                elif opv == 4:
                    res_v, c_v = av ^ bv, 0
                elif opv == 5:
                    res_v, c_v = (~av) & mask, 0
                elif opv == 6:
                    res_v, c_v = (av << 1) & mask, 0
                else:
                    res_v, c_v = int(av == bv), 0
                z_v = int(res_v == 0)
                out_d = {res_p: res_v, zero_p: z_v}
                if carry_p:
                    out_d[carry_p] = c_v
                rebuilt.append({"in": {eff_rst: rv, a_p: av, b_p: bv, op_p: opv}, "out": out_d})
            c["cases"] = rebuilt
            c_desc = f" và {carry_p}" if carry_p else ""
            c["behavior"] = (
                f"ALU {w}-bit đồng bộ tại cạnh {c['clock']['edge']} {clk_name}: "
                f"BẮT BUỘC khai báo 'output wire {zero_p}' và gán tổ hợp 'assign {zero_p} = ({res_p} == {w}'d0);' "
                f"(TUYỆT ĐỐI KHÔNG viết '{zero_p} <= ({res_p} == 0)' bên trong always @(posedge {clk_name}) vì sẽ đọc giá trị {res_p} cũ gây trễ 1 chu kỳ!). "
                f"Khi {eff_rst}={eff_act} thì {res_p}<={w}'d0"
                + (f", {carry_p}<=1'b0" if carry_p else "")
                + f". Khi {eff_rst}={eff_idle} tính đồng bộ theo {op_p}: "
                f"000:{{{carry_p + ',' if carry_p else ''}{res_p}}}<={{1'b0,{a_p}}}+{{1'b0,{b_p}}}; "
                f"001:{{{carry_p + ',' if carry_p else ''}{res_p}}}<={{1'b0,{a_p}}}-{{1'b0,{b_p}}} ({carry_p + '=1 khi ' + a_p + '<' + b_p + ', ' if carry_p else ''}mặc định {carry_p + '<=0' if carry_p else '0'} cho các mã khác); "
                f"010:{a_p}&{b_p}; 011:{a_p}|{b_p}; 100:{a_p}^{b_p}; 101:~{a_p}; 110:{a_p}<<1; 111:({a_p}=={b_p})."
            )
            return True

    return False


def record_sync_reset(c, request):
    """Recognize an explicit sync or async reset even when the planner omits the optional field."""
    text = remove_vietnamese_accents(request).lower()
    if not c.get("clock"):
        return
    signals = [p for p in c["inputs"] if re.fullmatch(r"(?:a?rst|reset)(?:_?[nlb])?", p, re.I)]
    if len(signals) != 1 or c["inputs"][signals[0]] != 1:
        return
    sig = signals[0]
    if re.search(r"asynchronous|bat dong bo|khong dong bo|async reset", text):
        if not c.get("asynchronous_reset") and not c.get("synchronous_reset"):
            active_low = bool(
                re.search(r"tich cuc (?:muc )?thap|active[- ]low|_n\b|_b\b", text)
                or sig.lower().endswith(("_n", "n"))
            )
            c["asynchronous_reset"] = {"name": sig, "edge": "negedge" if active_low else "posedge"}
        return
    if re.search(r"(?:reset|rst)\s+dong bo|synchronous reset|sync reset", text):
        c["synchronous_reset"] = sig


def validate_contract(c, external_bench=False):
    if not isinstance(c, dict):
        raise ValueError("Đặc tả JSON phải là object.")
    identifier(c.get("top"))
    if not isinstance(c.get("behavior"), str) or not c["behavior"].strip():
        raise ValueError("Thiếu mô tả hành vi.")
    for group in ("inputs", "outputs"):
        ports = c.get(group)
        if not isinstance(ports, dict) or not 1 <= len(ports) <= 64:
            raise ValueError("Cần khai báo cổng đầu vào và đầu ra.")
        for name, width in ports.items():
            identifier(name)
            if type(width) is not int or not 1 <= width <= 256:
                raise ValueError(f"Độ rộng không hợp lệ: {name}")
    if c["inputs"].keys() & c["outputs"].keys():
        raise ValueError("Tên cổng bị trùng.")
    drives = dict(c["inputs"])
    clk = c.get("clock")
    if clk is not None:
        if not isinstance(clk, dict) or not isinstance(clk.get("name"), str) or drives.pop(clk["name"], 0) != 1:
            raise ValueError("Clock phải là một cổng vào 1 bit.")
        if clk.get("edge") not in ("posedge", "negedge"):
            raise ValueError("Cần chọn cạnh lên hoặc cạnh xuống.")
        freq = clk.get("mhz")
        if freq is not None and (type(freq) not in (int, float) or not 0 < freq <= 10000 or not math.isfinite(freq)):
            raise ValueError("Tần số clock không hợp lệ.")
    cases = c.get("cases")
    reset = c.get("synchronous_reset")
    if reset is not None and (not clk or not isinstance(reset, str) or drives.get(reset) != 1):
        raise ValueError("synchronous_reset phải là tên một input reset 1 bit, khác clock.")
    async_rst = c.get("asynchronous_reset")
    if async_rst is not None:
        if (
            not clk
            or reset is not None
            or not isinstance(async_rst, dict)
            or not isinstance(async_rst.get("name"), str)
            or drives.get(async_rst["name"]) != 1
            or async_rst.get("edge") not in ("posedge", "negedge")
        ):
            raise ValueError("asynchronous_reset phải là {name, edge} của một input reset 1 bit, không trùng sync reset.")
    if (external_bench or c.get("verification_mode") in ("smoke_vectors", "python_handshake")) and cases == []:
        return c
    if not isinstance(cases, list) or not 2 <= len(cases) <= 128:
        raise ValueError("Cần từ 2 tới 128 bước kiểm thử.")
    for i, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            raise ValueError(f"Case {i} không hợp lệ.")
        if i == 1 and clk and case.get("before") and not async_rst:
            raise ValueError("Outputs are unknown before the first clock edge. First reset with ONLY in and out.")
        for key, ports in (("in", drives), ("out", c["outputs"]), ("before", c["outputs"])):
            if key == "before" and key not in case:
                continue
            values = case.get(key)
            if not isinstance(values, dict) or (key != "before" and values.keys() != ports.keys()):
                raise ValueError(f"Case {i}: {key} must contain exactly these port names: {list(ports)}.")
            for n, v in values.items():
                if n not in ports or type(v) is not int or not 0 <= v < 1 << ports[n]:
                    raise ValueError(f"Case {i}: giá trị không phù hợp cho {n}.")
        if i >= 2 and clk and not async_rst and "before" in case:
            prev_out = cases[i - 2]["out"]
            for n, bval in case["before"].items():
                if bval != prev_out[n] and case["in"] == cases[i - 2]["in"]:
                    raise ValueError(
                        f"Case {i}: before[{n}]={bval} mâu thuẫn với out[{n}]={prev_out[n]} của chu kỳ {i-1}. "
                        "Tất cả cases là MỘT chuỗi mô phỏng liên tục theo thời gian."
                    )
                if bval != prev_out[n] and reset and case["in"].get(reset) == 0:
                    raise ValueError(
                        f"Case {i}: before[{n}]={bval} nhảy cóc từ out[{n}]={prev_out[n]} của chu kỳ {i-1}. "
                        "Cases là chuỗi mô phỏng liên tục từ lúc bật nguồn, không viết quy tắc rời rạc; hãy đếm tuần tự tới biên."
                    )
    if (
        not external_bench
        and len(cases) >= 4
        and not re.search(r"\bzero\b|luon bang 0|hang so 0|constant 0", remove_vietnamese_accents(c["behavior"]).lower())
        and all(all(v == 0 for v in cs["out"].values()) for cs in cases)
    ):
        raise ValueError(
            "Tất cả ngõ ra trong mọi bước kiểm thử đều bằng 0 (testbench suy biến). "
            "Hãy tạo chuỗi đầu vào để ngõ ra thay đổi sang giá trị khác 0 theo đúng yêu cầu."
        )
    # Universal Reset Sanity Gate: Case 1 must assert reset to initialize registers (avoid X outputs),
    # reset must not stay permanently asserted across all cases, and reset outputs must be consistent.
    if not external_bench and clk and (reset or async_rst):
        r_sig = reset if reset else async_rst["name"]
        r_act = 1 if reset else (0 if async_rst.get("edge") == "negedge" else 1)
        if r_sig in drives:
            r_vals = [cs["in"][r_sig] for cs in cases]
            if r_vals[0] != r_act:
                raise ValueError(
                    f"Bước kiểm thử đầu tiên (Case 1) bắt buộc phải kích hoạt reset '{r_sig}={r_act}' "
                    f"để khởi tạo thanh ghi (tránh ngõ ra X), sau đó mới đặt {r_sig}={1 - r_act}."
                )
            if all(v == r_act for v in r_vals):
                raise ValueError(
                    f"Cổng reset '{r_sig}' bị giữ mức tích cực (={r_act}) trong mọi bước kiểm thử! "
                    f"Chỉ kích hoạt {r_sig}={r_act} để khởi tạo, sau đó phải đặt {r_sig}={1 - r_act} để mạch vận hành."
                )
            active_outs = [cs["out"] for cs in cases if cs["in"][r_sig] == r_act]
            if len(active_outs) >= 2 and any(o != active_outs[0] for o in active_outs[1:]):
                raise ValueError(
                    f"Mâu thuẫn trạng thái reset: khi {r_sig}={r_act}, ngõ ra phải luôn trở về cùng một giá trị reset cố định."
                )
    return c


def render_smoke_testbench(c: dict, check_toggle: bool = False) -> str:
    """Render a self-checking structural, reset-invariance, X/Z-free, and optional output-toggle
    multi-cycle smoke testbench for complex protocols/timers/FSMs.
    """
    validate_contract(c, external_bench=True)
    top, clk = c["top"], c.get("clock")
    require_toggle = check_toggle and not re.search(
        r"\bzero\b|luon bang 0|hang so 0|constant 0",
        remove_vietnamese_accents(c.get("behavior", "")).lower(),
    )
    lines = ["\x60timescale 1ns/1ps", f"module tb_{top};"]
    for group, kind in (("inputs", "reg"), ("outputs", "wire")):
        for n, width in c[group].items():
            lines.append(f"  {kind} [{width-1}:0] sig_{n};")
    reset = c.get("synchronous_reset")
    async_rst = c.get("asynchronous_reset") if isinstance(c.get("asynchronous_reset"), dict) else None
    if reset:
        for n, width in c["outputs"].items():
            lines.append(f"  reg [{width-1}:0] saved_{n};")
    if require_toggle:
        for n, width in c["outputs"].items():
            lines.append(f"  reg [{width-1}:0] init_out_{n};")
        lines.append("  reg any_toggled;")
    lines.append("  integer step_i;")
    ports = list(c["inputs"]) + list(c["outputs"])
    lines.append(f"  {top} dut(" + ", ".join(f".{n}(sig_{n})" for n in ports) + ");")
    lines.append("  initial begin")
    lines.append(f'    $dumpfile("{top}.vcd");')
    lines.append(f"    $dumpvars(0, tb_{top});")
    if require_toggle:
        lines.append("    any_toggled = 1'b0;")

    clk_name = clk["name"] if clk else None
    drives = [n for n in c["inputs"] if n != clk_name]
    rst_port = reset or (async_rst["name"] if async_rst else None)
    rst_active = (0 if async_rst and async_rst.get("edge") == "negedge" else 1) if rst_port else 0
    rst_idle = 1 - rst_active

    if clk:
        idle = int(clk["edge"] == "negedge")
        clk_sig = "sig_" + clk_name
        lines.append(f"    {clk_sig} = {idle};")

    for n in drives:
        init_v = rst_active if n == rst_port else 0
        lines.append(f"    sig_{n} = {c['inputs'][n]}'d{init_v};")
    lines.append("    #2;")

    if clk:
        # Apply two active clock edges under reset (or initial zero state) to settle synchronous pipelines
        for _ in range(2):
            lines.extend([f"    {clk_sig} = {1 - idle}; #2;", f"    {clk_sig} = {idle}; #2;"])
        if rst_port:
            for n in c["outputs"]:
                lines.extend([
                    f"    if (^sig_{n} === 1'bx) begin",
                    f'      $display("SPEC2RTL_FAIL smoke reset left X/Z on {n}=%b", sig_{n});',
                    "      $finish;",
                    "    end",
                ])
            lines.append(f"    sig_{rst_port} = 1'd{rst_idle}; #2;")
    if require_toggle:
        for n in c["outputs"]:
            lines.append(f"    init_out_{n} = sig_{n};")

    # Replay contract input vectors first (with reset de-asserted) so magic/password trigger sequences are exercised
    replay_cases = [cs for cs in (c.get("cases") or []) if isinstance(cs, dict) and isinstance(cs.get("in"), dict)]
    for cs in replay_cases[:32]:
        for n in drives:
            if n == rst_port:
                lines.append(f"    sig_{n} = 1'd{rst_idle};")
            elif n in cs["in"] and isinstance(cs["in"][n], int):
                lines.append(f"    sig_{n} = {c['inputs'][n]}'d{cs['in'][n]};")
        lines.append("    #2;")
        if clk:
            lines.extend([f"    {clk_sig} = {1 - idle}; #2;", f"    {clk_sig} = {idle}; #2;"])
        if require_toggle:
            for n in c["outputs"]:
                lines.append(f"    if (sig_{n} !== init_out_{n}) any_toggled = 1'b1;")

    n_steps = 160 if clk else 64
    lines.append(f"    for (step_i = 0; step_i < {n_steps}; step_i = step_i + 1) begin")
    for idx_d, n in enumerate(drives):
        if n == rst_port:
            continue
        w = c["inputs"][n]
        mask = (1 << w) - 1
        if w == 1 and re.search(r"start|trig|wr|push|go|load", n, re.I):
            lines.append(f"      sig_{n} = ((step_i % 24) == {idx_d % 4}) ? 1'b1 : 1'b0;")
        elif w == 1:
            lines.append(f"      sig_{n} = ((step_i + {idx_d}) % 3 == 0) ? 1'b1 : 1'b0;")
        else:
            lines.append(f"      sig_{n} = ((step_i * {37 + 13 * idx_d}) + 8'hA5) & {w}'d{mask};")
    lines.append("      #2;")
    if clk:
        lines.extend([f"      {clk_sig} = {1 - idle}; #2;", f"      {clk_sig} = {idle}; #2;"])
        if reset:
            lines.append("      if (step_i == 4) begin")
            for n in c["outputs"]:
                lines.append(f"        saved_{n} = sig_{n};")
            lines.extend([
                f"        sig_{reset} = ~sig_{reset}; #1;",
                f"        sig_{reset} = ~sig_{reset}; #1;",
            ])
            for n in c["outputs"]:
                lines.extend([
                    f"        if (sig_{n} !== saved_{n}) begin",
                    f'          $display("SPEC2RTL_FAIL case=5 synchronous reset between edges changed {n}: expected=%0d actual=%0d", saved_{n}, sig_{n});',
                    "          $finish;",
                    "        end",
                ])
            lines.append("      end")
    # Verify X/Z-free outputs once initialized
    if not clk or rst_port:
        for n in c["outputs"]:
            lines.extend([
                f"      if (^sig_{n} === 1'bx) begin",
                f'        $display("SPEC2RTL_FAIL smoke step=%0d X/Z detected on {n}=%b", step_i, sig_{n});',
                "        $finish;",
                "      end",
            ])
    if require_toggle:
        for n in c["outputs"]:
            lines.append(f"      if (sig_{n} !== init_out_{n}) any_toggled = 1'b1;")
    lines.append("    end")
    if require_toggle:
        lines.extend([
            "    if (!any_toggled) begin",
            '      $display("SPEC2RTL_FAIL smoke outputs stuck constant across all stimulus cycles");',
            "      $finish;",
            "    end",
        ])
    lines.extend(['    $display("SPEC2RTL_PASS");', "    $finish;", "  end", "endmodule"])
    return "\n".join(lines) + "\n"


def render_testbench(c):
    validate_contract(c)
    top, clk = c["top"], c.get("clock")
    # Separate bench signal names from DUT names, including DUT ports named "dut".
    lines = ["\x60timescale 1ns/1ps", f"module tb_{top};"]
    for group, kind in (("inputs", "reg"), ("outputs", "wire")):
        for n, width in c[group].items():
            lines.append(f"  {kind} [{width-1}:0] sig_{n};")
    ports = list(c["inputs"]) + list(c["outputs"])
    reset = c.get("synchronous_reset")
    if reset:
        for n, width in c["outputs"].items():
            lines.append(f"  reg [{width-1}:0] saved_{n};")
    lines.append(f"  {top} dut(" + ", ".join(f".{n}(sig_{n})" for n in ports) + ");")
    lines.append("  initial begin")
    lines.append(f'    $dumpfile("{top}.vcd");')
    lines.append(f"    $dumpvars(0, tb_{top});")
    if clk:
        idle = int(clk["edge"] == "negedge")
        signal = "sig_" + clk["name"]
        lines.append(f"    {signal} = {idle};")

    def check(values, index, phase):
        for n, v in values.items():
            lit = f"{c['outputs'][n]}'d{v}"
            lines.extend([
                f"    if (sig_{n} !== {lit}) begin",
                f'      $display("SPEC2RTL_FAIL case={index} {phase} {n} expected=%0d actual=%0d", {lit}, sig_{n});',
                "      $finish;",
                "    end",
            ])

    for i, case in enumerate(c["cases"], 1):
        for n, v in case["in"].items():
            lines.append(f"    sig_{n} = {c['inputs'][n]}'d{v};")
        lines.append("    #2;")
        check(case.get("before", {}), i, "before")
        if clk:
            lines.extend([f"    {signal} = {1-idle};", "    #2;"])
        check(case["out"], i, "after")
        if clk:
            lines.extend([f"    {signal} = {idle};", "    #2;"])
        if reset:
            # A pulse entirely between active clock edges must not change stored state.
            for n in c["outputs"]:
                lines.append(f"    saved_{n} = sig_{n};")
            lines.extend([
                f"    sig_{reset} = ~sig_{reset}; #1;",
                f"    sig_{reset} = ~sig_{reset}; #1;",
            ])
            for n in c["outputs"]:
                lines.extend([
                    f"    if (sig_{n} !== saved_{n}) begin",
                    f'      $display("SPEC2RTL_FAIL case={i} synchronous reset between edges changed {n}: expected=%0d actual=%0d", saved_{n}, sig_{n});',
                    "      $finish;",
                    "    end",
                ])
    lines.extend(['    $display("SPEC2RTL_PASS");', "    $finish;", "  end", "endmodule"])
    return "\n".join(lines) + "\n"
