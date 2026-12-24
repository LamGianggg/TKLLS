"""
Module: reflection_loop.py
Mô tả: Vòng lặp phản hồi tự sửa lỗi (Self-Healing Reflection Loop).
Vai trò trong luồng Spec2RTL Fig. 3:
  Đóng vai trò khối "Error Diagnosis & Iterative Self-Repair" ở Pha 3.
  Tích hợp 3 cải tiến khoa học:
    1. Evidence-Driven (arXiv:2606.28409): Chuẩn hóa log ModelSim/Icarus, đối chiếu
       Repair-Card Pool trong `knowledge_base/reflection_db.json` và tự động ghi nhận
       các bản vá đã kiểm chứng PASS (chống trùng lặp) vào DB.
    2. CorrectHDL (arXiv:2511.16395): Các quy tắc sửa cú pháp Verilog-2001 xác định cho
       lỗi biên dịch ModelSim thực tế (`int` -> `integer`, trùng `parameter` giữa `#(...)`
       và thân module, `Illegal reference to net` trong `always`, và guard/báo cáo
       `Undefined variable: clk` cho `always @(posedge clk)` tổ hợp).
    3. VeriSegue (arXiv:2611.38811v1): Hàm trích xuất lát cắt RTL ngược
       `extract_backward_slice(rtl_code, target_signal_or_line, max_hops=3)` thu gọn ngữ cảnh
       phụ thuộc quanh dòng/tín hiệu lỗi cho chẩn đoán và prompt LLM.
"""

import json
import os
import re
from verilog_linter import VerilogLinter


_DEFAULT_REFLECTION_DB = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "knowledge_base", "reflection_db.json")
)

_VERILOG_KEYWORDS = frozenset({
    "module", "endmodule", "input", "output", "inout", "wire", "reg", "integer", "int",
    "logic", "signed", "unsigned", "parameter", "localparam", "assign", "always", "initial",
    "begin", "end", "if", "else", "case", "casex", "casez", "default", "endcase", "for",
    "while", "repeat", "forever", "posedge", "negedge", "or", "and", "not", "nand", "nor",
    "xor", "xnor", "buf", "generate", "endgenerate", "genvar", "function", "endfunction",
    "task", "endtask", "timescale", "include", "define", "ifdef", "ifndef", "endif", "else",
    "disable", "wait", "fork", "join", "return", "void",
})


def _mask_comments_and_strings(code):
    """Return a same-length string with comments and string literals blanked (newlines preserved)."""
    if not code:
        return ""

    def _blank(match):
        return "".join("\n" if ch == "\n" else " " for ch in match.group(0))

    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"', _blank, code)


def _find_balanced_parens(text, open_idx):
    """Return the index of the matching ')' for '(' at open_idx, or -1 if unbalanced."""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != "(":
        return -1
    depth = 0
    for idx in range(open_idx, len(text)):
        ch = text[idx]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def _split_top_level_commas(text):
    """Split text on commas outside parentheses, square brackets, and curly braces."""
    parts = []
    start = 0
    paren_depth = 0
    bracket_depth = 0
    brace_depth = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            paren_depth += 1
        elif ch == ")":
            paren_depth = max(0, paren_depth - 1)
        elif ch == "[":
            bracket_depth += 1
        elif ch == "]":
            bracket_depth = max(0, bracket_depth - 1)
        elif ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
        elif ch == "," and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
            parts.append(text[start:idx])
            start = idx + 1
    parts.append(text[start:])
    return parts


def _extract_identifiers(expr):
    """Extract candidate Verilog signal identifiers from an expression, ignoring literals and keywords."""
    if not expr:
        return []
    cleaned = re.sub(r"\d*\s*'[sS]?[bBdDhHoO][0-9a-fA-F_xXzZ?]+", " ", expr)
    cleaned = re.sub(r"\$[A-Za-z_][A-Za-z0-9_$]*", " ", cleaned)
    tokens = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", cleaned)
    seen = []
    for tok in tokens:
        if tok not in _VERILOG_KEYWORDS and tok not in seen:
            seen.append(tok)
    return seen


def _find_always_blocks(code, masked_code=None):
    """Locate `always` blocks (begin/end or single-statement) with character offsets and 1-based lines."""
    masked = masked_code if masked_code is not None else _mask_comments_and_strings(code)
    blocks = []
    pos = 0
    for m in re.finditer(r"\balways\b", masked):
        if m.start() < pos:
            continue
        start = m.start()
        idx = m.end()
        # Skip optional sensitivity list @(...) or @*
        m_sens = re.match(r"\s*@\s*", masked[idx:])
        sensitivity = ""
        if m_sens:
            idx += m_sens.end()
            if idx < len(masked) and masked[idx] == "(":
                close_idx = _find_balanced_parens(masked, idx)
                if close_idx != -1:
                    sensitivity = code[idx + 1:close_idx]
                    idx = close_idx + 1
            elif idx < len(masked) and masked[idx] == "*":
                sensitivity = "*"
                idx += 1
        header_end = idx
        rest = masked[idx:]
        m_begin = re.match(r"\s*\bbegin\b", rest)
        if m_begin:
            tok_iter = re.finditer(r"\b(begin|end)\b", masked[idx + m_begin.start():])
            depth = 0
            end = -1
            for tok in tok_iter:
                if tok.group(1) == "begin":
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        end = idx + m_begin.start() + tok.end()
                        break
            if end == -1:
                end = len(code)
            is_single_stmt = False
        else:
            semi_idx = masked.find(";", idx)
            end = semi_idx + 1 if semi_idx != -1 else len(code)
            is_single_stmt = True

        start_line = code[:start].count("\n") + 1
        end_line = code[:max(start, end - 1)].count("\n") + 1
        blocks.append({
            "start": start,
            "end": end,
            "header_end": header_end,
            "sensitivity": sensitivity.strip(),
            "start_line": start_line,
            "end_line": end_line,
            "body": code[header_end:end],
            "masked_body": masked[header_end:end],
            "is_single_stmt": is_single_stmt,
        })
        pos = end
    return blocks


def _find_procedural_assignments(masked_body):
    """Extract (lhs_signal, rhs_expr) tuples from procedural statements, ignoring `<=` inside conditions."""
    results = []
    assign_re = re.compile(
        r"(?:^|[;)\r\n]|\b(?:begin|else)\b)\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]+\]\s*)?(?:<=|=(?!=))([^;]+);",
        flags=re.MULTILINE,
    )
    for m in assign_re.finditer(masked_body):
        sig = m.group(1)
        if sig not in _VERILOG_KEYWORDS:
            results.append((sig, m.group(2)))
    return results


def _offset_to_line(code, offset):
    return code[:max(0, offset)].count("\n") + 1


def extract_backward_slice(rtl_code, target_signal_or_line, max_hops=3):
    """
    [VeriSegue arXiv:2611.38811v1] Backward RTL Cone-of-Influence Slicing.
    Extracts compact, line-numbered RTL context around an error line or target signal
    by traversing up to `max_hops` backward dataflow/control-flow dependencies.
    """
    if not rtl_code or not str(rtl_code).strip():
        return ""

    lines = rtl_code.splitlines()
    total_lines = len(lines)
    masked = _mask_comments_and_strings(rtl_code)
    selected_lines = set()

    # Always preserve module declaration header line(s) for interface context
    module_match = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*[\s\S]*?;", masked)
    if module_match:
        hdr_start = _offset_to_line(rtl_code, module_match.start())
        hdr_end = _offset_to_line(rtl_code, max(module_match.start(), module_match.end() - 1))
        for ln in range(hdr_start, min(hdr_end, hdr_start + 12) + 1):
            selected_lines.add(ln)

    # Index declarations (signal -> line numbers)
    decl_lines = {}
    decl_pattern = re.compile(
        r"\b(?:input|output|inout|wire|reg|integer|int|logic|parameter|localparam)\b[^;]*;",
        re.MULTILINE,
    )
    for dm in decl_pattern.finditer(masked):
        s_line = _offset_to_line(rtl_code, dm.start())
        e_line = _offset_to_line(rtl_code, max(dm.start(), dm.end() - 1))
        for ident in _extract_identifiers(dm.group(0)):
            decl_lines.setdefault(ident, set()).update(range(s_line, e_line + 1))

    # Index continuous assignments: lhs_sig -> list of (start_line, end_line, deps)
    assign_drivers = {}
    for am in re.finditer(r"\bassign\s+([^=;]+?)\s*=\s*([^;]+);", masked):
        s_line = _offset_to_line(rtl_code, am.start())
        e_line = _offset_to_line(rtl_code, max(am.start(), am.end() - 1))
        lhs_idents = _extract_identifiers(am.group(1))
        rhs_idents = set(_extract_identifiers(am.group(2)))
        for lhs in lhs_idents:
            assign_drivers.setdefault(lhs, []).append((s_line, e_line, rhs_idents))

    # Index procedural always blocks: lhs_sig -> list of block dicts with deps
    always_drivers = {}
    always_blocks = _find_always_blocks(rtl_code, masked)
    for blk in always_blocks:
        body_masked = blk["masked_body"]
        proc_assigns = _find_procedural_assignments(body_masked)
        lhs_sigs = {sig for sig, _ in proc_assigns}
        all_idents = set(_extract_identifiers(blk["sensitivity"])) | set(_extract_identifiers(body_masked))
        deps = all_idents - lhs_sigs
        # Retain non-trivial self-dependencies (e.g., cnt <= cnt + 1) when on RHS
        for _, rhs_expr in proc_assigns:
            deps.update(_extract_identifiers(rhs_expr))
        entry = (blk["start_line"], blk["end_line"], deps)
        for lhs in lhs_sigs:
            always_drivers.setdefault(lhs, []).append(entry)

    # Resolve seed frontier from line number or signal name
    frontier = set()
    is_line_target = isinstance(target_signal_or_line, int) or (
        isinstance(target_signal_or_line, str) and target_signal_or_line.strip().isdigit()
    )
    if is_line_target:
        target_line = max(1, min(total_lines, int(str(target_signal_or_line).strip())))
        for ln in range(max(1, target_line - 1), min(total_lines, target_line + 1) + 1):
            selected_lines.add(ln)
        for blk in always_blocks:
            if blk["start_line"] <= target_line <= blk["end_line"]:
                selected_lines.add(blk["start_line"])
                selected_lines.add(blk["end_line"])
                frontier.update(_extract_identifiers(blk["sensitivity"]))
        masked_lines = masked.splitlines()
        if 1 <= target_line <= len(masked_lines):
            frontier.update(_extract_identifiers(masked_lines[target_line - 1]))
    elif target_signal_or_line:
        sig = str(target_signal_or_line).strip()
        if sig:
            frontier.add(sig)
            if sig in decl_lines:
                selected_lines.update(decl_lines[sig])

    # Backward BFS up to max_hops
    hops = max(0, int(max_hops))
    visited = set()
    for _ in range(hops):
        if not frontier:
            break
        next_frontier = set()
        for sig in sorted(frontier):
            if sig in visited:
                continue
            visited.add(sig)
            if sig in decl_lines:
                selected_lines.update(decl_lines[sig])
            for s_line, e_line, deps in assign_drivers.get(sig, []):
                selected_lines.update(range(s_line, e_line + 1))
                next_frontier.update(deps)
            for s_line, e_line, deps in always_drivers.get(sig, []):
                selected_lines.update(range(s_line, e_line + 1))
                next_frontier.update(deps)
        frontier = next_frontier - visited

    # Include declarations for all discovered dependency signals
    for sig in visited | frontier:
        if sig in decl_lines:
            selected_lines.update(decl_lines[sig])

    if not selected_lines:
        return "\n".join(f"{idx:4d}: {lines[idx - 1]}" for idx in range(1, min(total_lines, 25) + 1))

    sorted_lines = sorted(ln for ln in selected_lines if 1 <= ln <= total_lines)
    output = []
    prev_ln = None
    for ln in sorted_lines:
        if prev_ln is not None and ln > prev_ln + 1:
            output.append(" ...")
        output.append(f"{ln:4d}: {lines[ln - 1]}")
        prev_ln = ln
    return "\n".join(output)


class ReflectionAgent:
    """Agent chẩn đoán log lỗi EDA và thực hiện tự vá mã Verilog trong vòng lặp kín."""

    _ACTION_HANDLERS = {
        "sync_module_name": "_repair_sync_module_name",
        "fix_display_percent": "_repair_display_percent",
        "insert_missing_port_comma": "_repair_missing_port_comma",
        "sanitize_linter": "_repair_sanitize_linter",
        "regenerate_tb": "_repair_regenerate_tb",
        "reg_to_wire_for_assign": "_repair_reg_to_wire_for_assign",
        "replace_int_with_integer": "_repair_int_to_integer",
        "remove_duplicate_param_decl": "_repair_duplicate_param_decl",
        "wire_to_reg_in_always": "_repair_wire_to_reg_in_always",
        "guard_undefined_clk_combinational": "_repair_guard_undefined_clk",
    }

    _DEFAULT_RULE_ORDER = (
        "sync_module_name",
        "fix_display_percent",
        "replace_int_with_integer",
        "remove_duplicate_param_decl",
        "wire_to_reg_in_always",
        "guard_undefined_clk_combinational",
        "insert_missing_port_comma",
        "sanitize_linter",
        "regenerate_tb",
        "reg_to_wire_for_assign",
    )

    extract_backward_slice = staticmethod(extract_backward_slice)

    def __init__(self, BoMoPhong, db_path=None):
        """Gắn instance EDASimulator và đường dẫn Repair-Card Pool (`reflection_db.json`)."""
        self.simulator = BoMoPhong
        self.db_path = db_path or _DEFAULT_REFLECTION_DB
        self._last_repair_meta = None
        self._last_guard_report = ""

    @staticmethod
    def normalize_error_log(log_text):
        """
        [Evidence-Driven arXiv:2606.28409] Chuẩn hóa log lỗi ModelSim (vlog/vsim) và Icarus (iverilog/vvp):
        - Loại bỏ banner công cụ (# Loading, Model Technology...).
        - Chuẩn hóa đường dẫn tuyệt đối + số dòng `file.v(42):` / `file.v:42:` về `<FILE>:<LINE>:`.
        - Giữ nguyên thông điệp cốt lõi (và mã lỗi vlog-XXXX nếu có) để khớp mẫu repair card ổn định.
        """
        if not log_text:
            return ""

        normalized_lines = []
        noise_prefixes = (
            "Model Technology",
            "QuestaSim",
            "# Loading ",
            "# Reading ",
            "# Start time:",
            "# End time:",
            "# ** Note:",
            "-- Compiling module ",
            "Top level modules:",
        )
        for raw_line in str(log_text).splitlines():
            line = raw_line.strip()
            if not line or any(line.startswith(pfx) for pfx in noise_prefixes):
                continue
            line = re.sub(r"^(?:#\s*)?\*\*\s*(?:Error|Fatal|Warning)(?:\s*\([^)]*\))?:\s*", "", line)
            line = re.sub(r"^\(vlog-\d+\)\s*", "", line)
            # ModelSim `<path/file.v>(42): msg` and Icarus `<path/file.v>:42: msg`
            line = re.sub(
                r"(?:[A-Za-z]:)?[A-Za-z0-9_\-\.\/\\]+\.v(?:h|sv)?\((\d+)\):\s*",
                "<FILE>:<LINE>: ",
                line,
            )
            line = re.sub(
                r"(?:[A-Za-z]:)?[A-Za-z0-9_\-\.\/\\]+\.v(?:h|sv)?:(\d+):\s*(?:error:\s*)?",
                "<FILE>:<LINE>: ",
                line,
            )
            line = re.sub(r"\s+", " ", line).strip()
            if line and line not in normalized_lines:
                normalized_lines.append(line)
        return "\n".join(normalized_lines)

    @staticmethod
    def extract_error_signature(log_text):
        """Rút trích chữ ký lỗi chuẩn hóa (canonical signature) phục vụ chống trùng lặp Repair Card."""
        norm = ReflectionAgent.normalize_error_log(log_text)
        if not norm:
            return ""
        first_err = norm.splitlines()[0]
        for line in norm.splitlines():
            if "<FILE>:<LINE>:" in line or any(k in line.lower() for k in ("error", "illegal", "undefined", "redeclaration", "syntax", "failed", "mismatch", "timeout")):
                first_err = line
                break
        sig = first_err.lower()
        sig = re.sub(r"<file>:<line>:\s*", "", sig)
        sig = re.sub(r"['\"][A-Za-z0-9_]+['\"]", "<id>", sig)
        sig = re.sub(r"\b\d+\b", "<num>", sig)
        sig = re.sub(r"\s+", " ", sig).strip()
        return sig

    def load_repair_cards(self):
        """Đọc danh sách Repair Cards từ `knowledge_base/reflection_db.json`."""
        if not self.db_path or not os.path.exists(self.db_path):
            return []
        try:
            with open(self.db_path, "r", encoding="utf-8", errors="replace") as f:
                data = json.load(f)
            return [c for c in data if isinstance(c, dict)] if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def save_repair_cards(self, cards):
        """Lưu danh sách Repair Cards xuống `knowledge_base/reflection_db.json`."""
        if not self.db_path:
            return False
        parent = os.path.dirname(self.db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(cards, f, indent=2, ensure_ascii=False)
            f.write("\n")
        return True

    def match_repair_cards(self, log_text, normalized_log=""):
        """Khớp log lỗi (gốc và chuẩn hóa) với các Repair Card trong `reflection_db.json`."""
        cards = self.load_repair_cards()
        if not cards:
            return []
        norm = normalized_log or self.normalize_error_log(log_text)
        sig = self.extract_error_signature(log_text)
        haystack = f"{log_text or ''}\n{norm}"
        matched = []
        for card in cards:
            pat = card.get("pattern", "")
            card_sig = card.get("normalized_signature", "")
            hit = False
            if pat:
                try:
                    if re.search(pat, haystack, flags=re.IGNORECASE):
                        hit = True
                except re.error:
                    if pat.lower() in haystack.lower():
                        hit = True
            if not hit and card_sig and sig and card_sig == sig:
                hit = True
            if hit:
                matched.append(card)

        matched.sort(
            key=lambda c: (
                c.get("repair_action", "manual_llm_hint") != "manual_llm_hint",
                bool(c.get("verified", False)),
                int(c.get("success_count", 0)),
            ),
            reverse=True,
        )
        return matched

    def record_verified_repair(self, diagnosis, repair_action, repair_summary, pattern=None):
        """
        [Evidence-Driven arXiv:2606.28409] Ghi nhận bản vá đã được xác minh PASS vào `reflection_db.json`
        (chống trùng lặp theo `(error_type, repair_action)`, `normalized_signature`, hoặc `pattern`).
        """
        cards = self.load_repair_cards()
        diag = diagnosis or {}
        err_type = str(diag.get("error_type") or repair_action or "verified_repair").strip()
        norm_sig = str(diag.get("error_signature") or "").strip()
        if not norm_sig and diag.get("root_cause"):
            norm_sig = self.extract_error_signature(diag.get("root_cause", ""))
        pat = pattern or (re.escape(diag.get("root_cause", "").strip()) if diag.get("root_cause") else err_type)
        remedy_text = str(repair_summary or diag.get("suggested_fix") or "").strip()
        diagnosis_text = str(diag.get("root_cause") or diag.get("category") or "").strip()

        for card in cards:
            same_sig = bool(norm_sig and card.get("normalized_signature") == norm_sig)
            same_type_action = (
                card.get("error_type") == err_type and card.get("repair_action") == repair_action
            )
            same_pattern = bool(pat and card.get("pattern") == pat)
            if same_sig or same_type_action or same_pattern:
                card["verified"] = True
                card["success_count"] = int(card.get("success_count", 0)) + 1
                if repair_action and not card.get("repair_action"):
                    card["repair_action"] = repair_action
                if remedy_text and not card.get("remedy"):
                    card["remedy"] = remedy_text
                if diagnosis_text and not card.get("diagnosis"):
                    card["diagnosis"] = diagnosis_text
                self.save_repair_cards(cards)
                return card

        new_card = {
            "error_type": err_type,
            "pattern": pat,
            "normalized_signature": norm_sig or err_type,
            "diagnosis": diagnosis_text or f"Verified repair for {err_type}",
            "remedy": remedy_text or f"Apply {repair_action}",
            "repair_action": repair_action or "manual_llm_hint",
            "source": "evidence_driven",
            "verified": True,
            "success_count": 1,
        }
        cards.append(new_card)
        self.save_repair_cards(cards)
        return new_card

    @staticmethod
    def _extract_file_and_line(log_text):
        """Trích xuất (file_target, line_target, root_cause) từ log ModelSim hoặc Icarus."""
        if not log_text:
            return None, None, ""
        # ModelSim: <file.v>(42): <msg>
        m_ms = re.search(r"([A-Za-z0-9_\-\.\/\\:]+\.v(?:h|sv)?)\((\d+)\):\s*(.*)", log_text)
        if m_ms:
            return m_ms.group(1).replace("/", os.sep), int(m_ms.group(2)), m_ms.group(3).strip()
        # Icarus: <file.v>:42: [error:] <msg>
        m_iv = re.search(r"([A-Za-z0-9_\-\.\/\\:]+\.v(?:h|sv)?):(\d+):\s*(?:error:\s*)?(.*)", log_text)
        if m_iv:
            return m_iv.group(1).replace("/", os.sep), int(m_iv.group(2)), m_iv.group(3).strip()
        return None, None, ""

    def diagnose_error(self, KetQuaChay):
        """
        Chẩn đoán nguyên nhân gốc rễ (root cause) từ kết quả trả về của ModelSim / Icarus:
        - Chuẩn hóa log (Evidence-Driven) và đối chiếu Repair-Card Pool trong `reflection_db.json`.
        - Trích xuất vị trí file & số dòng lỗi theo cả ModelSim `<file.v>(<line>):` và Icarus `<file.v>:<line>:`.
        - Đính kèm lát cắt RTL ngược `backward_slice` (VeriSegue) khi đọc được file mục tiêu.
        """
        GiaiDoan = KetQuaChay.get("stage", "unknown")
        NhatKy = KetQuaChay.get("log", "")

        file_target, line_target, root_cause = self._extract_file_and_line(NhatKy)
        normalized_log = self.normalize_error_log(NhatKy)
        error_signature = self.extract_error_signature(NhatKy)
        matched_cards = self.match_repair_cards(NhatKy, normalized_log)
        top_card = matched_cards[0] if matched_cards else None

        ChanDoan = {
            "stage": GiaiDoan,
            "category": "Không rõ",
            "error_type": top_card.get("error_type", "") if top_card else "",
            "root_cause": root_cause,
            "suggested_fix": "",
            "file_target": file_target,
            "line_target": line_target,
            "normalized_log": normalized_log,
            "error_signature": error_signature,
            "matched_card": top_card,
            "backward_slice": "",
            "t_fail": None,
            "vcd_delta": "",
        }

        if GiaiDoan == "compile":
            ChanDoan["category"] = "Lỗi cú pháp biên dịch"
            if not ChanDoan["root_cause"]:
                ChanDoan["root_cause"] = "Trình biên dịch không tìm thấy symbol, lệch độ rộng bit hoặc sai cú pháp."
            ChanDoan["suggested_fix"] = "Kiểm tra khai báo module, dấu chấm phẩy, kiểu wire/reg."
        elif GiaiDoan == "simulate":
            if "TIMEOUT" in NhatKy:
                ChanDoan["category"] = "Tắc nghẽn FSM / Hết thời gian chờ"
                ChanDoan["root_cause"] = "Máy trạng thái FSM bị treo hoặc điều kiện kích hoạt không xảy ra."
                ChanDoan["suggested_fix"] = "Kiểm tra điều kiện chuyển trạng thái và tín hiệu bắt tay."
            elif "MISMATCH" in NhatKy or "FAIL" in NhatKy:
                ChanDoan["category"] = "Sai lệch kết quả logic / Testbench báo lỗi"
                ChanDoan["root_cause"] = "Đầu ra thực tế khác với đầu ra mong đợi trong Testbench."
                ChanDoan["suggested_fix"] = "Kiểm tra phương trình logic hoặc xung nhịp enable."

        if top_card:
            if top_card.get("diagnosis"):
                ChanDoan["category"] = top_card.get("error_type", ChanDoan["category"])
                if not ChanDoan["root_cause"]:
                    ChanDoan["root_cause"] = top_card["diagnosis"]
            if top_card.get("remedy"):
                ChanDoan["suggested_fix"] = top_card["remedy"]

        # Đính kèm lát cắt RTL ngược (VeriSegue) khi có file mục tiêu hợp lệ
        if file_target and os.path.exists(file_target):
            try:
                with open(file_target, "r", encoding="utf-8", errors="replace") as f:
                    rtl_src = f.read()
                sig_match = re.search(r"(?:Illegal reference to net|Undefined variable:?)\s*['\"]?([A-Za-z0-9_]+)['\"]?", NhatKy)
                slice_target = line_target if line_target else (sig_match.group(1) if sig_match else "")
                if slice_target:
                    ChanDoan["backward_slice"] = extract_backward_slice(rtl_src, slice_target, max_hops=3)
            except OSError:
                pass

        # Đính kèm bảng VCD Delta quanh T_fail (nhẹ RAM, Python thuần) khi có file .vcd
        try:
            from vcd_inspector import extract_fail_timestamp, inspect_vcd_delta
            ChanDoan["t_fail"] = extract_fail_timestamp(NhatKy)
            vcd_cand = KetQuaChay.get("vcd_path") if isinstance(KetQuaChay, dict) else None
            if not vcd_cand and file_target:
                base_stem = os.path.splitext(os.path.basename(file_target))[0].replace("tb_", "")
                sim_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sim")
                guess_vcd = os.path.join(sim_dir, f"{base_stem}.vcd")
                if os.path.exists(guess_vcd):
                    vcd_cand = guess_vcd
            if vcd_cand and os.path.exists(vcd_cand):
                delta = inspect_vcd_delta(vcd_cand, sim_log=NhatKy, t_fail=ChanDoan["t_fail"], window_steps=6)
                ChanDoan["vcd_delta"] = delta.get("table_text", "")
                if ChanDoan["t_fail"] is None:
                    ChanDoan["t_fail"] = delta.get("t_fail")
        except Exception:
            pass

        return ChanDoan

    # ------------------------------------------------------------------
    # Deterministic Repair Rules (Legacy Sửa 0..5 + CorrectHDL Verilog-2001)
    # ------------------------------------------------------------------

    def _repair_sync_module_name(self, file_path, code, diagnosis, log_text):
        khop_goi = re.search(r"Instantiation of '([A-Za-z0-9_]+)' failed", log_text)
        if not khop_goi:
            return False, code, ""
        module_thieu = khop_goi.group(1)
        thu_muc_hien_tai = os.path.dirname(file_path)
        thu_muc_src = os.path.join(os.path.dirname(thu_muc_hien_tai), "src") if "sim" in thu_muc_hien_tai else thu_muc_hien_tai
        module_thuc_te = None
        if os.path.exists(thu_muc_src):
            for ten_tep in os.listdir(thu_muc_src):
                if ten_tep.endswith(".v") and not ten_tep.startswith("tb_"):
                    with open(os.path.join(thu_muc_src, ten_tep), "r", encoding="utf-8", errors="replace") as tep_rtl:
                        khop_kb = re.search(r"module\s+([A-Za-z0-9_]+)", tep_rtl.read())
                        if khop_kb and not khop_kb.group(1).startswith("tb_"):
                            module_thuc_te = khop_kb.group(1)
                            break
        if module_thuc_te and module_thuc_te != module_thieu:
            new_code = re.sub(r"\b" + re.escape(module_thieu) + r"\b", module_thuc_te, code)
            if new_code != code:
                return True, new_code, f"Cập nhật tên module gọi '{module_thieu}' thành '{module_thuc_te}'"
        return False, code, ""

    def _repair_display_percent(self, file_path, code, diagnosis, log_text):
        if "Invalid format specifier" not in log_text and "%!" not in log_text:
            return False, code, ""
        lines = code.splitlines(keepends=True)
        changed = False
        for idx, line in enumerate(lines):
            if "%!" in line or ("%" in line and "$display" in line):
                updated = re.sub(r"100%!", r"100 PERCENT!", line)
                updated = re.sub(r"100%", r"100 PERCENT", updated)
                updated = re.sub(r"%!", r" PERCENT!", updated)
                if updated != line:
                    lines[idx] = updated
                    changed = True
        if changed:
            return True, "".join(lines), "Sửa ký tự format '%!' trong $display thành '100 PERCENT!'"
        return False, code, ""

    def _repair_missing_port_comma(self, file_path, code, diagnosis, log_text):
        if "syntax error, unexpected '.'" not in log_text and "unexpected IDENTIFIER" not in log_text:
            return False, code, ""
        lines = code.splitlines(keepends=True)
        changed = False
        for idx in range(len(lines) - 1):
            if re.search(r"\.[A-Za-z0-9_]+\s*\([^\)]*\)\s*$", lines[idx].strip()) and idx < len(lines) - 2:
                if lines[idx + 1].strip().startswith("."):
                    lines[idx] = lines[idx].rstrip() + ",\n"
                    changed = True
        if changed:
            return True, "".join(lines), "Bổ sung dấu phẩy ngăn cách danh sách cổng"
        return False, code, ""

    def _repair_sanitize_linter(self, file_path, code, diagnosis, log_text):
        clean_code = VerilogLinter.sanitize_verilog_code(code)
        if clean_code != code:
            return True, clean_code, "Chuẩn hóa cú pháp và format qua VerilogLinter"
        return False, code, ""

    def _repair_regenerate_tb(self, file_path, code, diagnosis, log_text):
        khop_cong = re.search(r"Port '([A-Za-z0-9_]+)' not found in the connected module", log_text)
        if not khop_cong:
            return False, code, ""
        thu_muc_hien_tai = os.path.dirname(file_path)
        thu_muc_src = os.path.join(os.path.dirname(thu_muc_hien_tai), "src") if "sim" in thu_muc_hien_tai else thu_muc_hien_tai
        ten_module = os.path.basename(file_path).replace("tb_", "").replace(".v", "")
        tep_rtl = os.path.join(thu_muc_src, f"{ten_module}.v")
        if os.path.exists(tep_rtl):
            from tb_generator import TBGenerator
            bo_tb = TBGenerator(thu_muc_hien_tai)
            bo_tb.generate_generic_tb(tep_rtl, ten_module)
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                regenerated = f.read()
            return True, regenerated, f"Tự động tái tạo Testbench đồng bộ 100% theo các cổng thực tế của {ten_module}.v"
        return False, code, ""

    def _repair_reg_to_wire_for_assign(self, file_path, code, diagnosis, log_text):
        if "Register is illegal in left-hand side of continuous assignment" not in log_text:
            return False, code, ""
        lines = code.splitlines(keepends=True)
        line_idx = (diagnosis.get("line_target") or 0) - 1
        if not (0 <= line_idx < len(lines)):
            return False, code, ""
        m_asg = re.search(r"\bassign\s+([A-Za-z0-9_]+)\s*=", lines[line_idx])
        if not m_asg:
            return False, code, ""
        sig = m_asg.group(1)
        always_blocks = _find_always_blocks(code)
        assigned_in_always = any(
            re.search(rf"(?<![<>=!])\b{re.escape(sig)}\s*(?:<=|=)(?!=)", blk["masked_body"])
            for blk in always_blocks
        )
        if assigned_in_always:
            lines.pop(line_idx)
            return True, "".join(lines), f"Xóa câu lệnh assign dư thừa cho '{sig}' vì đã gán trong khối always"

        updated = re.sub(
            rf"\b(output\s+)reg(\s+(?:signed\s+)?(?:\[[^\]]+\]\s*)?{re.escape(sig)}\b)",
            r"\1wire\2",
            code,
        )
        if updated == code:
            updated = re.sub(
                rf"\breg(\s+(?:signed\s+)?(?:\[[^\]]+\]\s*)?{re.escape(sig)}\b)",
                r"wire\1",
                code,
            )
        if updated != code:
            return True, updated, f"Đổi khai báo '{sig}' từ reg sang wire để hợp lệ với câu lệnh assign"
        return False, code, ""

    def _repair_int_to_integer(self, file_path, code, diagnosis, log_text):
        """
        [CorrectHDL arXiv:2511.16395] Chuyển `int` (SystemVerilog) sang `integer` (Verilog-2001):
        - Chuyển `for (int i = ...)` -> `for (i = ...)` và hoist `integer i;` lên đầu thân module.
        - Chuyển khai báo `int x;` / `int x = 0;` -> `integer x;` / `integer x = 0;` (bỏ qua comment/string).
        """
        masked = _mask_comments_and_strings(code)
        has_int_kw = bool(re.search(r"\bint\b", masked))
        if not has_int_kw:
            return False, code, ""

        # Chỉ kích hoạt khi log có dấu hiệu lỗi liên quan `int` hoặc lỗi compile cú pháp
        int_error_hint = bool(
            re.search(r"near\s+['\"]?int['\"]?|SystemVerilog.*int|Undefined variable:\s*['\"]?int['\"]?|syntax error", log_text, re.IGNORECASE)
        )
        if log_text and not int_error_hint and diagnosis.get("stage") != "compile":
            return False, code, ""

        updated = code
        hoisted_vars = []

        # 1) Xử lý `for (int i = ...)` -> `for (i = ...)` + ghi nhận biến cần hoist `integer i;`
        for_matches = list(re.finditer(r"\bfor\s*\(\s*int\s+([A-Za-z_][A-Za-z0-9_]*)\b", _mask_comments_and_strings(updated)))
        for fm in reversed(for_matches):
            var_name = fm.group(1)
            if var_name not in hoisted_vars:
                hoisted_vars.append(var_name)
            # Xóa từ khóa `int ` ngay trong `for (int var`
            m_kw = re.search(r"\bint\b", fm.group(0))
            int_start = fm.start() + m_kw.start()
            int_end = fm.start(1)
            updated = updated[:int_start] + updated[int_end:]

        # Hoist `integer <var>;` vào đầu thân module nếu chưa khai báo
        if hoisted_vars:
            masked_now = _mask_comments_and_strings(updated)
            mod_hdr = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\([\s\S]*?\))?\s*\([\s\S]*?\)\s*;", masked_now)
            insert_pos = mod_hdr.end() if mod_hdr else 0
            to_insert = []
            for var_name in reversed(hoisted_vars):
                if not re.search(rf"\binteger\b[^;]*\b{re.escape(var_name)}\b", masked_now):
                    to_insert.append(f"\n    integer {var_name};")
            if to_insert:
                updated = updated[:insert_pos] + "".join(to_insert) + updated[insert_pos:]

        # 2) Thay thế các khai báo `int` còn lại ngoài comment/string thành `integer`
        masked_now = _mask_comments_and_strings(updated)
        int_matches = list(re.finditer(r"\bint\b", masked_now))
        for im in reversed(int_matches):
            updated = updated[:im.start()] + "integer" + updated[im.end():]

        if updated != code:
            return True, updated, "CorrectHDL: Chuyển kiểu 'int' (SystemVerilog) sang 'integer' chuẩn Verilog-2001"
        return False, code, ""

    def _repair_duplicate_param_decl(self, file_path, code, diagnosis, log_text):
        """
        [CorrectHDL arXiv:2511.16395] Xóa khai báo `parameter` trùng lặp trong thân module
        khi parameter đó đã được khai báo trong danh sách `#(...)` của module header.
        """
        masked = _mask_comments_and_strings(code)
        mod_param_hdr = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*#\s*\(", masked)
        if not mod_param_hdr:
            return False, code, ""

        param_open = mod_param_hdr.end() - 1
        param_close = _find_balanced_parens(masked, param_open)
        if param_close == -1:
            return False, code, ""

        # Tìm danh sách cổng `(...);` ngay sau `#(...)`
        port_search = re.match(r"\s*\(", masked[param_close + 1:])
        if not port_search:
            return False, code, ""
        port_open = param_close + 1 + port_search.end() - 1
        port_close = _find_balanced_parens(masked, port_open)
        if port_close == -1:
            return False, code, ""
        semi_match = re.match(r"\s*;", masked[port_close + 1:])
        if not semi_match:
            return False, code, ""
        body_start = port_close + 1 + semi_match.end()

        # Trích tên các parameter đã khai báo trong `#(...)`
        header_params = set()
        for item in _split_top_level_commas(masked[param_open + 1:param_close]):
            m_name = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:=[\s\S]*)?$", item.strip())
            if m_name and m_name.group(1) not in _VERILOG_KEYWORDS:
                header_params.add(m_name.group(1))
        if not header_params:
            return False, code, ""

        # Tìm các `parameter ...;` trong thân module trùng với header_params
        mod_end_match = re.search(r"\bendmodule\b", masked[body_start:])
        body_end = body_start + mod_end_match.start() if mod_end_match else len(code)

        edits = []
        removed_names = []
        for pm in re.finditer(r"(^[ \t]*)parameter\b([^;]+);([ \t]*\r?\n)?", masked[body_start:body_end], flags=re.MULTILINE):
            abs_start = body_start + pm.start()
            abs_end = body_start + pm.end()
            indent = pm.group(1)
            raw_items_start = body_start + pm.start(2)
            raw_items_end = body_start + pm.end(2)
            raw_items_text = code[raw_items_start:raw_items_end]
            masked_items = _split_top_level_commas(pm.group(2))
            raw_items = _split_top_level_commas(raw_items_text)

            kept_items = []
            local_removed = []
            for idx_item, m_item in enumerate(masked_items):
                m_lhs = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*=[\s\S]*$", m_item.strip())
                p_name = m_lhs.group(1) if m_lhs else ""
                if p_name in header_params:
                    local_removed.append(p_name)
                else:
                    kept_items.append(raw_items[idx_item].strip())

            if local_removed:
                removed_names.extend(local_removed)
                if not kept_items:
                    edits.append((abs_start, abs_end, ""))
                else:
                    trailing_nl = pm.group(3) or ""
                    edits.append((abs_start, abs_end, f"{indent}parameter {', '.join(kept_items)};{trailing_nl}"))

        if not edits:
            return False, code, ""

        updated = code
        for abs_start, abs_end, repl in reversed(edits):
            updated = updated[:abs_start] + repl + updated[abs_end:]

        if updated != code:
            unique_names = ", ".join(dict.fromkeys(removed_names))
            return True, updated, f"CorrectHDL: Xóa khai báo parameter trùng lặp ({unique_names}) trong thân module vì đã có trong #(...)"
        return False, code, ""

    def _repair_wire_to_reg_in_always(self, file_path, code, diagnosis, log_text):
        """
        [CorrectHDL arXiv:2511.16395] Sửa lỗi `Illegal reference to net "<sig>"` khi gán
        tín hiệu kiểu `wire` / `output` bên trong khối `always`:
        - Bảo vệ cổng `input` (tuyệt đối không đổi `input` thành `reg`).
        - Hỗ trợ cả ANSI port list (kể cả khai báo gộp `output [7:0] a, y`) và `wire`/`output` trong thân.
        """
        target_sigs = re.findall(
            r"Illegal reference to net\s+['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?",
            log_text,
        )
        target_sigs.extend(
            re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s+is not a valid l-value", log_text)
        )
        target_sigs.extend(
            re.findall(r"procedural assignment to a non-register\s+['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", log_text, re.IGNORECASE)
        )
        target_sigs = list(dict.fromkeys(target_sigs))
        if not target_sigs:
            return False, code, ""

        updated = code
        repaired_sigs = []

        for sig in target_sigs:
            masked = _mask_comments_and_strings(updated)
            # Guard: không sửa nếu là khai báo input port ở thân module (Verilog-1995)
            if re.search(rf"^[ \t]*input\b[^;]*\b{re.escape(sig)}\b", masked, flags=re.MULTILINE):
                continue

            changed_sig = False
            # 1) Kiểm tra ANSI header port list `module name #(...) ( <ports> );`
            m_mod = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\([\s\S]*?\))?\s*\(", masked)
            if m_mod:
                hdr_open = m_mod.end() - 1
                hdr_close = _find_balanced_parens(masked, hdr_open)
                if hdr_close != -1:
                    hdr_raw = updated[hdr_open + 1:hdr_close]
                    hdr_masked = masked[hdr_open + 1:hdr_close]
                    if re.search(r"\b(input|output|inout)\b", hdr_masked):
                        raw_entries = _split_top_level_commas(hdr_raw)
                        masked_entries = _split_top_level_commas(hdr_masked)
                        cur_dir = "input"
                        cur_qual = ""
                        is_input_port = False
                        new_entries = list(raw_entries)
                        for idx_e, me in enumerate(masked_entries):
                            me_s = me.strip()
                            if re.search(r"\binput\b", me_s):
                                cur_dir = "input"
                                cur_qual = ""
                            elif re.search(r"\b(output|inout)\b", me_s):
                                cur_dir = re.search(r"\b(output|inout)\b", me_s).group(1)
                                qm = re.search(r"\b(?:output|inout)\b\s*(?:wire|reg)?\s*((?:signed\s+)?(?:\[[^\]]+\]\s*)?)", me_s)
                                cur_qual = qm.group(1) if qm else ""
                            m_pname = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*$", me_s)
                            pname = m_pname.group(1) if m_pname else ""
                            if pname == sig:
                                if cur_dir == "input":
                                    is_input_port = True
                                    break
                                if cur_dir in ("output", "inout"):
                                    entry = raw_entries[idx_e]
                                    if re.search(r"\b(?:output|inout)\b", me_s):
                                        if not re.search(r"\breg\b", me_s):
                                            if re.search(r"\bwire\b", me_s):
                                                entry_new = re.sub(r"\bwire\b", "reg", entry, count=1)
                                            else:
                                                entry_new = re.sub(r"\b(output|inout)\b", r"\1 reg", entry, count=1)
                                            new_entries[idx_e] = entry_new
                                            changed_sig = True
                                    else:
                                        # Cổng gộp: `output [7:0] a, y` -> tách riêng `output reg [7:0] y`
                                        entry_new = re.sub(
                                            rf"\b{re.escape(sig)}\b",
                                            f"{cur_dir} reg {cur_qual}{sig}",
                                            entry,
                                            count=1,
                                        )
                                        new_entries[idx_e] = entry_new
                                        changed_sig = True
                                    break
                        if is_input_port:
                            continue
                        if changed_sig:
                            updated = updated[:hdr_open + 1] + ",".join(new_entries) + updated[hdr_close:]
                            repaired_sigs.append(sig)
                            continue

            # 2) Kiểm tra khai báo `output` hoặc `wire` trong thân module
            masked = _mask_comments_and_strings(updated)
            decl_re = re.compile(
                r"(^[ \t]*)(output(?:\s+wire)?|wire)\s+((?:signed\s+)?(?:\[[^\]]+\]\s*)?)([^;]+);",
                flags=re.MULTILINE,
            )
            for dm in decl_re.finditer(masked):
                indent = dm.group(1)
                kw = dm.group(2)
                qual = dm.group(3)
                names_masked = _split_top_level_commas(dm.group(4))
                names_raw = _split_top_level_commas(updated[dm.start(4):dm.end(4)])
                found_idx = None
                for i_n, nm in enumerate(names_masked):
                    m_id = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\b", nm)
                    if m_id and m_id.group(1) == sig:
                        found_idx = i_n
                        break
                if found_idx is None:
                    continue

                new_kw = "output reg" if kw.startswith("output") else "reg"
                if len(names_raw) == 1:
                    repl = f"{indent}{new_kw} {qual}{names_raw[0].strip()};"
                else:
                    remaining = [r.strip() for j, r in enumerate(names_raw) if j != found_idx]
                    moved = names_raw[found_idx].strip()
                    repl = f"{indent}{kw} {qual}{', '.join(remaining)};\n{indent}{new_kw} {qual}{moved};"
                updated = updated[:dm.start()] + repl + updated[dm.end():]
                changed_sig = True
                repaired_sigs.append(sig)
                break

            # 3) Nếu là net ngầm định (chưa có khai báo wire/reg), chèn `reg sig;` sau header module
            if not changed_sig and not re.search(rf"\breg\b[^;]*\b{re.escape(sig)}\b", _mask_comments_and_strings(updated)):
                m_hdr_end = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\([\s\S]*?\))?\s*\([\s\S]*?\)\s*;", _mask_comments_and_strings(updated))
                if m_hdr_end:
                    updated = updated[:m_hdr_end.end()] + f"\n    reg {sig};" + updated[m_hdr_end.end():]
                    repaired_sigs.append(sig)

        if updated != code and repaired_sigs:
            return True, updated, f"CorrectHDL: Đổi khai báo '{', '.join(repaired_sigs)}' từ wire/net sang reg để hợp lệ trong khối always"
        return False, code, ""

    def _repair_guard_undefined_clk(self, file_path, code, diagnosis, log_text):
        """
        [CorrectHDL arXiv:2511.16395] Guard & Report cho lỗi `Undefined variable: clk`:
        - Nếu module KHÔNG khai báo `clk` và khối `always @(posedge clk)` thực chất là logic tổ hợp
          (không có `rst`/`reset`/`clr`, không có tự hồi tiếp trạng thái): chuyển an toàn sang `always @(*)`
          (và chuyển `<=` trong khối đó sang `=`).
        - Nếu khối `always @(posedge clk)` có reset hoặc tự hồi tiếp tuần tự (VD: `cnt <= cnt + 1`):
          GUARD từ chối chuyển sang `always @(*)` để tránh vòng lặp tổ hợp, đồng thời ghi nhận báo cáo chẩn đoán.
        """
        if not re.search(r"Undefined variable:\s*['\"]?clk['\"]?|Unable to bind wire/reg\s*['\"]?clk['\"]?", log_text, re.IGNORECASE):
            return False, code, ""

        masked = _mask_comments_and_strings(code)
        # Kiểm tra `clk` có được khai báo trong danh sách cổng hay khai báo biến cục bộ không
        m_hdr = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\([\s\S]*?\))?\s*\(([\s\S]*?)\)\s*;", masked)
        clk_declared = False
        if m_hdr and re.search(r"\bclk\b", m_hdr.group(1)):
            clk_declared = True
        if re.search(r"\b(?:input|output|inout|wire|reg)\b[^;]*\bclk\b", masked):
            clk_declared = True
        if clk_declared:
            return False, code, ""

        blocks = _find_always_blocks(code, masked)
        clk_blocks = [b for b in blocks if re.search(r"\b(?:posedge|negedge)\s+clk\b", b["sensitivity"])]
        if not clk_blocks:
            return False, code, ""

        updated = code
        converted_count = 0
        guarded_reasons = []

        for blk in reversed(clk_blocks):
            sens = blk["sensitivity"]
            body_masked = blk["masked_body"]
            has_reset = bool(
                re.search(r"\b(?:rst|rst_n|reset|reset_n|clr)\b", sens, re.IGNORECASE)
                or re.search(r"\bif\s*\(\s*!?\s*(?:rst|rst_n|reset|reset_n|clr)\b", body_masked, re.IGNORECASE)
            )
            proc_assigns = _find_procedural_assignments(body_masked)
            lhs_sigs = {sig for sig, _ in proc_assigns}
            rhs_sigs = set()
            for _, rhs_expr in proc_assigns:
                rhs_sigs.update(_extract_identifiers(rhs_expr))
            has_state_feedback = bool(lhs_sigs & rhs_sigs)

            if has_reset or has_state_feedback:
                reason = "reset signal" if has_reset else f"stateful feedback ({', '.join(sorted(lhs_sigs & rhs_sigs))})"
                guarded_reasons.append(
                    f"GUARD: Khối always @({sens}) ở dòng {blk['start_line']} chứa {reason} nhưng thiếu cổng 'clk' — từ chối đổi sang always @(*)."
                )
                continue

            # An toàn cho tổ hợp -> chuyển `always @(posedge clk)` -> `always @(*)` và `<=` ở vế gán -> `=`
            body_converted = re.sub(
                r"((?:^|[;)\r\n])\s*|\b(?:begin|else)\b\s*)([A-Za-z_][A-Za-z0-9_]*(?:\s*\[[^\]]+\])?\s*)<=",
                r"\1\2=",
                blk["body"],
            )
            updated = updated[:blk["start"]] + "always @(*)" + body_converted + updated[blk["end"]:]
            converted_count += 1

        if guarded_reasons:
            report = " ".join(guarded_reasons)
            self._last_guard_report = report
            if isinstance(diagnosis, dict):
                diagnosis["guard_report"] = report
                diagnosis["suggested_fix"] = report

        if converted_count > 0 and updated != code:
            msg = f"CorrectHDL Guard: Đổi {converted_count} khối always @(posedge clk) tổ hợp không có cổng clk sang always @(*)"
            if guarded_reasons:
                msg += f"; {guarded_reasons[0]}"
            return True, updated, msg
        return False, code, ""

    def _resolve_target_file(self, DuongDanFile, ChanDoan):
        """Hỗ trợ truyền cả đường dẫn đơn (str) lẫn danh sách file (list/tuple) như từ camunda_web/worker.py."""
        if isinstance(DuongDanFile, (list, tuple)):
            candidates = [p for p in DuongDanFile if p and os.path.exists(p)]
            if not candidates:
                return None
            file_target = ChanDoan.get("file_target") if isinstance(ChanDoan, dict) else None
            if file_target:
                target_base = os.path.basename(file_target)
                for cand in candidates:
                    if os.path.abspath(cand) == os.path.abspath(file_target) or os.path.basename(cand) == target_base:
                        return cand
            return candidates[0]
        return DuongDanFile if DuongDanFile and os.path.exists(DuongDanFile) else None

    def apply_auto_repair(self, DuongDanFile, ChanDoan, NhatKy="", top_module=None):
        """
        Tự động vá lỗi vào file Verilog dựa trên log lỗi thực tế từ simulator:
        1. Đối chiếu Repair Cards trong `knowledge_base/reflection_db.json` (Evidence-Driven).
        2. Áp dụng các chiến lược vá xác định (Sửa 0..5 + CorrectHDL Verilog-2001 rules).
        Trả về `(True, mô_tả_vá)` nếu file có thay đổi, hoặc `(False, ...)` để dừng vòng lặp.
        """
        self._last_repair_meta = None
        self._last_guard_report = ""

        # Tương thích ngược nếu caller truyền `sim_result` làm tham số thứ 2 và bỏ qua NhatKy
        diag = ChanDoan if isinstance(ChanDoan, dict) else {}
        log_text = NhatKy if NhatKy else diag.get("log", "")
        if "log" in diag and "root_cause" not in diag:
            diag = self.diagnose_error(diag)

        target_file = self._resolve_target_file(DuongDanFile, diag)
        if not target_file:
            return False, "Không tìm thấy file cần sửa"

        with open(target_file, "r", encoding="utf-8", errors="replace") as f:
            original_code = f.read()

        current_code = original_code
        repair_notes = []
        executed_actions = set()
        applied_actions = []

        # 1) Ưu tiên thử các Repair Card khớp từ `reflection_db.json`
        matched_cards = self.match_repair_cards(log_text, diag.get("normalized_log", ""))
        for card in matched_cards:
            action = card.get("repair_action", "")
            handler_name = self._ACTION_HANDLERS.get(action)
            if not handler_name or action in executed_actions:
                continue
            executed_actions.add(action)
            changed, next_code, note = getattr(self, handler_name)(target_file, current_code, diag, log_text)
            if changed:
                current_code = next_code
                applied_actions.append((action, card.get("error_type", action), card.get("pattern", "")))
                repair_notes.append(f"[Card:{card.get('error_type', action)}] {note}")

        # 2) Chạy tuần tự các quy tắc xác định còn lại nếu chưa được card xử lý
        for action in self._DEFAULT_RULE_ORDER:
            if action in executed_actions:
                continue
            executed_actions.add(action)
            handler_name = self._ACTION_HANDLERS[action]
            changed, next_code, note = getattr(self, handler_name)(target_file, current_code, diag, log_text)
            if changed:
                current_code = next_code
                applied_actions.append((action, diag.get("error_type") or action, ""))
                repair_notes.append(note)

        if current_code != original_code and repair_notes:
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(current_code)
            summary = "; ".join(repair_notes)
            primary_action, primary_err_type, primary_pattern = applied_actions[0]
            self._last_repair_meta = {
                "repair_action": primary_action,
                "error_type": primary_err_type,
                "pattern": primary_pattern,
                "summary": summary,
                "file_target": target_file,
            }
            return True, summary

        if self._last_guard_report:
            return False, self._last_guard_report

        return False, "Không có mẫu vá tự động khớp với lỗi này"

    def execute_closed_loop_flow(self, DanhSachFileVerilog, ModuleDau=None, SoLanThuToiDa=3, top_module=None, max_retries=None):
        """
        [Spec2RTL Fig. 3 - Vòng lặp Tự Phản Hồi Khép Kín]
        Luồng thực thi:
          1) Chạy mô phỏng lần đầu qua EDASimulator. Nếu PASS ngay -> thoát vòng lặp, trả kết quả.
          2) Nếu FAIL và còn lượt thử (`LanThu < SoLanThuToiDa`):
             - Gọi `diagnose_error()` để xác định loại lỗi, `file_target` và `backward_slice`.
             - FALLBACK chọn file tồn tại đầu tiên nếu log không chỉ rõ `file_target`.
             - Gọi `apply_auto_repair()`:
               + Nếu vá được (`DaSua == True`): chạy lại mô phỏng; nếu PASS -> tự động ghi nhận
                 Repair Card đã kiểm chứng vào `reflection_db.json` rồi trả về ngay!
               + Nếu không vá được (`DaSua == False`): `break` thoát sớm, trả về FAIL để Bước 5 báo cáo.
        """
        ModuleDau = ModuleDau or top_module or "tb_top_soc"
        if max_retries is not None:
            SoLanThuToiDa = max_retries
        LanThu = 0
        KetQuaHienTai = self.simulator.run_flow(DanhSachFileVerilog, top_module=ModuleDau)

        while not KetQuaHienTai.get("success", False) and LanThu < SoLanThuToiDa:
            LanThu += 1
            print(f"\n>>> [VÒNG LẶP TỰ PHẢN HỒI REFLECTION - LẦN {LanThu}/{SoLanThuToiDa}] <<<")
            ChanDoan = self.diagnose_error(KetQuaHienTai)
            print(f" -> Phát hiện lỗi ở giai đoạn: [{ChanDoan['stage'].upper()}]")
            print(f" -> Loại lỗi: {ChanDoan['category']}")
            print(f" -> Nguyên nhân: {ChanDoan['root_cause']}")

            FileCanSua = ChanDoan.get("file_target")
            if not FileCanSua or not os.path.exists(FileCanSua):
                # Khớp theo tên file nếu log trả về đường dẫn tương đối/khác workdir
                if FileCanSua:
                    target_base = os.path.basename(FileCanSua)
                    for FileRtl in DanhSachFileVerilog:
                        if os.path.exists(FileRtl) and os.path.basename(FileRtl) == target_base:
                            FileCanSua = FileRtl
                            break
                if not FileCanSua or not os.path.exists(FileCanSua):
                    for FileRtl in DanhSachFileVerilog:
                        if os.path.exists(FileRtl):
                            FileCanSua = FileRtl
                            break

            if FileCanSua and os.path.exists(FileCanSua):
                print(f" -> Đang tự động vá lỗi trên: {os.path.basename(FileCanSua)}...")
                DaSua, ThongDiepSua = self.apply_auto_repair(FileCanSua, ChanDoan, KetQuaHienTai.get("log", ""))
                if DaSua:
                    repair_meta = self._last_repair_meta or {}
                    print(f"    * [Hành động vá lỗi]: {ThongDiepSua}")
                    print(f"    * Đang chạy lại mô phỏng EDA...")
                    KetQuaHienTai = self.simulator.run_flow(DanhSachFileVerilog, top_module=ModuleDau)
                    if KetQuaHienTai.get("success", False):
                        try:
                            self.record_verified_repair(
                                ChanDoan,
                                repair_meta.get("repair_action", "auto_repair"),
                                ThongDiepSua,
                                pattern=repair_meta.get("pattern") or None,
                            )
                        except OSError:
                            pass
                        print(f"\n>>> [TỰ VÁ LỖI THÀNH CÔNG]: Mạch '{ModuleDau}' đã đạt 100% PASS ở lần {LanThu}! <<<\n")
                        return KetQuaHienTai
                else:
                    print(f"    * [Thông báo]: {ThongDiepSua}")
                    break
            else:
                break

        return KetQuaHienTai
