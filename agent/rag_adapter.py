"""
Module: rag_adapter.py
Chức năng: Tái sử dụng và thích nghi (adapt) thông minh các mẫu Verilog từ kho RAG
(`knowledge_base/hardware_db.json`) cho đề bài mới chưa có template chuyên biệt.
Hoạt động thuần offline (backend LSA nhẹ RAM), tự động đổi tên module, ánh xạ
cổng I/O theo tên/vai trò/chiều, giữ an toàn không va chạm tên và kiểm tra AST Linter.
"""

import re
from typing import Dict, List, Optional, Tuple

from verilog_linter import VerilogLinter


def _extract_entry_code(entry: Dict) -> str:
    """Lấy mã Verilog từ một mục dữ liệu trong knowledge_matcher."""
    if not isinstance(entry, dict):
        return ""
    for key in ("golden_rtl", "rtl_code", "verilog", "code"):
        val = entry.get(key)
        if isinstance(val, str) and "module" in val and "endmodule" in val:
            return val
    return ""


def _extract_entry_score(entry: Dict, fallback: float = 0.0) -> float:
    """Lấy điểm tương đồng của một mục RAG."""
    if not isinstance(entry, dict):
        return fallback
    for key in ("score", "similarity", "hybrid_score", "conf", "confidence"):
        val = entry.get(key)
        if isinstance(val, (int, float)):
            return float(val)
    return fallback


def _parse_ansi_ports(code: str) -> Tuple[Optional[str], List[Dict]]:
    """Trích xuất tên module và danh sách cổng ANSI từ mã Verilog."""
    match = re.search(
        r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:#\s*\(.*?\))?\s*\((.*?)\)\s*;",
        code,
        re.DOTALL,
    )
    if not match:
        return None, []
    mod_name = match.group(1)
    port_block = re.sub(r"//.*", "", match.group(2))
    port_block = re.sub(r"/\*.*?\*/", "", port_block, flags=re.DOTALL)

    ports: List[Dict] = []
    for raw in port_block.split(","):
        raw = raw.strip()
        if not raw:
            continue
        pm = re.search(
            r"\b(input|output|inout)\s+(?:(?:wire|reg|logic|signed|unsigned)\s+)*"
            r"(?:\[\s*([^:\]]+)\s*:\s*([^\]]+)\s*\]\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*$",
            raw,
        )
        if not pm:
            continue
        direction, msb, lsb, name = pm.groups()
        if msb and lsb and msb.strip().isdigit() and lsb.strip().isdigit():
            width = abs(int(msb) - int(lsb)) + 1
        else:
            width = 1
        ports.append({"name": name, "direction": direction, "width": width})
    return mod_name, ports


def _classify_port_role(name: str, direction: str) -> str:
    """Phân loại vai trò cơ bản của cổng I/O để ánh xạ linh hoạt."""
    low = name.lower()
    if direction == "input":
        if low in ("clk", "clock", "i_clk"):
            return "clk"
        if low in ("rst_n", "reset_n", "rstn", "aresetn", "arst_n", "i_rst_n"):
            return "rst_n"
        if low in ("rst", "reset", "clr", "clear", "sclr", "i_rst"):
            return "rst"
        if low in ("en", "enable", "ce", "clk_en", "i_en"):
            return "en"
        if any(k in low for k in ("load", "ld", "wr_en", "we")):
            return "load"
        return "in_data"
    if direction == "output":
        if any(k in low for k in ("valid", "done", "ready", "flag", "full", "empty", "ovf", "carry")):
            return "out_flag"
        return "out_data"
    return "inout"


def build_port_mapping(src_ports: List[Dict], spec_ports: List[Dict]) -> Dict[str, str]:
    """
    Xây dựng bảng ánh xạ {tên_cổng_mẫu -> tên_cổng_đích} ưu tiên:
      1. Trùng tên chính xác (không phân biệt hoa thường) & cùng chiều.
      2. Trùng vai trò (clk/rst/rst_n/en/load/out_flag) & cùng chiều.
      3. Cổng còn lại cùng chiều, ưu tiên độ rộng bit gần nhất.
    """
    if not src_ports or not spec_ports:
        return {}

    mapping: Dict[str, str] = {}
    used_src = set()
    used_dst = set()

    # Bước 1: Trùng tên
    spec_by_key = {(p["direction"], p["name"].lower()): p for p in spec_ports}
    for sp in src_ports:
        key = (sp["direction"], sp["name"].lower())
        if key in spec_by_key:
            dp = spec_by_key[key]
            mapping[sp["name"]] = dp["name"]
            used_src.add(sp["name"])
            used_dst.add(dp["name"])

    # Bước 2: Trùng vai trò
    for sp in src_ports:
        if sp["name"] in used_src:
            continue
        s_role = _classify_port_role(sp["name"], sp["direction"])
        if s_role in ("in_data", "out_data", "inout"):
            continue
        for dp in spec_ports:
            if dp["name"] in used_dst or dp["direction"] != sp["direction"]:
                continue
            if _classify_port_role(dp["name"], dp["direction"]) == s_role:
                mapping[sp["name"]] = dp["name"]
                used_src.add(sp["name"])
                used_dst.add(dp["name"])
                break

    # Bước 3: Ghép theo chiều + độ rộng bit gần nhất
    for sp in src_ports:
        if sp["name"] in used_src:
            continue
        candidates = [
            dp for dp in spec_ports
            if dp["name"] not in used_dst and dp["direction"] == sp["direction"]
        ]
        if not candidates:
            continue
        candidates.sort(key=lambda dp: abs(dp.get("width", 1) - sp.get("width", 1)))
        dp = candidates[0]
        mapping[sp["name"]] = dp["name"]
        used_src.add(sp["name"])
        used_dst.add(dp["name"])

    return mapping


def _apply_safe_renames(code: str, mapping: Dict[str, str]) -> str:
    """Đổi tên định danh theo ranh giới từ bằng placeholder để tránh va chạm."""
    active = {old: new for old, new in mapping.items() if old and new and old != new}
    if not active:
        return code

    # Bảo vệ comment khỏi bị đổi nhầm
    placeholders: Dict[str, str] = {}
    out = code

    # Thay tên dài trước để tránh khớp tiền tố không mong muốn
    sorted_items = sorted(active.items(), key=lambda kv: len(kv[0]), reverse=True)
    for idx, (old_name, new_name) in enumerate(sorted_items):
        token = f"__RAG_PORT_{idx}__"
        placeholders[token] = new_name
        out = re.sub(rf"\b{re.escape(old_name)}\b", token, out)

    for token, new_name in placeholders.items():
        out = out.replace(token, new_name)
    return out


class RAGTemplateAdapter:
    """Tìm kiếm và thích nghi mẫu Verilog từ `hardware_db.json` thuần offline."""

    def __init__(self, matcher=None, min_score: float = 0.35, vector_backend: str = "lsa"):
        self._matcher = matcher
        self.min_score = min_score
        self.vector_backend = vector_backend

    def _get_matcher(self):
        if self._matcher is None:
            from knowledge_matcher import KnowledgeMatcher
            self._matcher = KnowledgeMatcher(vector_backend=self.vector_backend)
        return self._matcher

    def adapt_verilog(
        self,
        source_code: str,
        target_module: str,
        spec_ports: Optional[List[Dict]] = None,
        port_enforcer=None,
    ) -> Tuple[Optional[str], Dict]:
        """Biến đổi một mẫu Verilog cho khớp tên module & cổng I/O đích."""
        if not source_code or "module" not in source_code or "endmodule" not in source_code:
            return None, {"reason": "invalid_source_code"}

        code = VerilogLinter.sanitize_verilog_code(source_code)
        src_mod, src_ports = _parse_ansi_ports(code)
        if not src_mod:
            return None, {"reason": "unparseable_module_header"}

        # 1. Đổi tên module
        if target_module and src_mod != target_module:
            code = re.sub(
                rf"\bmodule\s+{re.escape(src_mod)}\b",
                f"module {target_module}",
                code,
                count=1,
            )

        # 2. Ánh xạ & đổi tên cổng I/O an toàn
        mapping: Dict[str, str] = {}
        if spec_ports and src_ports:
            mapping = build_port_mapping(src_ports, spec_ports)
            code = _apply_safe_renames(code, mapping)

        # 3. Ép chuẩn header cổng nếu có port_enforcer
        if port_enforcer is not None and spec_ports:
            code = port_enforcer.enforce(code, spec_ports)

        # 4. Kiểm tra lại bằng VerilogLinter
        code = VerilogLinter.sanitize_verilog_code(code)
        lint_res = VerilogLinter.lint_check(code)
        if not lint_res.get("valid", False):
            return None, {
                "reason": "lint_failed",
                "errors": lint_res.get("errors", []),
                "src_module": src_mod,
            }

        return code, {
            "src_module": src_mod,
            "target_module": target_module,
            "port_mapping": mapping,
            "lint_warnings": lint_res.get("warnings", []),
        }

    def adapt_from_spec(
        self,
        spec_text: str,
        module_name: str,
        spec_ports: Optional[List[Dict]] = None,
        min_score: Optional[float] = None,
        top_k: int = 5,
        port_enforcer=None,
    ) -> Tuple[Optional[str], Optional[Dict]]:
        """Tìm mẫu RAG phù hợp (điểm >= min_score) và thích nghi thành RTL hoàn chỉnh."""
        threshold = self.min_score if min_score is None else min_score
        try:
            matcher = self._get_matcher()
            best, match_kind, match_conf, ranked = matcher.search(
                spec_text, top_k=top_k, mode="hybrid"
            )
        except Exception:
            return None, None

        candidates = list(ranked or [])
        if best and best not in candidates:
            candidates.insert(0, best)

        for idx, entry in enumerate(candidates):
            score = _extract_entry_score(
                entry, fallback=(float(match_conf) if idx == 0 else 0.0)
            )
            if score < threshold:
                continue
            src_code = _extract_entry_code(entry)
            if not src_code:
                continue
            adapted, meta = self.adapt_verilog(
                src_code,
                target_module=module_name,
                spec_ports=spec_ports,
                port_enforcer=port_enforcer,
            )
            if adapted:
                meta["score"] = round(score, 4)
                meta["match_kind"] = match_kind
                meta["source_name"] = entry.get("name") or entry.get("module_name") or meta.get("src_module")
                return adapted, meta

        return None, None
