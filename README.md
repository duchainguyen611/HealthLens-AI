# HealthLens AI — prototype

Trợ lý quan sát sức khỏe qua camera theo [HealthLens_AI_Project_Blueprint.md](HealthLens_AI_Project_Blueprint.md).
**Prototype — chưa kiểm chứng lâm sàng, không dùng cho người dùng thật** (xem [Việc bắt buộc trước khi có người dùng thật](#việc-bắt-buộc-trước-khi-có-người-dùng-thật)).

## Không lưu dữ liệu

Ứng dụng **không có database và không lưu ảnh**.

- Khung hình chỉ được xử lý trong bộ nhớ rồi bỏ.
- Mỗi phiên quét (câu trả lời, kết quả) nằm **tạm trong bộ nhớ máy chủ** đủ để chuyển từ màn hình quét sang trang
  kết quả, rồi tự xóa sau `HEALTHLENS_SESSION_TTL_MINUTES` (mặc định 30 phút), khi bấm **Xóa ngay**, hoặc khi máy chủ
  khởi động lại.
- Trình duyệt chỉ giữ một mã ngẫu nhiên theo tab (`sessionStorage`, đóng tab là mất) và tùy chọn bật/tắt giọng đọc.
- Không có tài khoản, lịch sử, nhắc nhở, so sánh trước/sau hay trang quản trị.
- Người dùng có thể tự in/lưu PDF kết quả về máy của mình.

## Tính năng

| Nhóm | Đã triển khai |
|---|---|
| Quét trực tiếp | Camera trước/sau, dừng bất kỳ lúc nào, tự tạm dừng khi chuyển tab; xử lý từ chối quyền, mất camera, thiếu HTTPS |
| Chất lượng & chọn khung | Độ sáng, độ nét, rung lắc đo trên thiết bị; tự chọn khung nét nhất; server kiểm tra lại, ảnh không dùng được không gửi lên AI |
| Định vị khuôn mặt | MediaPipe chạy cục bộ (WASM + model tự host); chế độ **Cận cảnh** để soi mụn. Không nhận diện danh tính |
| AI thị giác | `mock` hoặc `gemini` — khi máy chủ cấu hình Gemini thì luôn dùng AI (giao diện thông báo khung hình được gửi tới Google); chuỗi model dự phòng |
| Vùng quét | Mặt, da, vết thương; thử nghiệm: mắt, miệng, răng, da đầu, móng, tay/chân, nốt ruồi — mỗi vùng có câu hỏi nguy hiểm, chỉ dẫn AI và nội dung chăm sóc riêng |
| Mụn | Loại mụn, vị trí, mức độ ước lượng (không cho điểm/đếm); nốt/nang, sẹo hoặc mức nặng → khuyên khám da liễu |
| Safety Engine | Quy tắc cố định, độc lập LLM; cảnh báo cấp cứu ngay cả khi mất mạng; dò từ khóa văn bản tự do; ảnh chỉ được nâng mức, không hạ |
| Kết quả | "Bình thường" khi ảnh không thấy bất thường và không có dấu hiệu nguy hiểm; mức 1–5 + UNKNOWN; chăm sóc có nguồn; in/lưu PDF |
| Giọng đọc tiếng Việt | Tự đọc sau khi quét và ở trang kết quả; giọng trình duyệt hoặc Piper offline trên máy chủ (không giới hạn), Gemini dự phòng |
| Trợ giúp y tế | `/medical-help`: gọi 115, dấu hiệu cấp cứu, mở Google Maps tìm bệnh viện |

## Chạy local

Yêu cầu: Python 3.12, Node 22+.

```bash
# API
cd apps/api
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt      # Linux/macOS: .venv/bin/python
.venv/Scripts/python -m piper.download_voices --download-dir data/voices vi_VN-vais1000-medium   # giọng đọc, 63 MB
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn app.main:app --port 8000

# Web (terminal khác)
cd apps/web
npm install
npm run dev          # http://localhost:3000
npm test             # unit (Vitest)
npx playwright install chromium && npm run e2e   # E2E với camera giả
```

Camera cần HTTPS; `localhost` được phép khi phát triển. Docker: `docker compose up --build` (API + web, không có database).

Cấu hình: xem [.env.example](.env.example). Bật Gemini bằng `HEALTHLENS_VISION_PROVIDER=gemini` và
`HEALTHLENS_GEMINI_API_KEY=...` trong `apps/api/.env` (không bao giờ đưa key vào frontend).

### Lưu ý máy Windows có Application Control / Smart App Control

- Vitest dùng `@rollup/wasm-node` qua `overrides` trong `apps/web/package.json`.
- Nếu Chromium của Playwright bị chặn: `PW_CHANNEL=msedge npm run e2e`.

## Deploy (web trên Vercel + API trên Render)

API giữ phiên quét trong bộ nhớ và chạy giọng đọc Piper nên cần một server chạy liên tục — **không deploy API lên Vercel**.

1. **API → Render**: Render › New › Blueprint › chọn repo này ([render.yaml](render.yaml)). Nhập `HEALTHLENS_GEMINI_API_KEY`.
   Docker image tự tải giọng Piper. Kiểm tra: `https://<tên>.onrender.com/v1/health`.
2. **Web → Vercel**: Root Directory = `apps/web`. Settings › Environment Variables:
   `HEALTHLENS_API_URL=https://<tên>.onrender.com` (không có `/` cuối), rồi **Redeploy** — địa chỉ API được cố định lúc build.

Gói miễn phí của Render ngủ khi không có truy cập; lần mở đầu mất khoảng 30–60 giây.
3. **Giữ API luôn thức**: workflow [keep-alive.yml](.github/workflows/keep-alive.yml) gọi `/v1/health` mỗi 10 phút
   từ GitHub, nên API vẫn chạy khi bạn tắt máy/trình duyệt. Đặt biến repo `HEALTHLENS_API_URL=https://<tên>.onrender.com`
   (Settings › Secrets and variables › Actions › Variables). Chạy 24/7 tốn ~744 giờ/tháng, vừa trong 750 giờ miễn phí
   của Render (chỉ đủ cho **một** dịch vụ miễn phí).

## API

`GET /v1/health` · `GET /v1/regions` · `GET /v1/questionnaires/{region}` · `POST /v1/safety/check` ·
`POST /v1/scans` · `GET /v1/scans/{id}` · `POST /v1/scans/{id}/frames` · `POST /v1/scans/{id}/symptoms` ·
`POST /v1/scans/{id}/finalize` · `GET /v1/scans/{id}/result` · `POST /v1/scans/{id}/stop` · `DELETE /v1/scans/{id}` ·
`POST /v1/tts`

Mọi endpoint phiên quét yêu cầu header `X-Client-Id`; tab khác không đọc được phiên của bạn (404).
OpenAPI: http://localhost:8000/docs.

## Việc bắt buộc trước khi có người dùng thật

1. **Chuyên gia y tế** từng chuyên khoa duyệt câu hỏi, quy tắc red flag ([questions.py](apps/api/app/modules/symptoms/questions.py)),
   từ khóa khẩn cấp ([engine.py](apps/api/app/modules/safety/engine.py)) và [knowledge.json](apps/api/app/modules/medical_rag/knowledge.json)
   (đổi `review_status` sang `clinically_reviewed` khi đã duyệt).
2. Đánh giá lâm sàng, fairness (màu da, thiết bị, ánh sáng), tỷ lệ bỏ sót red flag, trấn an sai.
3. Tư vấn pháp lý về dữ liệu cá nhân và phần mềm y tế tại Việt Nam; kiểm tra điều khoản xử lý dữ liệu của Google.
4. Hiệu chỉnh ngưỡng chất lượng ảnh và bộ định vị khuôn mặt trên thiết bị thật.

## Giấy phép bên thứ ba

- [Piper TTS](https://github.com/OHF-Voice/piper1-gpl) (`piper-tts`): GPL-3.0-or-later. Dùng phía máy chủ; nếu phân phối phần mềm kèm Piper, cần tuân thủ GPL.
- Giọng `vi_VN-vais1000-medium`: huấn luyện trên [VAIS-1000](https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus), giấy phép CC BY 4.0 — cần ghi nguồn.
- MediaPipe Tasks Vision: Apache-2.0.
