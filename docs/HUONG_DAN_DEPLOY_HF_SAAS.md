# Hướng Dẫn Deploy Spec2RTL Thành Web SaaS Miễn Phí (0đ) Trên Hugging Face Spaces

Kiến trúc này chạy **100% miễn phí 24/7** trên **Hugging Face Spaces (CPU Basic — Free)** kèm đầy đủ công cụ EDA Linux (**Icarus Verilog + Yosys + netlistsvg Logic SVG + Waveform VCD + xuất project Quartus II `.zip`**) và gọi **Cloud API Free Tier** (Google Gemini Flash Free hoặc Groq Free).

> Sau này nếu muốn dùng đúng mô hình **Qwen2.5-Coder-14B tự fine-tune** (`kb4_orpo` + `kb3_lora_repair`) trên GPU Lab / Vast.ai / HF Inference Endpoints, bạn chỉ cần nhập URL + Bearer Token ngay trên giao diện Web (hoặc đặt biến môi trường `TKLLS_REMOTE_URL` và `TKLLS_REMOTE_API_KEY`).

---

## Bước 1: Lấy API Key miễn phí (chọn 1 trong 2)

- **Cách A — Google Gemini Flash Free (khuyên dùng, viết Verilog tốt):**
  1. Mở https://aistudio.google.com/apikey
  2. Đăng nhập Google -> bấm **Create API key** -> copy key (`AIza...`).
- **Cách B — Groq Free (tốc độ rất nhanh):**
  1. Mở https://console.groq.com/keys
  2. Đăng nhập -> bấm **Create API Key** -> copy key (`gsk_...`).
- **Cách C — OpenRouter Free (`qwen/qwen-2.5-coder-32b-instruct:free`):**
  1. Mở https://openrouter.ai/keys -> tạo key (`sk-or-...`).

---

## Bước 2: Tạo Space Docker miễn phí trên Hugging Face

1. Mở https://huggingface.co/new-space
2. Điền thông tin:
   - **Space name:** ví dụ `spec2rtl-web`
   - **License:** `mit` (hoặc tùy chọn)
   - **SDK:** chọn **Docker** -> template **Blank**
   - **Space hardware:** **CPU basic · 2 vCPU · 16 GB RAM · Free**
   - **Visibility:** **Public** (để mọi người mở link dùng thử miễn phí)
3. Bấm **Create Space**.

---

## Bước 3: Thêm cấu hình `README.md` cho Hugging Face Spaces

Hugging Face Docker Space yêu cầu phần đầu (YAML frontmatter) của file `README.md` ở nhánh `main` của Space có nội dung sau:

```yaml
---
title: Spec2RTL Web (Verilog & EDA Studio)
emoji: ⚡
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---
```

---

## Bước 4: Đẩy code từ `D:\verilogDB\TKLLS` lên Hugging Face Space

*(File `.dockerignore` đã tự loại bỏ các file `*.gguf`, `BACKUP_*.tar.gz`, `model_runs/`, `camunda_web/jobs/`, `lab_training/` để image gọn nhẹ.)*

Mở **PowerShell** trên Windows:

```powershell
cd D:\verilogDB\TKLLS
git add Dockerfile .dockerignore camunda_web/ docs/HUONG_DAN_DEPLOY_HF_SAAS.md agent/test_camunda_web.py
git commit -m "feat(saas): add HF Spaces Docker packaging and free multi-provider Cloud APIs"

# Thay <username> bằng tên tài khoản Hugging Face của bạn
git remote add hfspace https://huggingface.co/spaces/<username>/spec2rtl-web
git push hfspace 14b-vllm-camunda:main
```

> Lưu ý khi Git hỏi mật khẩu: nhập **Hugging Face Access Token (quyền Write)** tạo tại https://huggingface.co/settings/tokens (không nhập mật khẩu tài khoản thường).

*(Nếu Hugging Face báo lỗi `README.md` đã có sẵn hoặc thiếu YAML header ở Bước 3, bạn có thể sửa thẳng file `README.md` ngay trên trình duyệt của Space rồi thêm khối YAML ở Bước 3 vào đầu file, hoặc chạy `git push --force hfspace 14b-vllm-camunda:main` nếu Space vừa mới tạo trống và đã thêm YAML vào `README.md` trước đó.)*

---

## Bước 5: Gắn API Key miễn phí vào Space Secrets (Bắt buộc để người dùng không cần tự nhập key)

1. Mở trang Space của bạn -> **Settings** -> **Variables and secrets**.
2. Trong mục **Secrets**, bấm **New secret**:
   - Nếu dùng Gemini Free: Name = **`GEMINI_API_KEY`**, Value = `AIza...`
   - Nếu dùng Groq Free: Name = **`GROQ_API_KEY`**, Value = `gsk_...`
   - Nếu dùng OpenRouter Free: Name = **`OPENROUTER_API_KEY`**, Value = `sk-or-...`
   - *(Tùy chọn nếu muốn nối GPU Server 14B riêng)*: thêm Variable **`TKLLS_REMOTE_URL`** = `https://xxxx.endpoints.huggingface.cloud` và Secret **`TKLLS_REMOTE_API_KEY`** = `hf_...`.
3. Space sẽ tự rebuild (~2–4 phút). Khi trạng thái chuyển sang **Running**, kiểm tra góc trên bên phải Web thấy chấm xanh lá **`Cloud Free/API: gemini (gemini-3.5-flash-lite)`** là hoàn tất!

---

## Bước 6: Chia sẻ link công khai

- Trang Hugging Face Space: `https://huggingface.co/spaces/<username>/spec2rtl-web`
- Link toàn màn hình (Direct App URL): `https://<username>-spec2rtl-web.hf.space`

> **Mẹo bảo vệ hạn mức Free Tier:** Biến `MAX_CONCURRENT_JOBS=4` (đã đặt sẵn trong `Dockerfile`) giới hạn tối đa 4 lượt thiết kế chạy song song trên CPU Basic. Người dùng có thể tự nhập API Key riêng của họ trong mục **AI Backend -> Cloud API** nếu key dùng chung tạm chạm giới hạn phút của Gemini/Groq.
