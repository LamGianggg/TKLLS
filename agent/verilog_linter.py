"""
Module: verilog_linter.py
Mô tả: Bộ phân tích tĩnh AST và quy chuẩn phần cứng vi mạch (Hardware Linter):
- Chốt ẩn (Inferred Latches): case thiếu default, if thiếu else trong khối tổ hợp
- Chân lơ lửng (Dangling Pins): input cô lập (như lỗi button_debouncer), output không được gán
- Race condition & vi phạm quy chuẩn gán tuần tự/tổ hợp:
    + Dùng blocking '=' trong khối tuần tự @(posedge/negedge clk) -> dễ gây race condition giữa FF
    + Dùng non-blocking '<=' trong khối tổ hợp @(*) -> lệch hành vi mô phỏng & tổng hợp
Vai trò trong luồng Spec2RTL Fig. 3:
  Đóng vai trò "Gatekeeper tĩnh" ở Pha 2.5 (trước khi chạy mô phỏng EDA tốn thời gian)
  và làm điều kiện kiểm chuẩn tổng hợp được (Synthesizability Gate) ở Pha 4.5 trước khi
  cho phép nạp ngược mã RTL vào Knowledge DB.
"""

import os
import re

# shortcut: regex-based AST parsing instead of full C++ Icarus/PyVerilog preprocessor, upgrade if multi-file hierarchical macro expansion is needed.

class VerilogLinter:
    """Bộ kiểm tra tĩnh AST và chuẩn hóa cú pháp Verilog RTL & Testbench."""

    @staticmethod
    def strip_comments(MaNguon):
        MaSach = re.sub(r"/\*.*?\*/", "", MaNguon, flags=re.S)
        MaSach = re.sub(r"//[^\n]*", "", MaSach)
        return MaSach

    @staticmethod
    def parse_module_ports(MaNguon):
        """Phân tích đầy đủ cổng module Verilog (hỗ trợ cả #(parameter ...), ANSI và Verilog-1995)."""
        MaSach = VerilogLinter.strip_comments(MaNguon)
        KhopMod = re.search(
            r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\s*(#\s*\([^;]*?\))?\s*\((.*?)\)\s*;",
            MaSach,
            flags=re.S,
        )
        if not KhopMod:
            return None, []

        TenModule = KhopMod.group(1)
        KhoiThamSo = KhopMod.group(2) or ""
        KhoiCong = KhopMod.group(3) or ""

        ThamSo = {}
        for p_decl in re.finditer(r"\b(?:parameter|localparam)\b(?:\s+(?:integer|signed|unsigned|\[\s*[^]]+\]))?\s*([^;)]+)", MaSach):
            for cap in p_decl.group(1).split(","):
                pm = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)\b", cap)
                if pm:
                    ThamSo[pm.group(1)] = int(pm.group(2))

        def tinh_do_rong(msb_s, lsb_s):
            if msb_s is None or lsb_s is None:
                return 1, None, None
            em, el = msb_s.strip(), lsb_s.strip()
            for k, v in ThamSo.items():
                em = re.sub(r"\b" + re.escape(k) + r"\b", str(v), em)
                el = re.sub(r"\b" + re.escape(k) + r"\b", str(v), el)
            try:
                if re.fullmatch(r"[0-9+\-*/ ()]+", em) and re.fullmatch(r"[0-9+\-*/ ()]+", el):
                    v_msb, v_lsb = int(eval(em)), int(eval(el))
                    return max(1, abs(v_msb - v_lsb) + 1), str(v_msb), str(v_lsb)
            except Exception:
                pass
            return 8, msb_s.strip(), lsb_s.strip()

        DanhSachCong = []
        TuKhoaCam = {"input", "output", "inout", "wire", "reg", "logic", "signed", "unsigned", "module", "endmodule"}

        if re.search(r"\b(?:input|output|inout)\b", KhoiCong):
            HuongHienTai = "input"
            DoRongHienTai, MsbHienTai, LsbHienTai = 1, None, None
            for Phan in KhoiCong.split(","):
                Phan = Phan.strip()
                if not Phan:
                    continue
                KhopHuong = re.match(r"^(input|output|inout)\b(.*)$", Phan, flags=re.S)
                if KhopHuong:
                    HuongHienTai = KhopHuong.group(1)
                    ConLai = re.sub(r"\b(?:wire|reg|logic|signed|unsigned)\b", " ", KhopHuong.group(2))
                    KhopRong = re.search(r"\[\s*([^:\]]+)\s*:\s*([^\]]+)\s*\]", ConLai)
                    if KhopRong:
                        DoRongHienTai, MsbHienTai, LsbHienTai = tinh_do_rong(KhopRong.group(1), KhopRong.group(2))
                    else:
                        DoRongHienTai, MsbHienTai, LsbHienTai = 1, None, None
                    KhopTen = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:=.*)?$", ConLai.strip())
                else:
                    ConLai = re.sub(r"\b(?:wire|reg|logic|signed|unsigned)\b", " ", Phan)
                    KhopRongMoi = re.search(r"\[\s*([^:\]]+)\s*:\s*([^\]]+)\s*\]", ConLai)
                    if KhopRongMoi:
                        DoRongHienTai, MsbHienTai, LsbHienTai = tinh_do_rong(KhopRongMoi.group(1), KhopRongMoi.group(2))
                    KhopTen = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:=.*)?$", ConLai.strip())

                if KhopTen and KhopTen.group(1).lower() not in TuKhoaCam:
                    TenCong = KhopTen.group(1)
                    DanhSachCong.append({
                        "name": TenCong,
                        "direction": HuongHienTai,
                        "width": DoRongHienTai,
                        "msb": MsbHienTai,
                        "lsb": LsbHienTai,
                        "is_bus": DoRongHienTai > 1,
                        "has_param": bool(KhoiThamSo),
                    })
        else:
            ThanModule = MaSach[KhopMod.end():]
            for KhaiBao in re.finditer(
                r"\b(input|output|inout)\b\s*(?:wire|reg|logic|signed|unsigned|\s)*(\[\s*[^:\]]+\s*:\s*[^\]]+\s*\])?\s*([^;]+);",
                ThanModule,
            ):
                Huong, ChuoiRong, ChuoiTen = KhaiBao.group(1), KhaiBao.group(2), KhaiBao.group(3)
                if ChuoiRong:
                    kr = re.search(r"\[\s*([^:\]]+)\s*:\s*([^\]]+)\s*\]", ChuoiRong)
                    DoRong, Msb, Lsb = tinh_do_rong(kr.group(1), kr.group(2))
                else:
                    DoRong, Msb, Lsb = 1, None, None
                for MucTen in ChuoiTen.split(","):
                    kt = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)", MucTen)
                    if kt and kt.group(1).lower() not in TuKhoaCam:
                        DanhSachCong.append({
                            "name": kt.group(1),
                            "direction": Huong,
                            "width": DoRong,
                            "msb": Msb,
                            "lsb": Lsb,
                            "is_bus": DoRong > 1,
                            "has_param": bool(KhoiThamSo),
                        })

        return TenModule, DanhSachCong

    @staticmethod
    def sanitize_verilog_code(MaNguon, normalize_sv=False):
        """Dọn dẹp các lỗi cú pháp phổ biến trong mã Verilog (và chuẩn hóa SV sang Verilog-2001 khi cần)."""
        def SuaKyTuPhanTram(Khop):
            NoiDung = Khop.group(0)
            NoiDung = re.sub(r"%!", r" PERCENT!", NoiDung)
            NoiDung = re.sub(r"100%(?!%|[0-9a-zA-Z])", r"100 PERCENT", NoiDung)
            return NoiDung

        MaNguon = re.sub(r"\$display\s*\([^;]+;", SuaKyTuPhanTram, MaNguon)
        MaNguon = re.sub(r",\s*\)", r"\n)", MaNguon)

        # Tự vá lỗi kinh điển của LLM trong 'function ... endfunction':
        # 1) Mở 'begin' nhưng quên đóng 'end'; 2) Nhiều câu lệnh trong thân hàm nhưng thiếu 'begin ... end' (Verilog-2001)
        def _chuan_hoa_khoi_function(KhopFn):
            KhoiFn = KhopFn.group(0)
            SachFn = VerilogLinter.strip_comments(KhoiFn)
            SoBegin = len(re.findall(r"\bbegin\b", SachFn))
            SoEnd = len(re.findall(r"\bend\b", SachFn))
            if SoBegin == SoEnd + 1:
                return re.sub(r"\bendfunction\b", "end\nendfunction", KhoiFn, count=1)
            if SoBegin == SoEnd:
                Dong = KhoiFn.splitlines()
                ViTriThan = None
                for idx_d, d in enumerate(Dong[1:], start=1):
                    s = VerilogLinter.strip_comments(d).strip()
                    if not s:
                        continue
                    if re.match(r"^(?:input|reg|integer|parameter|localparam|time|real)\b", s):
                        continue
                    ViTriThan = idx_d
                    break
                if ViTriThan is not None and ViTriThan < len(Dong) - 1:
                    DongThanDau = VerilogLinter.strip_comments(Dong[ViTriThan]).strip()
                    PhanThan = "\n".join(Dong[ViTriThan:-1])
                    SachThan = VerilogLinter.strip_comments(PhanThan)
                    NhieuCauLenh = (SachThan.count(";") >= 2) or bool(re.search(r"\b(?:for|if|case)\b", SachThan))
                    if not DongThanDau.startswith("begin") and NhieuCauLenh:
                        Moi = Dong[:ViTriThan] + ["  begin"] + Dong[ViTriThan:-1] + ["  end", Dong[-1]]
                        return "\n".join(Moi)
            return KhoiFn

        MaNguon = re.sub(r"\bfunction\b.*?\bendfunction\b", _chuan_hoa_khoi_function, MaNguon, flags=re.S)

        if normalize_sv:
            MaNguon = re.sub(r"\balways_comb\b", "always @(*)", MaNguon)
            MaNguon = re.sub(r"\balways_ff\s*@", "always @", MaNguon)
            MaNguon = re.sub(r"\binput\s+logic\b", "input wire", MaNguon)

            # Transpile SystemVerilog `typedef enum ... {S0, S1, ...} state_t;` into Verilog-2001 `localparam` + `reg [W-1:0]`
            EnumTypes: dict[str, int] = {}
            def _thay_typedef_enum(m_en: re.Match) -> str:
                raw_items = [it.strip() for it in m_en.group(1).split(",") if it.strip()]
                t_name = m_en.group(2)
                parsed = []
                next_val = 0
                for it in raw_items:
                    if "=" in it:
                        k_part, v_part = it.split("=", 1)
                        k_id = k_part.strip()
                        m_num = re.search(r"(\d+)$", v_part.strip())
                        cur_v = int(m_num.group(1)) if m_num else next_val
                    else:
                        k_id, cur_v = it, next_val
                    parsed.append((k_id, cur_v))
                    next_val = cur_v + 1
                max_v = max((v for _, v in parsed), default=0)
                w_bits = max(1, max_v.bit_length())
                EnumTypes[t_name] = w_bits
                lp_body = ", ".join(f"{k_id} = {w_bits}'d{v}" for k_id, v in parsed)
                return f"localparam [{w_bits - 1}:0] {lp_body};"

            MaNguon = re.sub(
                r"\btypedef\s+enum\s*(?:(?:logic|reg|bit)\s*(?:\[[^\]]*\])?\s*)?\{([^}]+)\}\s*([A-Za-z_][A-Za-z0-9_]*)\s*;",
                _thay_typedef_enum,
                MaNguon,
                flags=re.S,
            )
            for t_name, w_bits in EnumTypes.items():
                vec = f"[{w_bits - 1}:0] " if w_bits > 1 else ""
                MaNguon = re.sub(r"\b" + re.escape(t_name) + r"\s+([^;]+);", rf"reg {vec}\1;", MaNguon)

            # Chuẩn hóa 'for (integer i = ...)' / 'for (int i = ...)' về chuẩn Verilog-2001 cho Quartus II 13.0sp1 (Error 10839)
            BienVongLap = []
            for m_for in re.finditer(r"\bfor\s*\(\s*(?:integer|int)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=", MaNguon):
                if m_for.group(1) not in BienVongLap:
                    BienVongLap.append(m_for.group(1))
            if BienVongLap:
                MaNguon = re.sub(r"\bfor\s*\(\s*(?:integer|int)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=", r"for (\1 =", MaNguon)
                MaSachTam = VerilogLinter.strip_comments(MaNguon)
                CanKhaiBao = [
                    v for v in BienVongLap
                    if not re.search(r"\binteger\s+[^;]*\b" + re.escape(v) + r"\b", MaSachTam)
                ]
                if CanKhaiBao:
                    DongInt = "integer " + ", ".join(CanKhaiBao) + ";\n"
                    if re.search(r"\balways\b", MaNguon):
                        MaNguon = re.sub(r"\balways\b", DongInt + "always", MaNguon, count=1)
                    else:
                        MaNguon = re.sub(r"\bendmodule\b", DongInt + "endmodule", MaNguon, count=1)

            # Reconcile `logic` AND `output reg` vs `output wire` against procedural (`always`) vs continuous (`assign`) drivers
            MaSach = VerilogLinter.strip_comments(MaNguon)
            GanTrongAlways = set()
            for blk in re.finditer(r"\balways\s*@[^;]+?\bbegin\b(.*?)\bend\b", MaSach, flags=re.S):
                for m_lhs in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\s*(?:<=|=)(?!=)", blk.group(1)):
                    GanTrongAlways.add(m_lhs.group(1))
            for blk1 in re.finditer(r"\balways\s*@\s*\([^)]*\)\s*(?!begin\b)([^;]+;)", MaSach, flags=re.S):
                for m_lhs in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\s*(?:<=|=)(?!=)", blk1.group(1)):
                    GanTrongAlways.add(m_lhs.group(1))
            GanBangAssign = set(
                m_as.group(1)
                for m_as in re.finditer(r"\bassign\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\s*=", MaSach)
            )

            def _thay_out_kind(m):
                old_k, vec_s, ten = m.group(1), m.group(2) or "", m.group(3)
                if ten in GanBangAssign and ten not in GanTrongAlways:
                    kieu = "wire"
                elif ten in GanTrongAlways and ten not in GanBangAssign:
                    kieu = "reg"
                else:
                    kieu = ("reg" if ten in GanTrongAlways else "wire") if old_k == "logic" else old_k
                return f"output {kieu} {vec_s}{ten}"

            MaNguon = re.sub(
                r"\boutput\s+(logic|reg|wire)\s+((?:signed\s*)?(?:\[[^\]]+\]\s*)?)([A-Za-z_][A-Za-z0-9_]*)\b",
                _thay_out_kind,
                MaNguon,
            )
            MaNguon = re.sub(
                r"(?<![A-Za-z0-9_])logic\s+((?:signed\s*)?(?:\[[^\]]+\]\s*)?)([A-Za-z_][A-Za-z0-9_]*)\b",
                lambda m: f"{'reg' if m.group(2) in GanTrongAlways else 'wire'} {m.group(1) or ''}{m.group(2)}",
                MaNguon,
            )

        return MaNguon

    @staticmethod
    def sanitize_file(DuongDanFile):
        """Đọc file Verilog, chuẩn hóa cú pháp và chỉ ghi đè lại đĩa nếu nội dung có thay đổi."""
        if not os.path.exists(DuongDanFile):
            return False, "File không tồn tại"

        with open(DuongDanFile, "r", encoding="utf-8", errors="replace") as TepTin:
            NoiDungGoc = TepTin.read()

        NoiDungSach = VerilogLinter.sanitize_verilog_code(NoiDungGoc)
        if NoiDungSach != NoiDungGoc:
            with open(DuongDanFile, "w", encoding="utf-8") as TepTin:
                TepTin.write(NoiDungSach)
            return True, "Đã chuẩn hóa cú pháp"
        return False, "Chuẩn cú pháp"

    @staticmethod
    def strip_comments_and_strings(code):
        """
        Tiền xử lý mã nguồn trước khi phân tích AST bằng regex:
        1) Bóc tách mã bên trong block markdown ```verilog ... ``` (nếu còn sót từ output AI).
        2) Xóa chú thích // và /* ... */.
        3) Thay chuỗi "..." bằng "" để tránh nhận diện nhầm từ khóa (if/case/module...) nằm trong chuỗi $display.
        """
        # Trích xuất mã Verilog nếu được bao bọc trong block markdown
        m_code = re.search(r'```(?:verilog)?\s*([\s\S]*?)```', code)
        if m_code:
            code = m_code.group(1)
        code = re.sub(r"//.*$", "", code, flags=re.MULTILINE)
        code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
        return code

    @staticmethod
    def extract_module_info(module_str):
        """
        Trích xuất tên module, danh sách cổng input, output và thân logic (hỗ trợ cả 2 chuẩn Verilog):
        - Chuẩn ANSI (Verilog-2001): khai báo hướng nằm ngay trong danh sách ngoặc `module foo(input a, b, output reg y);`.
        - Chuẩn Legacy (Verilog-1995): danh sách tên cổng trong ngoặc, còn `input`/`output` khai báo riêng trong thân module.
        """
        m = re.search(r'\bmodule\s+([A-Za-z0-9_]+)\s*(?:#\s*\([\s\S]*?\))?\s*\(([\s\S]*?)\);([\s\S]*?)\bendmodule\b', module_str)
        if not m:
            return None, [], [], ""
        mod_name = m.group(1)
        header = m.group(2)
        body = m.group(3)

        inputs, outputs = [], []
        if re.search(r'\b(input|output|inout)\b', header):
            # Cổng kiểu ANSI: lưu hướng cur_dir để không bị sót các cổng viết chung dòng phân tách bởi dấu phẩy (vd: input wire a, b)
            cur_dir = "input"
            for port_decl in header.split(','):
                port_decl = port_decl.strip()
                if not port_decl:
                    continue
                if re.search(r'\binput\b', port_decl):
                    cur_dir = "input"
                elif re.search(r'\boutput\b', port_decl):
                    cur_dir = "output"
                elif re.search(r'\binout\b', port_decl):
                    cur_dir = "inout"

                # Lấy định danh cuối cùng trong cụm khai báo (bỏ qua độ rộng bit [N:0] và kiểu wire/reg)
                m_name = re.search(r'([A-Za-z0-9_]+)\s*$', port_decl)
                if m_name:
                    name = m_name.group(1).strip()
                    if name.lower() not in {"input", "output", "inout", "wire", "reg", "logic", "signed"}:
                        if cur_dir == "input":
                            inputs.append(name)
                        elif cur_dir in ["output", "inout"]:
                            outputs.append(name)
        else:
            # Cổng kiểu Legacy Verilog-1995: hướng cổng được khai báo bên trong thân module
            for m_in in re.finditer(r'\binput\b\s*(?:wire|reg)?\s*(?:signed)?\s*(?:\[[^\]]+\])?\s*([^;]+);', body):
                for name in m_in.group(1).split(','):
                    name = name.strip()
                    if name: inputs.append(name)
            for m_out in re.finditer(r'\b(?:output|inout)\b\s*(?:wire|reg)?\s*(?:signed)?\s*(?:\[[^\]]+\])?\s*([^;]+);', body):
                for name in m_out.group(1).split(','):
                    name = name.strip()
                    if name: outputs.append(name)

        return mod_name, inputs, outputs, body

    @staticmethod
    def check_dangling_pins(clean_code):
        """
        [Bẫy AST #1: Chân lơ lửng - Dangling Pins]
        Phát hiện các cổng bị ngắt kết nối khỏi mạch thực tế:
        - DANGLING_INPUT: cổng input có khai báo nhưng không hề được đọc trong thân logic (bị cô lập).
        - UNASSIGNED_OUTPUT: cổng output/inout không hề được lái bởi `assign`, phép gán `=`/`<=`,
          hoặc nối vào cổng của một module con `.sub_port(pin)`.
        """
        dangling = []
        # Tìm từng module trong file (hỗ trợ file có nhiều module)
        modules = re.finditer(r'\bmodule\s+([A-Za-z0-9_]+)[\s\S]*?\bendmodule\b', clean_code)
        for mod in modules:
            mod_str = mod.group(0)
            mod_name, inputs, outputs, body = VerilogLinter.extract_module_info(mod_str)
            if not mod_name:
                continue

            # Xóa các câu lệnh khai báo biến (input/output/wire/reg) khỏi thân để tránh regex tự khớp nhầm vào chính dòng khai báo
            body_logic = re.sub(r'\b(?:input|output|inout|wire|reg)\s+[^;]+;', '', body)

            # Kiểm tra từng chân vào: nếu không xuất hiện ở bất kỳ biểu thức nào -> cô lập (dangling)
            for pin in inputs:
                escaped_pin = re.escape(pin)
                if not re.search(r'\b' + escaped_pin + r'\b', body_logic):
                    dangling.append(f"DANGLING_INPUT: Cổng vào '{pin}' ở module '{mod_name}' không được kết nối tới logic nào")

            # Kiểm tra từng chân ra: phải có ít nhất một điểm lái (assign / procedural assignment / port map)
            for pin in outputs:
                escaped_pin = re.escape(pin)
                is_assigned = (
                    re.search(r'\bassign\s+[^;=]*\b' + escaped_pin + r'\b[^;]*=', body_logic) or
                    re.search(r'\b' + escaped_pin + r'(?:\s*\[[^\]]+\])*\s*(?:<=|=(?!=))[^;]+;', body_logic) or
                    re.search(r'\.\w+\s*\([^)]*\b' + escaped_pin + r'\b', body_logic)
                )
                if not is_assigned:
                    dangling.append(f"UNASSIGNED_OUTPUT: Cổng ra '{pin}' ở module '{mod_name}' không được gán giá trị")

        return dangling

    @staticmethod
    def check_inferred_latches_and_races(clean_code):
        """
        [Bẫy AST #2 & #3: Chốt ẩn (Inferred Latches) & Sai quy chuẩn gán Blocking/Non-blocking]
        1. Khối tuần tự @(posedge/negedge):
           - Bẫy BLOCKING_IN_SEQUENTIAL: dùng '=' thay vì '<=' dễ gây race condition giữa các tầng FF.
           - (Bỏ qua biểu thức trong vòng lặp `for(...)` vì biến đếm vòng lặp dùng '=' là hợp lệ).
        2. Khối tổ hợp @(*)/@*:
           - Bẫy NONBLOCKING_IN_COMBINATIONAL: dùng '<=' trong mạch tổ hợp dễ gây sai lệch giữa sim & synthesis.
           - Bẫy INFERRED_LATCH (case): khối `case` thiếu nhánh `default:` -> Quartus tự suy diễn chốt nhớ giữ trạng thái cũ.
           - Bẫy INFERRED_LATCH (if): khối `if` không có `else` đi kèm VÀ tín hiệu được gán bên trong chưa từng
             được gán giá trị mặc định ở phía trên khối `if` (`prior_code`).
        """
        latches = []
        races = []

        # 1. Khối tuần tự @(posedge / negedge) -> bắt buộc dùng non-blocking '<='
        seq_blocks = re.finditer(r'\balways\s*@\s*\(([^)]*(?:posedge|negedge)[^)]*)\)([\s\S]*?)(?=\balways\b|\bendmodule\b|$)', clean_code)
        for sb in seq_blocks:
            sens, body = sb.group(1).strip(), sb.group(2)
            # Loại bỏ header vòng lặp for(...) và assign (nếu có) trước khi quét phép gán '='
            body_no_for = re.sub(r'\bfor\s*\([^;]+;[^;]+;[^)]+\)', '', body)
            body_no_assign = re.sub(r'\bassign\s+[^;]+;', '', body_no_for)
            blocking_assigns = re.finditer(r'\b([A-Za-z0-9_]+(?:\s*\[[^\]]+\])*)\s*=(?!=)\s*([^;]+);', body_no_assign)
            for ba in blocking_assigns:
                var = ba.group(1).strip()
                races.append(f"BLOCKING_IN_SEQUENTIAL: Gán '=' cho '{var}' trong khối tuần tự @({sens}) - Nguy cơ Race Condition")

        # 2. Khối tổ hợp @(*) hoặc @* (không chứa posedge/negedge) -> bắt buộc dùng blocking '=' và phủ kín mọi nhánh
        comb_blocks = re.finditer(r'\balways\s*@\s*(?:\((?![^)]*posedge)(?![^)]*negedge)[^)]*\)|\*)\s*([\s\S]*?)(?=\balways\b|\bendmodule\b|$)', clean_code)
        for cb in comb_blocks:
            body = cb.group(1)
            # Kiểm tra gán <= trong khối tổ hợp
            nb_assigns = re.finditer(r'\b([A-Za-z0-9_]+(?:\s*\[[^\]]+\])*)\s*<=\s*([^;]+);', body)
            for nba in nb_assigns:
                var = nba.group(1).strip()
                races.append(f"NONBLOCKING_IN_COMBINATIONAL: Gán '<=' cho '{var}' trong khối tổ hợp - Nên dùng '='")

            # Kiểm tra case thiếu default (gây Inferred Latch cho mọi biến gán trong case)
            cases = re.finditer(r'\bcase\s*\((.*?)\)([\s\S]*?)\bendcase\b', body)
            for c in cases:
                if not re.search(r'\bdefault\s*:', c.group(2)):
                    latches.append(f"INFERRED_LATCH: Khối case({c.group(1).strip()}) thiếu nhánh 'default:'")

            # Kiểm tra if thiếu else mà không có giá trị gán mặc định trước đó trong cùng khối always @(*)
            if_matches = re.finditer(r'\bif\s*\((.*?)\)([\s\S]*?)(?=\belse\b|\bend\b|\bendcase\b|\balways\b|$)', body)
            for im in if_matches:
                after_if = body[im.end():]
                has_else = bool(re.match(r'^\s*(?:end\s*)*\s*else\b', after_if))
                if not has_else:
                    assigned_vars = re.findall(r'\b([A-Za-z0-9_]+)\s*(?:\[[^\]]+\])*\s*=(?!=)', im.group(2))
                    prior_code = body[:im.start()]
                    for v in set(assigned_vars):
                        # Nếu biến chưa được gán mặc định ở prior_code trước lệnh if -> chắc chắn sinh latch khi điều kiện sai
                        if not re.search(r'\b' + re.escape(v) + r'\b\s*(?:\[[^\]]+\])*\s*=(?!=)', prior_code):
                            latches.append(f"INFERRED_LATCH: Tín hiệu '{v}' trong 'if' thiếu nhánh 'else' và không có gán mặc định")

        return latches, races

    @staticmethod
    def lint_check(MaNguon, contract=None):
        """
        Kiểm tra toàn diện cú pháp và quy chuẩn phần cứng AST qua 3 tầng:
          Tầng 1: Đếm cân bằng cặp từ khóa khối (begin/end, case/endcase, module/endmodule).
          Tầng 2: Phát hiện format '%!' gây lỗi biên dịch trong $display.
          Tầng 3: Kiểm tra Dangling Pins, Inferred Latches và Blocking/Non-blocking Race Conditions.
        Điều kiện PASS: `valid == True` khi tổng số lỗi `all_issues` bằng 0.
        """
        clean = VerilogLinter.strip_comments_and_strings(MaNguon)
        syntax_issues = []

        # 1. Kiểm tra cặp từ khóa cân bằng (phát hiện sớm trường hợp AI cắt cụt code hoặc thiếu end/endmodule)
        for open_kw, close_kw, name in [('begin', 'end', 'begin/end'), ('case|casex|casez', 'endcase', 'case/endcase'), ('module', 'endmodule', 'module/endmodule')]:
            open_count = len(re.findall(r'\b(?:' + open_kw + r')\b', clean))
            close_count = len(re.findall(r'\b(?:' + close_kw + r')\b', clean))
            if open_count != close_count:
                syntax_issues.append(f"Lệch số lượng khối {name}: {open_count} '{open_kw}' so với {close_count} '{close_kw}'")

        # 2. Kiểm tra format $display
        if re.search(r'\$display\s*\([^"]*"[^"]*%![^"]*"', MaNguon):
            syntax_issues.append("Phát hiện format '%!' không hợp lệ trong lệnh $display")

        # 3. Kiểm tra quy chuẩn phần cứng AST (chân lơ lửng, chốt ẩn, race condition)
        dangling_pins = VerilogLinter.check_dangling_pins(clean)
        latches, races = VerilogLinter.check_inferred_latches_and_races(clean)

        # --- Kiểm tra bổ sung port từ branch 14b-vllm-camunda (warnings, không đổi `valid`) ---
        CanhBao = []
        DanhSachLoi = []
        MaSach = clean
        # 3. Kiểm tra cú pháp SystemVerilog không tương thích Quartus II 13.0sp1
        if re.search(r"\b(?:always_ff|always_comb|always_latch|logic|typedef|enum)\b", MaSach):
            CanhBao.append("SystemVerilog keywords detected (logic/always_ff/always_comb/enum); Quartus II 13.0sp1 requires strict Verilog-2001.")

        # 3.5. Phát hiện so sánh tràn độ rộng vô nghĩa (VD: biến 8-bit y so sánh y > 255 hoặc y >= 256)
        _, DanhSachCong = VerilogLinter.parse_module_ports(MaNguon)
        BangRong = {c["name"]: c["width"] for c in DanhSachCong if 1 <= c["width"] <= 32}
        for reg_decl in re.finditer(r"\b(?:reg|wire)\b(?!\s+signed)\s*\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*([^;]+);", MaSach):
            w_decl = abs(int(reg_decl.group(1)) - int(reg_decl.group(2))) + 1
            if 1 <= w_decl <= 32:
                for phan_ten in reg_decl.group(3).split(","):
                    mt = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)", phan_ten)
                    if mt:
                        BangRong[mt.group(1)] = w_decl
        for ten_bien, w_b in BangRong.items():
            max_val = (1 << w_b) - 1
            for cmp_m in re.finditer(r"\b" + re.escape(ten_bien) + r"\s*(>|>=)\s*(\d+)\b", MaSach):
                op_c, lim_v = cmp_m.group(1), int(cmp_m.group(2))
                if (op_c == ">" and lim_v >= max_val) or (op_c == ">=" and lim_v > max_val):
                    CanhBao.append(
                        f"Impossible unsigned comparison '{ten_bien} {op_c} {lim_v}' on {w_b}-bit signal (max is {max_val}); "
                        f"use a ({w_b + 1})-bit wire for addition overflow detection."
                    )

        # 3.6. Phát hiện cổng input treo / không được đọc trong thân module
        KhopDauMod = re.search(r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\([^;]*?\))?\s*\(.*?\)\s*;", MaSach, flags=re.S)
        if KhopDauMod and DanhSachCong:
            ThanSauHeader = MaSach[KhopDauMod.end():]
            BoQuaUnused = set((contract or {}).get("unused_inputs") or [])
            for c in DanhSachCong:
                if c["direction"] == "input" and c["name"] not in BoQuaUnused:
                    if not re.search(r"\b" + re.escape(c["name"]) + r"\b", ThanSauHeader):
                        CanhBao.append(f"Unused/dangling input port '{c['name']}' is never read in module body.")

        # 3.7. Phát hiện đa nguồn lái (nhiều khối always cùng gán một tín hiệu -> Quartus Error 10028)
        AlwaysBodies = []
        for m_alw in re.finditer(r"\balways\s*@\s*\([^()]*\)", MaSach):
            pos = m_alw.end()
            while pos < len(MaSach) and MaSach[pos].isspace():
                pos += 1
            if MaSach.startswith("begin", pos) and (pos + 5 >= len(MaSach) or not (MaSach[pos + 5].isalnum() or MaSach[pos + 5] == "_")):
                depth = 0
                cur = pos
                end_pos = len(MaSach)
                for tok_m in re.finditer(r"\b(begin|end)\b", MaSach[pos:]):
                    depth += 1 if tok_m.group(1) == "begin" else -1
                    if depth == 0:
                        end_pos = pos + tok_m.end()
                        break
                AlwaysBodies.append(MaSach[pos:end_pos])
            else:
                semi = MaSach.find(";", pos)
                if semi != -1:
                    AlwaysBodies.append(MaSach[pos : semi + 1])

        DriverCount: dict[str, int] = {}
        LoopVars = set(re.findall(r"\binteger\s+([A-Za-z_][A-Za-z0-9_]*)", MaSach))
        for body in AlwaysBodies:
            body_nofor = re.sub(r"\bfor\s*\([^)]*\)", "", body)
            targets = {
                m_lhs.group(1)
                for m_lhs in re.finditer(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\s*(?:<=|(?<![<>!=])=(?!=))", body_nofor)
                if m_lhs.group(1) not in LoopVars and m_lhs.group(1) not in {"parameter", "localparam", "integer", "reg", "wire"}
            }
            for sig_t in targets:
                DriverCount[sig_t] = DriverCount.get(sig_t, 0) + 1
        for sig_t, cnt_d in DriverCount.items():
            if cnt_d >= 2:
                DanhSachLoi.append(
                    f"Multiple always blocks ({cnt_d}) drive the same signal '{sig_t}' (Quartus Error 10028). "
                    f"Consolidate all assignments to '{sig_t}' into a single always block."
                )

        # 3.8. Phát hiện trùng mã trạng thái FSM trong cùng khai báo parameter/localparam (VD: WAITING_3 = 2'b11, UNLOCKED = 2'b11)
        def _parse_v_const(val_s: str) -> int | None:
            vs = val_s.strip().replace("_", "")
            mb = re.fullmatch(r"(?:\d+)?'[bB]([01]+)", vs)
            if mb:
                return int(mb.group(1), 2)
            md = re.fullmatch(r"(?:\d+)?'[dD](\d+)", vs)
            if md:
                return int(md.group(1), 10)
            mh = re.fullmatch(r"(?:\d+)?'[hH]([0-9a-fA-F]+)", vs)
            if mh:
                return int(mh.group(1), 16)
            if vs.isdigit():
                return int(vs, 10)
            return None

        for p_decl in re.finditer(r"\b(?:localparam|parameter)\b(?:\s+\[[^\]]+\])?\s+([^;]+);", MaSach):
            items_p = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^,;]+)", p_decl.group(1))
            if len(items_p) >= 3:
                seen_codes: dict[int, str] = {}
                for nm_p, val_p in items_p:
                    iv = _parse_v_const(val_p)
                    if iv is not None:
                        if iv in seen_codes:
                            DanhSachLoi.append(
                                f"Duplicate FSM state encoding value {iv} shared by '{seen_codes[iv]}' and '{nm_p}'! "
                                f"Widen state register and assign unique state values."
                            )
                        else:
                            seen_codes[iv] = nm_p

        # 3.9. Phát hiện hằng nhị phân tràn độ rộng bit (VD: 2'b100 bị cắt cụt về 2'b00!)
        for mb_ov in re.finditer(r"\b(\d+)'[bB]([01_]+)\b", MaSach):
            bw = int(mb_ov.group(1))
            raw_b = mb_ov.group(2).replace("_", "")
            if bw >= 1 and int(raw_b, 2) >= (1 << bw):
                DanhSachLoi.append(
                    f"Sized binary literal {bw}'b{raw_b} overflows {bw}-bit width and truncates! "
                    f"Widen the register and literal to at least {int(raw_b, 2).bit_length()} bits."
                )
        # 4. Kiểm tra khớp kiểu reset với Contract (nếu có)
        if isinstance(contract, dict):
            SyncRst = contract.get("synchronous_reset")
            AsyncRst = contract.get("asynchronous_reset")
            if SyncRst:
                for s in re.findall(r"always\s*@\s*\(([^()]*)\)", MaSach):
                    if re.search(r"\b(?:posedge|negedge)\s+" + re.escape(SyncRst) + r"\b", s):
                        DanhSachLoi.append(
                            f"Reset '{SyncRst}' must be synchronous, not in sensitivity list 'always @({s})'."
                        )
            if isinstance(AsyncRst, dict) and AsyncRst.get("name"):
                TenAsync = AsyncRst["name"]
                CanhAsync = AsyncRst.get("edge", "posedge")
                CoNhayAsync = any(
                    re.search(r"\b" + re.escape(CanhAsync) + r"\s+" + re.escape(TenAsync) + r"\b", s)
                    for s in re.findall(r"always\s*@\s*\(([^()]*)\)", MaSach)
                )
                if not CoNhayAsync:
                    DanhSachLoi.append(
                        f"Asynchronous reset '{TenAsync}' requires '{CanhAsync} {TenAsync}' in clocked sensitivity list."
                    )
        all_issues = syntax_issues + dangling_pins + latches + races + DanhSachLoi
        return {
            "valid": len(all_issues) == 0,
            "syntax_issues": syntax_issues,
            "dangling_pins": dangling_pins,
            "latches": latches,
            "race_conditions": races,
            "issues": all_issues,
            "warnings": CanhBao
        }

    @staticmethod
    def format_linter_report(lint_res, module_name="Module"):
        """Định dạng kết quả phân tích tĩnh thành bảng báo cáo trực quan trên console (PASS/WARNING)."""
        status = "PASS (100% SẠCH LATCH & DANGLING)" if lint_res["valid"] else "WARNING / DETECTED ISSUES"
        lines = [
            "+----------------------------------------------------------------------------+",
            "|           BÁO CÁO PHÂN TÍCH TĨNH PHẦN CỨNG & AST (HARDWARE LINTER)         |",
            "+----------------------------------------------------------------------------+",
            f"| Tên thiết kế               : {module_name:<45} |",
            f"| Trạng thái kiểm tra        : {status:<45} |",
            f"| Chốt ẩn (Inferred Latches) : {str(len(lint_res.get('latches', []))) + ' lỗi':<45} |",
            f"| Chân lơ lửng (Dangling)    : {str(len(lint_res.get('dangling_pins', []))) + ' chân':<45} |",
            f"| Vi phạm gán / Race Cond    : {str(len(lint_res.get('race_conditions', []))) + ' điểm':<45} |",
            f"| Lỗi cấu trúc cú pháp       : {str(len(lint_res.get('syntax_issues', []))) + ' lỗi':<45} |",
            "+----------------------------------------------------------------------------+"
        ]
        if not lint_res["valid"]:
            lines.append("| CHI TIẾT CẢNH BÁO PHẦN CỨNG:")
            for issue in lint_res["issues"]:
                lines.append(f"|  * {issue[:72]}")
            lines.append("+----------------------------------------------------------------------------+")
        return "\n".join(lines)

    @staticmethod
    def lint_file(file_path):
        """Đọc file Verilog trên đĩa, chạy `lint_check`, in bảng báo cáo và trả về `(valid, result_dict)`."""
        if not os.path.exists(file_path):
            return False, {}
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            code = f.read()
        res = VerilogLinter.lint_check(code)
        report = VerilogLinter.format_linter_report(res, os.path.basename(file_path))
        print(report)
        return res["valid"], res

if __name__ == "__main__":
    # Kiểm thử nhanh quy trình sanitize + lint khi chạy trực tiếp module
    MauThu = '''module test; initial begin $display("100%!"); end endmodule'''
    KetQuaSach = VerilogLinter.sanitize_verilog_code(MauThu)
    print("Mã sau dọn dẹp:", KetQuaSach)
    res = VerilogLinter.lint_check(KetQuaSach)
    print(VerilogLinter.format_linter_report(res, "test"))
