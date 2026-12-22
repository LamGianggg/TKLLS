"""
Module: spec_analyzer.py
Mô tả: Bộ phân tích đặc tả yêu cầu phần cứng bằng ngôn ngữ tự nhiên (Tiếng Việt & Tiếng Anh).
Tự động trích xuất tên module, danh sách cổng vào/ra, độ rộng bus và phân loại vi kiến trúc.

Vai trò trong luồng Spec2RTL (Fig. 3):
  - Đứng ở giai đoạn tiền xử lý & phân tích đặc tả đầu vào (Specification Analysis).
  - Thực hiện Domain Guard (`check_unsupported_domain`) để chặn yêu cầu ngoài miền Digital RTL.
  - Phân tách nhánh 70% khối hạ tầng phổ thông và nhánh 30% kiến trúc SoC phức hợp (`is_30_percent_architecture`).
  - Trích xuất giao diện cổng I/O qua 3 tầng (`extract_ports`) phục vụ sinh RTL và Testbench.
"""

import os
import re
import unicodedata
import json

def remove_vietnamese_accents(VanBan):
    """
    Chuyển đổi tiếng Việt có dấu thành chuỗi ASCII không dấu, viết thường.

    Input:
        VanBan (str): Chuỗi đặc tả gốc (có thể chứa dấu tiếng Việt và chữ hoa).
    Output:
        str: Chuỗi không dấu viết thường dùng để so khớp từ khóa ổn định.
    """
    # Xử lý riêng chữ 'đ'/'Đ' vì chuẩn Unicode NFKD không tự tách thành 'd'
    VanBan = VanBan.replace('đ', 'd').replace('Đ', 'D')
    VanBan = unicodedata.normalize('NFKD', VanBan).encode('ascii', 'ignore').decode('ascii')
    return VanBan.lower()

def clean_identifier(VanBan):
    """
    Chuyển đổi chuỗi văn bản bất kỳ thành tên định danh (identifier) Verilog hợp lệ.

    Input:
        VanBan (str): Tên thô trích từ tiêu đề hoặc mô tả đặc tả.
    Output:
        str: Định danh chỉ gồm [a-zA-Z0-9_], không bắt đầu bằng chữ số.
    """
    ChuoiSach = remove_vietnamese_accents(VanBan)
    # Thay thế toàn bộ ký tự đặc biệt/khoảng trắng bằng dấu gạch dưới
    ChuoiSach = re.sub(r'[^a-zA-Z0-9_]+', '_', ChuoiSach).strip('_')
    # Loại bỏ các tiền tố mô tả thừa tiếng Việt để lấy phần tên cốt lõi của module
    for TienTo in ["thiet_ke_", "xay_dung_", "mo_ta_", "mach_", "he_thong_", "bo_"]:
        if ChuoiSach.startswith(TienTo) and len(ChuoiSach) > len(TienTo):
            ChuoiSach = ChuoiSach[len(TienTo):]
    if not ChuoiSach:
        ChuoiSach = "custom_module"
    # Định danh Verilog không được bắt đầu bằng chữ số
    if ChuoiSach[0].isdigit():
        ChuoiSach = "mod_" + ChuoiSach
    return ChuoiSach

class SpecAnalyzer:
    """Bộ phân tích đặc tả phần cứng trung tâm trong luồng Spec2RTL (Fig. 3)."""

    def __init__(self, DuongDanSpec):
        """
        Khởi tạo SpecAnalyzer từ đường dẫn file đặc tả hoặc chuỗi nội dung trực tiếp.

        Input:
            DuongDanSpec (str): Đường dẫn tới file đặc tả (.txt/.md) hoặc văn bản đặc tả thô.
        """
        DuongDanGiaiQuyet = DuongDanSpec
        # Nếu đường dẫn truyền vào chưa tồn tại trực tiếp, dò tìm ở các thư mục ứng viên (như specs/)
        if isinstance(DuongDanSpec, str) and not os.path.exists(DuongDanGiaiQuyet):
            ThuMucHienTai = os.path.dirname(os.path.abspath(__file__))
            ThuMucGoc = os.path.abspath(os.path.join(ThuMucHienTai, ".."))
            TenFile = os.path.basename(DuongDanSpec)
            CacUngVien = [
                DuongDanSpec,
                os.path.join(ThuMucHienTai, DuongDanSpec),
                os.path.join(ThuMucHienTai, "..", DuongDanSpec),
                os.path.join(ThuMucGoc, "specs", TenFile),
                os.path.join(os.getcwd(), DuongDanSpec),
                os.path.join(os.getcwd(), "specs", TenFile),
            ]
            for UngVien in CacUngVien:
                if os.path.exists(UngVien):
                    DuongDanGiaiQuyet = os.path.abspath(UngVien)
                    break

        self.spec_path = DuongDanGiaiQuyet
        if os.path.exists(DuongDanGiaiQuyet):
            # Đọc nội dung file và loại bỏ ký tự BOM (\ufeff) nếu file lưu theo UTF-8 with BOM
            with open(DuongDanGiaiQuyet, "r", encoding="utf-8-sig", errors="replace") as TepTin:
                self.content = TepTin.read().lstrip('\ufeff')
        else:
            # Trường hợp người dùng truyền thẳng chuỗi đặc tả thay vì đường dẫn file
            self.content = str(DuongDanSpec).lstrip('\ufeff')

    def extract_module_name(self):
        """
        Trích xuất hoặc suy luận tên module Verilog hợp lệ từ nội dung đặc tả.

        Output:
            str: Tên module Verilog (viết thường), fallback về 'custom_hw_module' nếu không suy ra được.
        """
        # Tập tên mục/từ khóa chung cần bỏ qua để tránh nhận nhầm làm tên module
        TuKhoaLoaiTru = {"name", "entity", "top", "inputs", "outputs", "input", "output", 
                          "dau_vao", "dau_ra", "io", "ports", "tin_hieu", "state", "step",
                          "1_dau_vao_inputs", "dau_vao_inputs", "2_dau_ra_outputs", "dau_ra_outputs",
                          "3_hoat_dong_logic", "hoat_dong_logic"}

        # 1. Tìm khai báo trực tiếp: "module <tên>" hoặc "Module: <tên>"
        KhopKhaiBao = re.search(r"(?:module|Module|Tên module|Module Name)\s*[:=]?\s*[`\*]?([A-Za-z0-9_]+)[`\*]?", self.content)
        if KhopKhaiBao and KhopKhaiBao.group(1).lower() not in TuKhoaLoaiTru:
            return KhopKhaiBao.group(1).lower()

        # 2. Tìm trong tiêu đề Markdown H1 / H2 (ưu tiên tên tiếng Anh đặt trong ngoặc đơn)
        KhopTieuDe = re.search(r"^#+\s+(.+)$", self.content, re.MULTILINE)
        if KhopTieuDe:
            DongTieuDe = KhopTieuDe.group(1).strip()
            KhopNgoac = re.search(r"\(([A-Za-z0-9_\s]{2,})\)", DongTieuDe)
            if KhopNgoac:
                UngVien = clean_identifier(KhopNgoac.group(1))
                if UngVien and len(UngVien) > 2 and UngVien not in TuKhoaLoaiTru:
                    return UngVien
            ChuoiTieuDe = DongTieuDe.split("–")[0].split("-")[0].strip()
            UngVien = clean_identifier(ChuoiTieuDe)
            if UngVien and len(UngVien) > 2 and UngVien != "custom_module" and UngVien not in TuKhoaLoaiTru:
                return UngVien

        # 3. Tìm tên tiếng Anh trong dấu ngoặc đơn ở toàn bộ văn bản
        for KhopNgoac in re.finditer(r"\(([A-Za-z0-9_]{2,})\)", self.content):
            UngVien = clean_identifier(KhopNgoac.group(1))
            if UngVien and len(UngVien) > 2 and UngVien not in TuKhoaLoaiTru:
                return UngVien

        # 4. Nếu tên file là dạng chung chung (a, b, spec), lấy từ câu đầu tiên; ngược lại dùng tên file
        if os.path.exists(self.spec_path):
            PhanTenFile = os.path.splitext(os.path.basename(self.spec_path))[0]
            TenFileSach = clean_identifier(PhanTenFile)
            if TenFileSach in ["a", "test", "temp", "spec", "demo", "input"]:
                DongCoChu = [Dong.strip() for Dong in self.content.splitlines() if Dong.strip()]
                if DongCoChu:
                    UngVien = clean_identifier(DongCoChu[0].split(".")[0].split(":")[0])
                    if UngVien and len(UngVien) > 2 and UngVien != "custom_module" and UngVien not in TuKhoaLoaiTru:
                        return UngVien
            if TenFileSach and TenFileSach not in TuKhoaLoaiTru:
                return TenFileSach

        return "custom_hw_module"

    def is_30_percent_architecture(self):
        """
        Phát hiện các hệ thống vi kiến trúc phức hợp (nhóm 30% SoC/AI Accelerator) vượt ngưỡng 1-shot prompt.

        Vai trò trong Spec2RTL (Fig. 3):
            Phân tách luồng xử lý giữa 70% khối phần cứng phổ thông (sinh trực tiếp qua RAG + LLM)
            với 30% hệ thống đa khối tích hợp (CPU + DMA + RAM + NPU/Systolic Array) cần kiến trúc phân cấp.

        Output:
            bool: True nếu đặc tả thuộc nhóm kiến trúc SoC/AI phức hợp, ngược lại False.
        """
        VanBanTho = (os.path.basename(self.spec_path) + " " + self.content)
        VanBan = remove_vietnamese_accents(VanBanTho)

        # Kiểm tra 1: Khớp trực tiếp cụm từ khóa đặc trưng của kiến trúc SoC AI / NPU / Multi-DMA
        if any(TuKhoa in VanBan for TuKhoa in [
            "top_soc", "top soc", "ai accelerator core", "ai_accelerator_core",
            "he thong ai accelerator", "bo xu ly ai da loi", "systolic array processor",
            "mang tam thu 2d", "mang tam thu npu", "multi-channel dma controller",
            "npu_core", "ai_core_top"
        ]):
            return True

        # Kiểm tra 2: Xuất hiện đồng thời 'soc' và các khối kiến trúc thành phần (DMA, CPU, datapath...)
        if "soc" in VanBan and any(TuKhoa in VanBan for TuKhoa in ["accelerator", "core", "datapath", "dma", "cpu", "he thong"]):
            return True

        # Kiểm tra 3: Tổ hợp dấu hiệu pipeline tăng tốc AI gồm DMA + ReLU + AI
        if ("dma" in VanBan and "relu" in VanBan and "ai" in VanBan):
            return True

        return False

    def check_unsupported_domain(self):
        """
        Domain Guard: Phát hiện và từ chối sớm các yêu cầu nằm ngoài phạm vi logic số có thể tổng hợp.

        Vai trò trong Spec2RTL (Fig. 3):
            Đóng vai trò cổng kiểm duyệt đầu vào (Guardrail) trước khi truy xuất RAG hay gọi LLM sinh Verilog,
            giúp tránh ảo giác (hallucination) trên mạch Analog, High-Speed PHY hoặc văn bản không liên quan.

        Output:
            tuple[bool, str | None, str | None]:
                (is_unsupported, category_code, reason)
                - (True, 'ANALOG_AMS' | 'HIGH_SPEED_PHY' | 'IRRELEVANT_INPUT', lý do) nếu bị chặn.
                - (False, None, None) nếu là yêu cầu logic số hợp lệ.
        """
        VanBanTho = (os.path.basename(self.spec_path) + " " + self.content)
        VanBan = remove_vietnamese_accents(VanBanTho)

        # Lớp bảo vệ 1: Chặn thiết kế mạch tương tự / tín hiệu hỗn hợp (Analog / Mixed-Signal)
        AnalogTuKhoa = [
            "op-amp", "opamp", "khuech dai thuat toan", "mach tuong tu", "analog",
            "bandgap", "analog pll", "khuech dai vi sai analog"
        ]
        for Tu in AnalogTuKhoa:
            if Tu in VanBan:
                return True, "ANALOG_AMS", (
                    "Yêu cầu thiết kế Mạch Tương Tự (Analog / Mixed-Signal). "
                    "Hệ thống Spec2RTL chuyên biệt cho Logic Số Đồng Bộ (Synthesizable Synchronous Digital Logic). "
                    "Mạch Analog đòi hỏi công cụ SPICE / Cadence Virtuoso và định cỡ Transistor (W/L), "
                    "không thể tổng hợp bằng trình tổng hợp FPGA/ASIC (Quartus II)."
                )

        # Lớp bảo vệ 2: Chặn các khối giao diện vật lý cao tần cần Hard Macro PDK từ Foundry
        PhyTuKhoa = ["pcie phy", "ddr phy", "ddr4 phy", "ddr5 phy", "serdes phy", "gigabit phy", "usb3 phy"]
        for Tu in PhyTuKhoa:
            if Tu in VanBan:
                return True, "HIGH_SPEED_PHY", (
                    "Yêu cầu thiết kế Khối Vật Lý Siêu Cao Tần (Gigahertz SerDes PHY). "
                    "Khối mạch này đòi hỏi thư viện Hard Macro PDK từ nhà máy đúc chip (Foundry: TSMC, Intel, GF), "
                    "không thể tổng hợp từ mã Soft RTL thuần túy."
                )

        # Lớp bảo vệ 3: Phát hiện nội dung không liên quan đến thiết kế phần cứng vi mạch (Out-of-Domain / Irrelevant Input)
        TuKhoaPhanCung = [
            "mach", "circuit", "module", "port", "cong", "chan", "pin", "input", "output", "inout",
            "wire", "reg", "clk", "clock", "rst", "reset", "fsm", "trang thai", "state", "bit",
            "logic", "dem", "counter", "alu", "nhan", "cong", "tru", "chia", "shift", "dich",
            "mux", "demux", "giai ma", "decoder", "ma hoa", "encoder", "thang may", "elevator",
            "giao thong", "traffic", "ban nuoc", "vending", "khoa", "lock", "uart", "spi", "i2c",
            "pwm", "ram", "rom", "dma", "soc", "npu", "fpga", "verilog", "hdl", "rtl", "7seg",
            "led", "sensor", "cam bien", "nhiet do", "bao chay", "bao dong", "step motor", "debounc",
            "chong rung", "so do", "datapath", "register", "flip flop"
        ]
        # Chỉ kết luận là đầu vào rác khi không có từ khóa phần cứng lẫn không trích xuất được cổng I/O nào
        if not any(Tu in VanBan for Tu in TuKhoaPhanCung) and not self.extract_ports():
            return True, "IRRELEVANT_INPUT", (
                "Văn bản đầu vào không chứa bất kỳ thông tin, tín hiệu I/O hoặc yêu cầu thiết kế logic vi mạch nào. "
                "Hệ thống Spec2RTL & Prompt2Silicon chuyên biệt cho thiết kế vi mạch kỹ thuật số (ví dụ: bộ đếm, FSM, ALU, UART, v.v.). "
                "Vui lòng cung cấp mô tả mạch phần cứng để tiếp tục."
            )

        return False, None, None

    def classify_system(self):
        """
        Phân loại đặc tả vào các nhóm kiến trúc phần cứng chuẩn hóa.

        Output:
            str: Mã phân loại (vd: 'ANALOG_AMS', 'SOC_AI', 'UART_TX', 'COUNTER', 'CUSTOM_LOGIC'...).
        """
        # Ưu tiên chạy Domain Guard trước khi phân nhóm kiến trúc
        is_unsup, cat_code, _ = self.check_unsupported_domain()
        if is_unsup:
            return cat_code

        VanBanTho = (os.path.basename(self.spec_path) + " " + self.content)
        VanBan = remove_vietnamese_accents(VanBanTho)

        # Kiểm tra nhóm 30% hệ thống phức hợp SoC / AI trước nhóm 70% đơn khối
        if self.is_30_percent_architecture():
            return "SOC_AI"
        # Phân loại các hệ thống FSM & điều khiển ứng dụng phổ biến
        if "vend" in VanBan or "ban nuoc" in VanBan:
            return "VENDING"
        if any(TuKhoa in VanBan for TuKhoa in ["thang may", "elevator", "lift_ctrl", "cabin_floor"]):
            return "ELEVATOR"
        if "traffic" in VanBan or "giao thong" in VanBan:
            return "TRAFFIC"

        if any(TuKhoa in VanBan for TuKhoa in ["debounc", "khu rung", "chong rung", "button_debouncer"]):
            return "DEBOUNCER"
        if any(TuKhoa in VanBan for TuKhoa in ["bao chay", "bao trom", "smart home", "nha thong minh", "smoke_gas", "motion_pir", "sprinkler"]):
            return "SMART_ALARM"
        if any(TuKhoa in VanBan for TuKhoa in ["khoa so", "khoa dien tu", "khoa ma", "password", "mat khau", "digital lock", "safe lock", "unlock", "ket sat"]):
            return "DIGITAL_LOCK"
        if any(TuKhoa in VanBan for TuKhoa in ["uart", "uart_tx", "truyen noi tiep", "serial tx", "tx_data", "tx_serial"]):
            return "UART_TX"
        if any(TuKhoa in VanBan for TuKhoa in ["dong co buoc", "stepper", "step motor", "motor buoc", "phase_out"]):
            return "STEPPER_MOTOR"
        if any(TuKhoa in VanBan for TuKhoa in ["may giat", "washing", "washing_machine", "giat tu dong"]):
            return "WASHING_MACHINE"
        if any(TuKhoa in VanBan for TuKhoa in ["nhiet do", "temperature", "temp_celsius", "max_temp_limit", "overtemp", "giam sat nhiet do"]):
            return "TEMPERATURE_MONITOR"
        if any(TuKhoa in VanBan for TuKhoa in ["giai ma", "decoder", "address decoder", "address_decoder", "giai ma dia chi", "bo giai ma", "mach giai ma"]):
            return "DECODER"
        if any(TuKhoa in VanBan for TuKhoa in ["bao chay", "bao trom", "smart home", "nha thong minh", "smoke_gas", "motion_pir"]):
            return "SMART_ALARM"
        if any(TuKhoa in VanBan for TuKhoa in ["pwm", "do rong xung", "duty cycle", "xung pwm"]):
            return "PWM"
        if any(TuKhoa in VanBan for TuKhoa in ["fifo", "queue", "hang doi", "buffer"]):
            return "FIFO"
        if any(TuKhoa in VanBan for TuKhoa in ["dual port ram", "dual-port ram", "dual_port_ram", "dp_ram", "simple_dp_ram", "bo nho ram", "bram", "sram"]):
            return "RAM"

        # Phân loại đa phép toán (Multi-Op / Composite Arithmetic) TRƯỚC khi kiểm tra từng phép đơn lẻ
        # Tránh trường hợp "vừa cộng vừa nhân" bị MULTIPLIER nuốt mất phép cộng
        PhepToan = set()
        if re.search(r"\b(?:multiplier|multiply|mul|mach\s+nhan|bo\s+nhan|phep\s+nhan|vua\s+nhan|va\s+nhan|nhan\s+\d+\s*bit|multi_)\b", VanBan):
            PhepToan.add("MUL")
        if re.search(r"\b(?:adder|add|mach\s+cong|bo\s+cong|phep\s+cong|vua\s+cong|va\s+cong|cong\s+\d+\s*bit|full\s+adder|half\s+adder)\b", VanBan):
            PhepToan.add("ADD")
        if re.search(r"\b(?:subtractor|sub|tru\s+\d+\s*bit|mach\s+tru|bo\s+tru|phep\s+tru|vua\s+tru|va\s+tru)\b", VanBan):
            PhepToan.add("SUB")
        if re.search(r"\b(?:comparator|compare|so\s+sanh|bo\s+so\s+sanh|mach\s+so\s+sanh)\b", VanBan):
            PhepToan.add("CMP")
        if len(PhepToan) >= 2:
            return "ALU"

        # Phân loại các khối số học, đếm và logic tuần tự/tổ hợp cơ bản
        if any(TuKhoa in VanBan for TuKhoa in ["multiplier", "nhan 4 bit", "nhan 8 bit", "nhan 16 bit", "mach nhan", "bo nhan", "multi_"]):
            return "MULTIPLIER"
        if any(TuKhoa in VanBan for TuKhoa in ["adder", "cong 4 bit", "cong 8 bit", "cong 16 bit", "mach cong", "bo cong", "full adder", "half adder"]):
            return "ADDER"
        if re.search(r"\b(?:subtractor|tru\s+\d+\s*bit|mach\s+tru|bo\s+tru|phep\s+tru)\b", VanBan):
            return "SUBTRACTOR"
        if any(TuKhoa in VanBan for TuKhoa in ["alu", "toan hoc", "arithmetic", "opcode"]):
            return "ALU"
        # Phát hiện chuỗi kiểm tra trước khối số học chung: spec seq-detector thường
        # chứa chữ "so sanh" ở phần kiểm thử (so sánh đầu ra) nên nếu COMPARATOR ở
        # trước sẽ phân loại sai thành bộ so sánh, khiến cổng spec bị treo.
        if any(TuKhoa in VanBan for TuKhoa in ["do chuoi", "phat hien chuoi", "sequence detector", "nhan dang chuoi", "tim chuoi", "sequence_detector"]) or re.search(r"\b(?:chuoi\s+bit|sequence\s+of\s+bits|chuoi\s+1011|chuoi\s+1101)\b", VanBan):
            return "SEQUENCE_DETECTOR"
        if any(TuKhoa in VanBan for TuKhoa in ["comparator", "so sanh", "bo so sanh", "mach so sanh"]):
            return "COMPARATOR"
        if any(TuKhoa in VanBan for TuKhoa in ["gray", "gray_counter", "ma gray"]):
            return "GRAY_COUNTER"
        if any(TuKhoa in VanBan for TuKhoa in ["stopwatch", "dong ho", "7 doan", "7-segment", "seg", "led 7"]):
            return "STOPWATCH"
        if any(TuKhoa in VanBan for TuKhoa in ["clock_divider", "clock divider", "chia tan", "chia xung", "freq_div", "frequency divider"]):
            return "CLOCK_DIVIDER"
        if any(TuKhoa in VanBan for TuKhoa in ["counter", "dem len", "dem xuong", "up down", "up_down", "dem 1 bit", "dem 4 bit", "dem 8 bit", "dem nhi phan"]) or (re.search(r"\b(?:bo\s+dem|mach\s+dem)\b", VanBan) and not any(f in VanBan for f in ["fifo", "buffer", "hang doi", "queue"])):
            return "COUNTER"
        if any(TuKhoa in VanBan for TuKhoa in ["shift", "thanh ghi dich", "thanh ghi", "dich trai", "dich phai", "sipo", "piso"]):
            return "SHIFT_REG"
        if any(TuKhoa in VanBan for TuKhoa in ["do chuoi", "phat hien chuoi", "sequence detector", "nhan dang chuoi", "tim chuoi", "sequence_detector"]) or re.search(r"\b(?:chuoi\s+bit|sequence\s+of\s+bits|chuoi\s+1011|chuoi\s+1101)\b", VanBan):
            return "SEQUENCE_DETECTOR"
        if any(TuKhoa in VanBan for TuKhoa in ["fsm", "trang thai", "state machine", "chuyen trang thai"]):
            return "CUSTOM_FSM"

        return "CUSTOM_LOGIC"

    def extract_parameters(self):
        """
        Trích xuất các tham số Verilog-2001 (DATA_WIDTH, DEPTH, ADDR_WIDTH, ...) từ đặc tả hoặc header `module #(...)`.

        Output:
            dict[str, int]: Bản đồ tên tham số (viết hoa) sang giá trị nguyên.
        """
        params = {}
        for m in re.finditer(r"\b(?:parameter|localparam)\s+(?:integer\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)\b", self.content):
            params[m.group(1).upper()] = int(m.group(2))
        for key in ("DATA_WIDTH", "DEPTH", "ADDR_WIDTH"):
            if key not in params:
                m = re.search(rf"\b{key}\s*[:=]\s*(\d+)\b", self.content, re.I)
                if m:
                    params[key] = int(m.group(1))
        if "DEPTH" in params and "ADDR_WIDTH" not in params and params["DEPTH"] >= 2:
            params["ADDR_WIDTH"] = (params["DEPTH"] - 1).bit_length()
        return params

    def _resolve_width_expr(self, expr, params=None):
        """Tính độ rộng bit từ chuỗi như `[7:0]`, `[DATA_WIDTH-1:0]`, `[$clog2(DEPTH)-1:0]`, hoặc `8 bit`."""
        p = params if params is not None else self.extract_parameters()
        s = str(expr).strip()
        m_num = re.search(r"\[\s*(\d+)\s*:\s*(\d+)\s*\]", s)
        if m_num:
            return abs(int(m_num.group(1)) - int(m_num.group(2))) + 1
        m_param = re.search(r"\[\s*\$?clog2\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*-\s*1\s*:\s*0\s*\]", s, re.I)
        if m_param:
            pname = m_param.group(1).upper()
            val = p.get(pname, 8 if pname == "DEPTH" else 8)
            return max(1, (val - 1).bit_length())
        m_sym = re.search(r"\[\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:-\s*(\d+))?\s*:\s*(\d+)\s*\]", s)
        if m_sym:
            pname = m_sym.group(1).upper()
            default_val = 8 if pname == "DATA_WIDTH" else (3 if pname == "ADDR_WIDTH" else (8 if pname == "DEPTH" else 1))
            base = p.get(pname, default_val)
            msb = base - int(m_sym.group(2) or 0)
            lsb = int(m_sym.group(3))
            return max(1, abs(msb - lsb) + 1)
        m_bit = re.search(r"(\d+)\s*(?:bit|b)?", s.lower())
        if m_bit:
            return int(m_bit.group(1))
        return 1

    def extract_ports(self):
        """
        Trích xuất danh sách cổng tín hiệu I/O từ đặc tả qua kiến trúc 3 tầng (từ có cấu trúc đến tự do).

        Các tầng xử lý:
            - Tầng 0: Header Verilog-2001 `module <name> #(...) (<ports>)` nếu có khai báo trực tiếp.
            - Tầng 1: Bảng Markdown 4 cột (`| Tên | Hướng | Độ rộng | Mô tả |`).
            - Tầng 2: Danh sách gạch đầu dòng / đánh số có theo dõi ngữ cảnh phân mục Input/Output.
            - Tầng 3: Fallback từ đoạn văn xuôi khi cả Tầng 1 và Tầng 2 đều không tìm thấy cổng.

        Output:
            list[dict]: Mỗi phần tử gồm {name, direction, width, is_clk, is_rst, desc}.
        """
        DanhSachCong = []
        DaGap = set()  # Lưu tên cổng đã thu thập (lowercase) để chống trùng lặp giữa các tầng
        params = self.extract_parameters()

        # Danh sách từ tiêu đề/từ nối dễ bị bắt nhầm thành tên cổng tín hiệu
        TuKhoaLoaiTruCong = {
            "port", "port_name", "name", "ten_chan", "ten_cong", "mo_ta", "input", "output",
            "dau_vao", "dau_ra", "tin_hieu", "khi", "neu", "gia_tri", "truong_hop", "so", "chu_so", "stt",
            "buoc", "chu_ky", "chu_ky_sau", "thoi_gian", "muc", "che_do", "note", "luu_y", "chu_y",
            "wire", "reg", "logic", "ra", "vao",
            "behavior", "behaviour", "description", "hoat_dong", "mo_ta_hoat_dong",
            "specification", "overview", "function", "chuc_nang", "nguyen_ly"
        }

        # --- TẦNG 0: Trích xuất trực tiếp từ header Verilog-2001 ANSI (hỗ trợ #parameter DATA_WIDTH/DEPTH/ADDR_WIDTH) ---
        m_hdr = re.search(
            r"\bmodule\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:#\s*\((.*?)\)\s*)?\((.*?)\)\s*;",
            self.content,
            re.S,
        )
        if m_hdr:
            param_block, port_block = m_hdr.group(1) or "", m_hdr.group(2) or ""
            for mp in re.finditer(r"\b(?:parameter|localparam)\s+(?:integer\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)\b", param_block):
                params[mp.group(1).upper()] = int(mp.group(2))
            if "DEPTH" in params and "ADDR_WIDTH" not in params and params["DEPTH"] >= 2:
                params["ADDR_WIDTH"] = (params["DEPTH"] - 1).bit_length()
            for raw_item in port_block.split(","):
                item = re.sub(r"//.*", "", raw_item).strip()
                m_port = re.match(
                    r"^(input|output|inout)\s+(?:(?:wire|reg|logic)\s+)?(\[[^\]]+\]\s*)?([A-Za-z_][A-Za-z0-9_]*)$",
                    item,
                )
                if not m_port:
                    continue
                huong, width_tok, ten = m_port.groups()
                ten_sach = ten.strip()
                if ten_sach.lower() in DaGap or ten_sach.lower() in TuKhoaLoaiTruCong:
                    continue
                do_rong = self._resolve_width_expr(width_tok, params) if width_tok else 1
                DanhSachCong.append({
                    "name": ten_sach,
                    "direction": huong.lower(),
                    "width": do_rong,
                    "is_clk": any(TuKhoa in ten_sach.lower() for TuKhoa in ["clk", "clock"]),
                    "is_rst": any(TuKhoa in ten_sach.lower() for TuKhoa in ["rst", "clr", "reset", "clear"]),
                    "desc": "Trích xuất từ header Verilog-2001",
                })
                DaGap.add(ten_sach.lower())

        # --- TẦNG 1: Trích xuất từ bảng Markdown (hỗ trợ cả tiếng Việt 'Đầu vào', 'Đầu ra' có dấu) ---
        MauBang = r"\|\s*`?\*?\*?([A-Za-z0-9_]+)\*?\*?`?\s*\|\s*([^\|]+)\|\s*([^\|]+)\|\s*([^\|]+)\|"
        for KhopBang in re.finditer(MauBang, self.content):
            Ten, Huong, ChuoiRong, MoTa = KhopBang.groups()
            TenSach = Ten.strip()
            if TenSach.lower() not in TuKhoaLoaiTruCong and not TenSach.isdigit() and TenSach.lower() not in DaGap:
                DoRong = self._resolve_width_expr(ChuoiRong, params)

                HuongSach = remove_vietnamese_accents(Huong.strip().lower())
                HuongChuan = "output" if any(TuKhoa in HuongSach for TuKhoa in ["out", "ra", "output", "dau ra", "ngo ra"]) else "input"
                DanhSachCong.append({
                    "name": TenSach,
                    "direction": HuongChuan,
                    "width": DoRong,
                    "is_clk": any(TuKhoa in TenSach.lower() for TuKhoa in ["clk", "clock"]),
                    "is_rst": any(TuKhoa in TenSach.lower() for TuKhoa in ["rst", "clr", "reset", "clear"]),
                    "desc": MoTa.strip()
                })
                DaGap.add(TenSach.lower())

        # --- TẦNG 2: Trích xuất từ danh sách gạch đầu dòng / đánh số Markdown ---
        PhanHienTai = None  # Theo dõi đang đứng trong mục 'input', 'output' hay 'other'
        for DongTho in self.content.splitlines():
            Dong = DongTho.strip()
            DongSach = re.sub(r"\*{1,2}|`", "", Dong).strip()
            DongKhongDau = remove_vietnamese_accents(DongSach.lower())

            # Mọi dòng tiêu đề Markdown (## ...) là ranh giới phân mục: không bao giờ
            # được hiểu là dòng khai báo cổng (tránh bắt nhầm "## 3. Behavior:" thành
            # cổng tên "Behavior" — lỗi đã gặp ở preset counter trên web).
            if DongSach.startswith("#"):
                if any(TuKhoa in DongKhongDau for TuKhoa in ["dau vao", "dau_vao", "inputs", "input", "ngo vao"]):
                    PhanHienTai = "input"
                elif any(TuKhoa in DongKhongDau for TuKhoa in ["dau ra", "dau_ra", "outputs", "output", "ngo ra"]):
                    PhanHienTai = "output"
                else:
                    PhanHienTai = "other"
                continue

            # Tiêu đề đánh số kết thúc bằng dấu hai chấm (vd "4. Test cases cần kiểm tra:")
            # cũng là ranh giới phân mục, không phải dòng khai báo cổng.
            if re.match(r"^\d+[\.\)]\s+.*:\s*$", DongSach):
                if any(TuKhoa in DongKhongDau for TuKhoa in ["dau vao", "dau_vao", "inputs", "input", "ngo vao"]):
                    PhanHienTai = "input"
                elif any(TuKhoa in DongKhongDau for TuKhoa in ["dau ra", "dau_ra", "outputs", "output", "ngo ra"]):
                    PhanHienTai = "output"
                else:
                    PhanHienTai = "other"
                continue

            # Nhận diện dòng tiêu đề phân mục để gán hướng mặc định cho các gạch đầu dòng bên dưới
            KhopPhanMuc = re.search(r"\b(dau vao|inputs?|ngo vao|dau ra|outputs?|ngo ra|hoat dong|chuc nang|nguyen ly|logic)\b", DongKhongDau)
            LaTieuDePhanMuc = False
            if KhopPhanMuc:
                LaDauDong = bool(re.match(r"^[-*+•]\s*(?:\[|\w+\s*[:\-])", DongSach))
                if not LaDauDong:
                    if ":" in DongSach:
                        TruocDauHaiCham = DongKhongDau.split(":")[0]
                        if KhopPhanMuc.group(1) in TruocDauHaiCham:
                            LaTieuDePhanMuc = True
                    else:
                        LaTieuDePhanMuc = True

                # Câu văn dài chứa chữ "đầu vào/ra" giữa chừng không phải tiêu đề mục
                if len(DongSach) > 45:
                    LaTieuDePhanMuc = False

            if LaTieuDePhanMuc:
                if any(TuKhoa in DongKhongDau for TuKhoa in ["dau vao", "dau_vao", "inputs", "input", "ngo vao", "tin hieu vao"]):
                    PhanHienTai = "input"
                elif any(TuKhoa in DongKhongDau for TuKhoa in ["dau ra", "dau_ra", "outputs", "output", "ngo ra", "tin hieu ra"]):
                    PhanHienTai = "output"
                else:
                    PhanHienTai = "other"
                continue

            # Bỏ qua các dòng thuộc phần mô tả hoạt động/logic (trừ khi dòng đó nêu rõ input/output)
            if PhanHienTai == "other" and not any(TuKhoa in DongKhongDau for TuKhoa in ["input", "output", "dau vao", "dau ra", "ngo vao", "ngo ra"]):
                continue

            KhopDongMuc = re.match(r"^(?:[-*+•]|\d+[\.\)])\s*(.*)$", DongSach)
            MucTieu = KhopDongMuc.group(1).strip() if KhopDongMuc else (DongSach if PhanHienTai in ["input", "output"] and ":" in DongSach else None)
            if not MucTieu:
                continue

            MucTieuKhongDau = remove_vietnamese_accents(MucTieu.lower())
            HuongRoRang = None
            KhopHuong = re.search(r"\b(input|output|ngo vao|ngo ra|dau vao|dau ra)\b", MucTieuKhongDau)
            if KhopHuong:
                HuongRoRang = "output" if any(TuKhoa in KhopHuong.group(1) for TuKhoa in ["out", "ra"]) else "input"

            # Thử 4 mẫu khai báo cổng phổ biến: [MSB:LSB] name (hỗ trợ parameter), name [MSB:LSB], name (N bit), name: mô tả
            Khop1 = re.search(r"(?:(?:wire|reg|logic)\s+)?(\[[^\]]+\])\s*([A-Za-z0-9_]+)\s*[:\-\s](.*)", MucTieu)
            Khop2 = re.search(r"([A-Za-z0-9_]+)\s*(\[[^\]]+\])\s*[:\-\s](.*)", MucTieu)
            Khop3 = re.search(r"([A-Za-z0-9_]+)\s*\(\s*(\d+)\s*(?:bit|b)?\s*\)\s*[:\-\s](.*)", MucTieu)
            Khop4 = re.search(r"^\s*([A-Za-z0-9_]+)\s*[:\-]\s*(.*)", MucTieu)
            Khop5 = re.search(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*[^:]+:\s*(.*)", MucTieu)

            TenCong, DoRong, MoTaCong = None, 1, ""
            if Khop1:
                WidthTok, TenCong, MoTaCong = Khop1.groups()
                DoRong = self._resolve_width_expr(WidthTok, params)
            elif Khop2:
                TenCong, WidthTok, MoTaCong = Khop2.groups()
                DoRong = self._resolve_width_expr(WidthTok, params)
            elif Khop3:
                TenCong, DoRongBit, MoTaCong = Khop3.groups()
                DoRong = int(DoRongBit)
            elif Khop5:
                TenCong, MoTaCong = Khop5.groups()
            elif Khop4:
                TenCong, MoTaCong = Khop4.groups()
                KhopMoTaRong = re.search(r"\b(\d+)\s*(?:bit|b)\b", MoTaCong.lower())
                if KhopMoTaRong:
                    DoRong = int(KhopMoTaRong.group(1))

            if TenCong:
                # Dòng văn xuôi (không phải gạch đầu dòng) chỉ nhận mẫu có bus [MSB:LSB]
                # rõ ràng, hoặc dòng khai báo ngắn gọn trong mục Input/Output.
                if not KhopDongMuc and not (Khop1 or Khop2):
                    if not (PhanHienTai in ("input", "output") and len(DongSach) <= 60):
                        continue
                # Mẫu trơn "ten: mo ta" (Khop4) chỉ được chấp nhận trong mục Input/Output
                # hoặc khi dòng tự khai rõ hướng — tránh bắt nhầm câu văn có dấu hai chấm
                # ở các mục mô tả khác thành tên cổng.
                if not (Khop1 or Khop2 or Khop3) and PhanHienTai not in ("input", "output") and not HuongRoRang:
                    continue
                TenSach = TenCong.strip()
                if TenSach.lower() in TuKhoaLoaiTruCong or TenSach.isdigit() or len(TenSach) < 1:
                    continue
                if TenSach.lower() in DaGap:
                    continue

                # Ưu tiên hướng ghi trực tiếp trên dòng -> hướng theo phân mục -> đoán từ nội dung dòng
                HuongCuoi = HuongRoRang if HuongRoRang else (
                    PhanHienTai if PhanHienTai in ["input", "output"] else (
                        "output" if any(TuKhoa in MucTieuKhongDau for TuKhoa in ["out", "ra"]) else "input"
                    )
                )

                DanhSachCong.append({
                    "name": TenSach,
                    "direction": HuongCuoi,
                    "width": DoRong,
                    "is_clk": any(TuKhoa in TenSach.lower() for TuKhoa in ["clk", "clock"]),
                    "is_rst": any(TuKhoa in TenSach.lower() for TuKhoa in ["rst", "clr", "reset", "clear"]),
                    "desc": MoTaCong.strip() if MoTaCong else ""
                })
                DaGap.add(TenSach.lower())

        # --- TẦNG 3: Trích xuất dự phòng từ đoạn văn xuôi (khi Tầng 1 và Tầng 2 đều rỗng) ---
        if not DanhSachCong:
            NoiDungKhongDau = remove_vietnamese_accents(self.content.lower())
            KhopVao = re.search(r"(?:dau vao|ngo vao|inputs?)\s*(?:la|gom|:|cac tin hieu)?\s*([^.]+?)(?:\.\s*)?(?:dau ra|ngo ra|outputs?|$)", NoiDungKhongDau)
            KhopRa = re.search(r"(?:dau ra|ngo ra|outputs?)\s*(?:la|gom|:|cac tin hieu)?\s*([^.]+?)(?:\.\s*)?(?:dau vao|ngo vao|inputs?|$)", NoiDungKhongDau)

            def TrichXuatTuDoan(DoanVan, Huong):
                """Tách danh sách tên tín hiệu và độ rộng bit từ một đoạn liệt kê văn xuôi."""
                CongTrichXuat = []
                CacTu = re.split(r"[,;]|\s+\bva\b\s+|\s+\band\b\s+", DoanVan)
                for Tu in CacTu:
                    Tu = Tu.strip()
                    if not Tu: continue
                    KhopRongBus = re.search(r"\[\s*(\d+)\s*:\s*(\d+)\s*\]", Tu)
                    KhopRongBit = re.search(r"(\d+)\s*(?:bit|b)", Tu)
                    DoRong = 1
                    if KhopRongBus: DoRong = abs(int(KhopRongBus.group(1)) - int(KhopRongBus.group(2))) + 1
                    elif KhopRongBit: DoRong = int(KhopRongBit.group(1))
                    DanhSachTen = re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", Tu)
                    # Chỉ nhận cụm thực sự liệt kê một cổng: sau khi bỏ từ mô tả/phụ
                    # trợ, cụm phải còn đúng MỘT định danh. Câu văn xuôi dài (vd spec
                    # tiếng Việt không danh sách cổng) bị bỏ qua thay vì biến từng
                    # từ thành tên cổng rác (lỗi đã gặp ở pwm16/web_62685e750c).
                    TuPhuTro = TuKhoaLoaiTruCong | {
                        "bit", "b", "la", "gom", "cac", "tin", "hieu", "so", "va", "and",
                        "with", "cho", "khong", "dau", "co", "unsigned", "signed",
                        "boi", "bo", "ngo", "vao", "ra", "xung", "moi", "tang",
                    }
                    DanhSachTen = [Ten for Ten in DanhSachTen if Ten.lower() not in TuPhuTro]
                    if len(DanhSachTen) != 1:
                        continue
                    for Ten in DanhSachTen:
                        if Ten.lower() not in TuKhoaLoaiTruCong:
                            if Ten.lower() not in DaGap:
                                CongTrichXuat.append({
                                    "name": Ten,
                                    "direction": Huong,
                                    "width": DoRong,
                                    "is_clk": any(TuKhoa in Ten.lower() for TuKhoa in ["clk", "clock"]),
                                    "is_rst": any(TuKhoa in Ten.lower() for TuKhoa in ["rst", "clr", "reset", "clear"]),
                                    "desc": "Trích xuất từ văn bản"
                                })
                                DaGap.add(Ten.lower())
                return CongTrichXuat

            if KhopVao:
                DanhSachCong.extend(TrichXuatTuDoan(KhopVao.group(1), "input"))
            if KhopRa:
                DanhSachCong.extend(TrichXuatTuDoan(KhopRa.group(1), "output"))

        return DanhSachCong

    def get_friendly_description(self):
        """
        Trả về mô tả ngắn gọn thân thiện để hiển thị trên UI/log.

        Output:
            str: Tên mô tả hệ thống kèm nhãn phân loại kiến trúc.
        """
        PhanLoai = self.classify_system()
        TenModule = self.extract_module_name()

        KhopTieuDe = re.search(r"^#+\s+(.+)$", self.content, re.MULTILINE)
        if KhopTieuDe:
            TieuDe = KhopTieuDe.group(1).strip()
            if len(TieuDe) < 70:
                return f"{TieuDe} [{PhanLoai}]"

        TenTheoLoai = {
            "SOC_AI": "Autonomous SoC AI Accelerator (CPU + RAM + DMA + AI MAC Core)",
            "VENDING": "Máy bán nước tự động 15.000đ (Vending Machine FSM)",
            "ELEVATOR": "Bộ điều khiển Thang máy 5 tầng (5-Floor Intelligent Elevator FSM)",
            "TRAFFIC": "Bộ điều khiển Đèn giao thông ngã tư (Intersection Traffic Light FSM)",
            "ALU": f"Khối xử lý số học và logic ALU ({TenModule})",
            "COUNTER": f"Bộ đếm đồng bộ ({TenModule})",
            "PWM": f"Bộ tạo xung điều chế PWM ({TenModule})",
            "SHIFT_REG": f"Thanh ghi dịch dữ liệu ({TenModule})",
            "SEQUENCE_DETECTOR": f"Bộ phát hiện chuỗi tuần tự ({TenModule})",
            "DIGITAL_LOCK": f"Hệ thống khóa mã số an ninh ({TenModule})",
            "DECODER": f"Bộ giải mã địa chỉ / dữ liệu ({TenModule})",
            "TEMPERATURE_MONITOR": f"Hệ thống giám sát và cảnh báo nhiệt độ ({TenModule})",
            "CUSTOM_FSM": f"Máy trạng thái hữu hạn tùy biến ({TenModule})",
            "CUSTOM_LOGIC": f"Mạch kỹ thuật số tự do ({TenModule})"
        }
        return TenTheoLoai.get(PhanLoai, f"Mô-đun phần cứng: {TenModule}")

    def to_dict(self):
        """
        Tổng hợp toàn bộ kết quả phân tích đặc tả thành dictionary chuẩn cho pipeline phía sau.

        Output:
            dict: Gồm `spec_path`, `module_name`, `category`, `ports`, `description`.
        """
        return {
            "spec_path": self.spec_path,
            "module_name": self.extract_module_name(),
            "category": self.classify_system(),
            "ports": self.extract_ports(),
            "description": self.get_friendly_description()
        }

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if len(sys.argv) > 1:
        DuongDan = sys.argv[1]
    else:
        ThuMucHienTai = os.path.dirname(os.path.abspath(__file__))
        UngVien1 = os.path.join(ThuMucHienTai, "..", "specs", "a.txt")
        UngVien2 = os.path.join(os.getcwd(), "specs", "a.txt")
        if os.path.exists(UngVien1):
            DuongDan = os.path.abspath(UngVien1)
        elif os.path.exists(UngVien2):
            DuongDan = os.path.abspath(UngVien2)
        else:
            DuongDan = "specs/a.txt"
    BoPhanTich = SpecAnalyzer(DuongDan)
    print(json.dumps(BoPhanTich.to_dict(), indent=2, ensure_ascii=False))
