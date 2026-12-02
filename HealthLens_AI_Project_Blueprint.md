# HealthLens AI — Tài liệu thiết kế và phát triển dự án

**Tên đề xuất:** HealthLens AI — Your Personal Health Companion  
**Phiên bản tài liệu:** 1.0 | 01/12/2026  
**Nền tảng:** Website responsive, ưu tiên điện thoại, hỗ trợ máy tính  
**Trạng thái:** Đề xuất kiến trúc và yêu cầu sản phẩm; chưa triển khai, chưa kiểm chứng lâm sàng.

---

## 1. Tầm nhìn và mục tiêu

Xây dựng trợ lý sức khỏe AI có thể quan sát trực tiếp vùng cơ thể qua camera, giao tiếp bằng văn bản hoặc giọng nói, hỏi thêm triệu chứng, nhận diện các dấu hiệu bên ngoài, đưa ra khả năng bệnh lý tham khảo, hướng dẫn chăm sóc và khuyến nghị gặp bác sĩ khi cần.

Người dùng không cần tự chụp và tải ảnh lên. Website hiển thị camera trực tiếp và tự chọn khung hình phù hợp để phân tích sau khi có sự đồng ý của người dùng.

Bốn câu hỏi sản phẩm cần hỗ trợ trả lời:

1. Tôi có thể đang gặp vấn đề gì?
2. Có dấu hiệu nào cần được đánh giá y tế không?
3. Tôi nên chăm sóc, ăn uống, ngủ nghỉ và sinh hoạt như thế nào?
4. Khi nào và nên đến chuyên khoa nào để khám?

**Định vị:** công cụ hỗ trợ quan sát, cung cấp thông tin và sàng lọc ban đầu, không phải công cụ xác nhận chẩn đoán hoặc thay thế bác sĩ. Không cam kết phát hiện mọi bệnh hoặc đánh giá sức khỏe toàn thân chỉ bằng camera.

## 2. Phạm vi các vùng quét

| Vùng | Dấu hiệu quan sát | Khả năng tham khảo cần kiểm chứng |
|---|---|---|
| Khuôn mặt | Nốt đỏ, tổn thương giống mụn, bong tróc | Mụn trứng cá, một số tình trạng viêm da |
| Da cơ thể | Phát ban, đỏ, đổi màu | Chàm, kích ứng, nấm da và các nguyên nhân khác |
| Vết thương | Trầy xước, sưng đỏ, dịch nhìn thấy | Tổn thương ngoài da, dấu hiệu nghi nhiễm trùng |
| Mắt | Đỏ mắt, sưng mí | Lẹo, kích ứng và các tình trạng khác |
| Môi, miệng, lưỡi | Nứt, loét, đổi màu | Tổn thương bề mặt cần đánh giá thêm |
| Răng, nướu | Đổi màu, sưng, tổn thương nhìn thấy | Bất thường răng miệng, cần khám nha khoa nếu phù hợp |
| Tóc, da đầu | Gàu, bong tróc, thưa tóc | Một số tình trạng da đầu, rụng tóc |
| Móng tay, chân | Đổi màu, biến dạng | Tổn thương móng, dấu hiệu giống nấm móng |
| Tay, chân | Bầm tím, sưng, vết thương | Tổn thương bên ngoài; không loại trừ gãy xương hoặc bệnh sâu |
| Nốt ruồi | Thay đổi hình dạng, màu sắc | Dấu hiệu cần khám da liễu, không kết luận ung thư |

Không suy diễn bệnh gan, thận, tim, tiểu đường, ung thư, thiếu vitamin hoặc tình trạng sức khỏe toàn thân chỉ dựa vào ngoại hình. Không dùng nhận diện danh tính khuôn mặt. Không triển khai vùng nhạy cảm trong MVP.

**MVP đề xuất:** khuôn mặt, da và vết thương ngoài da đơn giản; ban đầu là prototype trên dữ liệu thử nghiệm. Các vùng khác chỉ mở sau khi đánh giá chất lượng và an toàn riêng cho từng nhóm.

## 3. Danh sách chức năng

| Chức năng | Mô tả | Ưu tiên |
|---|---|---|
| Live Health Scanner | Camera trực tiếp, chọn vùng, kiểm tra chất lượng khung hình | MVP |
| Smart Body Scan | Sơ đồ vùng cơ thể 2D, tùy chọn 3D về sau | MVP 2D |
| Visual Findings | Mô tả dấu hiệu nhìn thấy, vị trí, giới hạn quan sát | MVP |
| AI Disease Suggestion | Các khả năng bệnh lý tham khảo, không kết luận chắc chắn | MVP có kiểm duyệt |
| AI Symptom Checker | Hỏi đáp triệu chứng, tiền sử và yếu tố nguy cơ liên quan | MVP |
| Smart Medical Triage | Nhận diện dấu hiệu nguy hiểm, hướng dẫn tìm trợ giúp | MVP bắt buộc |
| Personal Care Plan | Hướng chăm sóc và theo dõi phù hợp | MVP |
| Nutrition Advisor | Gợi ý dinh dưỡng dựa trên bằng chứng | MVP |
| Sleep Advisor | Hướng dẫn ngủ nghỉ phù hợp độ tuổi và tình trạng | MVP |
| Lifestyle Advisor | Sinh hoạt, vệ sinh, vận động phù hợp | MVP |
| Medication Guide | Thông tin thuốc/sản phẩm, không kê đơn tự động | Sau kiểm duyệt chuyên môn |
| First Aid Guide | Hướng dẫn sơ cứu đã được chuyên gia duyệt | MVP giới hạn |
| AI Voice Assistant | AI nhìn và hội thoại bằng giọng nói | Giai đoạn tiếp theo |
| Doctor Recommendation | Khuyến nghị thời điểm và chuyên khoa cần khám | MVP |
| Nearby Hospital | Tìm cơ sở y tế theo vị trí được phép chia sẻ | Nâng cao |
| Health History | Lưu lịch sử theo lựa chọn người dùng | MVP cơ bản |
| Health Timeline / Before & After | So sánh tiến triển qua các lần quét | Nâng cao |
| Smart Reminder | Nhắc chăm sóc, ngủ nghỉ, quét lại | Nâng cao |
| Family Profile | Hồ sơ riêng cho thành viên có sự đồng ý hợp lệ | Nâng cao |
| Health Report | Xuất báo cáo để người dùng chia sẻ với bác sĩ | Nâng cao |
| Admin / Clinical Review | Kiểm duyệt nguồn, phiên bản quy tắc và nội dung y khoa | MVP nội bộ |

## 4. Luồng sử dụng

```mermaid
flowchart TD
    A[Trang chủ] --> B[Chọn vùng cơ thể và đồng ý xử lý dữ liệu]
    B --> C[Bật camera]
    C --> D[Kiểm tra độ nét, ánh sáng, góc quay]
    D -->|Chưa đạt| E[Hướng dẫn điều chỉnh]
    E --> D
    D -->|Đạt| F[Chọn khung hình cần thiết]
    F --> G[Mô tả dấu hiệu nhìn thấy]
    G --> H[Hỏi thêm triệu chứng]
    H --> I[Kiểm tra dấu hiệu nguy hiểm]
    I -->|Khẩn cấp| J[Hiển thị hướng dẫn cấp cứu ngay]
    I -->|Không đủ thông tin| K[Hỏi thêm hoặc khuyến nghị khám]
    I -->|Tiếp tục được| L[Tra cứu kiến thức y khoa]
    L --> M[Tạo và kiểm duyệt kết quả]
    M --> N[Chăm sóc, ăn uống, ngủ nghỉ, khuyến nghị khám]
    N --> O[Lưu kết quả nếu người dùng đồng ý]
```

Safety Engine phải hoạt động xuyên suốt, không chỉ tại bước cuối. Khi người dùng báo dấu hiệu cấp cứu, dừng quy trình quét thông thường và hiển thị hướng dẫn phù hợp. Cho phép dừng camera/microphone bất kỳ lúc nào.

### 4.1. Câu hỏi bổ sung

Tùy vùng và tình trạng: thời gian xuất hiện, đau/ngứa, diễn tiến, sốt, cơ chế chấn thương, dịch tiết, sản phẩm mới sử dụng, dị ứng, thuốc đang dùng, tuổi, thai kỳ hoặc bệnh nền nếu cần thiết. Không thu thập thông tin không liên quan. Không bắt buộc trả lời mọi câu; nếu thiếu thông tin thiết yếu, AI phải nêu giới hạn.

### 4.2. Kết quả chuẩn

- Vùng đã quét và chất lượng hình ảnh.
- Dấu hiệu quan sát được, tách riêng khỏi suy luận bệnh lý.
- Các khả năng tham khảo và lý do; thông tin chưa biết.
- Mức độ cần chăm sóc y tế, thời điểm và chuyên khoa nếu phù hợp.
- Hướng chăm sóc, sơ cứu (nếu liên quan), ăn uống, ngủ nghỉ và sinh hoạt.
- Thông tin sản phẩm/thuốc không kê đơn nếu được nguồn chuyên môn hỗ trợ và có kiểm tra chống chỉ định; không tự kê đơn.
- Dấu hiệu cần theo dõi hoặc cần cấp cứu.
- Nguồn tham khảo và ngày cập nhật.

## 5. Hệ thống phân loại mức độ cần chăm sóc

| Cấp | Hiển thị | Hành động |
|---|---|---|
| 1 | Ít đáng lo ngại | Chăm sóc và theo dõi nếu đủ thông tin, không có dấu hiệu cảnh báo |
| 2 | Cần theo dõi | Theo dõi theo hướng dẫn, khám nếu kéo dài hoặc xấu đi |
| 3 | Cần đi khám | Đặt lịch khám theo thời điểm và chuyên khoa phù hợp |
| 4 | Cần khám khẩn | Đánh giá y tế khẩn trong thời gian phù hợp với triệu chứng |
| 5 | Cấp cứu | Tìm trợ giúp ngay; tại Việt Nam có thể gọi 115 |
| UNKNOWN | Không đủ thông tin | Không kết luận an toàn; bổ sung thông tin hoặc đi khám |

Các mức là **đề xuất thiết kế triage**, không phải thang điểm y khoa đã kiểm chứng. Quy tắc phải được chuyên gia xây dựng và đánh giá. Không hiện phần trăm mắc bệnh hoặc điểm sức khỏe giả định. Điểm tin cậy kỹ thuật của detector không phải xác suất mắc bệnh.

## 6. Ví dụ minh họa kết quả

### 6.1. Mụn trên khuôn mặt

- Quan sát: một số nốt đỏ, tổn thương giống mụn ở trán và má.
- Khả năng: có thể phù hợp mụn trứng cá; không thể xác nhận chỉ bằng ảnh.
- Hỏi thêm: thời gian xuất hiện, đau/ngứa, mỹ phẩm mới, điều trị đã dùng.
- Chăm sóc: vệ sinh nhẹ nhàng, tránh nặn mụn, tránh sản phẩm gây bít tắc.
- Dinh dưỡng: ăn cân bằng; có thể cân nhắc chế độ ít thực phẩm có chỉ số đường huyết cao, không khẳng định một thực phẩm gây mụn cho mọi người.
- Ngủ nghỉ: duy trì giờ ngủ ổn định, người trưởng thành thường cần 7–9 giờ.
- Thông tin sản phẩm: benzoyl peroxide hoặc salicylic acid có thể được sử dụng trong một số trường hợp mụn nhẹ; cần kiểm tra điều kiện sử dụng và kích ứng.
- Khám da liễu nếu mụn đau sâu, để lại sẹo hoặc không cải thiện.

### 6.2. Vết thương có dấu hiệu nghi nhiễm trùng

- Quan sát: vùng da quanh vết thương đỏ và sưng.
- Hỏi thêm: đau tăng, nóng, chảy mủ, sốt, đỏ lan, thời gian và cơ chế gây thương tích.
- Khuyến nghị: đi khám sớm khi nghi nhiễm trùng. Nếu đỏ lan nhanh, sốt cao hoặc mệt lả, cần đánh giá khẩn.
- Chăm sóc tạm thời đối với vết thương nhỏ phù hợp: làm sạch bằng nước sạch, che bằng gạc sạch, không tự dùng kháng sinh.
- Ăn đủ năng lượng, đạm, uống đủ nước và nghỉ ngơi; không thay thế điều trị y tế.

### 6.3. Vết thương chảy máu nghiêm trọng

Nếu người dùng báo vết thương sâu và chảy máu nhiều không cầm được, dừng quét, khuyến nghị cấp cứu ngay; hiển thị hướng dẫn sơ cứu đã kiểm duyệt (ví dụ ép trực tiếp bằng vật liệu sạch khi phù hợp). Không yêu cầu quét lại hoặc chờ AI xác nhận.

Các ví dụ trên chỉ minh họa thiết kế đầu ra, không phải chẩn đoán cho một bệnh nhân thực tế.

## 7. UI/UX

### 7.1. Phong cách thiết kế

Đề xuất giao diện y tế hiện đại, nền trắng hoặc tối, màu chủ đạo teal/xanh ngọc, typography rõ, biểu tượng dễ hiểu, tương phản tốt. Màu vàng/cam/đỏ chỉ dành cho cảnh báo phù hợp; luôn kèm chữ, không dùng màu làm tín hiệu duy nhất. Animation nhẹ, hỗ trợ prefers-reduced-motion. Mobile-first, điều khiển bằng một tay.

### 7.2. Sitemap

```text
/                     Trang chủ
/scan                 Chọn vùng cơ thể
/scan/live            Camera và trợ lý AI
/scan/questionnaire   Hỏi thêm triệu chứng
/results/[id]         Kết quả phân tích
/care/[id]            Kế hoạch chăm sóc
/history              Lịch sử kiểm tra
/history/compare      So sánh tiến triển
/profile              Hồ sơ sức khỏe
/settings             Ngôn ngữ, quyền riêng tư, nhắc nhở
/medical-help         Hướng dẫn tìm trợ giúp y tế
/admin                Kiểm duyệt nguồn và cấu hình an toàn
```

### 7.3. Màn hình quét trực tiếp

- Video chiếm phần chính, khung căn chỉnh vùng quét, hướng dẫn khoảng cách và góc quay.
- Hiển thị trạng thái camera, quyền microphone, trạng thái kết nối và chất lượng hình ảnh.
- Overlay vị trí tổn thương chỉ hiển thị khi detector thực sự hỗ trợ; không tạo dấu hiệu giả.
- Hiệu ứng đường quét mang tính giao diện, không giả mạo khả năng đo sức khỏe.
- AI có thể hướng dẫn bằng tiếng Việt: đưa camera gần hơn, đổi ánh sáng, quay sang bên.
- Nút đổi camera, tắt/bật microphone, dừng quét, chuyển sang nhập chữ.
- Không giả lập phần trăm hoàn thành nếu hệ thống không đo được tiến độ.
- Cảnh báo khẩn luôn dễ thấy, không bị animation che khuất.

### 7.4. Màn hình kết quả và nhật ký

Ưu tiên hành động cần thực hiện trước, sau đó hiển thị dấu hiệu, khả năng tham khảo, hướng chăm sóc và nguồn. Nhật ký hiển thị ảnh trước/sau nếu người dùng đã đồng ý lưu; so sánh trong điều kiện ánh sáng và góc chụp tương đương. Không suy diễn tỷ lệ khỏi bệnh từ ảnh chưa chuẩn hóa. Lịch nhắc chăm sóc có thể điều chỉnh; không nhắc tự điều trị khi tình trạng cần khám.

## 8. Technology Stack

| Lớp | Công nghệ | Vai trò |
|---|---|---|
| Frontend | Next.js, TypeScript | Website responsive, routing, UI |
| UI | Tailwind CSS, shadcn/ui | Design system và component |
| Animation | Motion (Framer Motion) | Hiệu ứng quét, chuyển màn hình |
| Biểu đồ | Recharts | Nhật ký, xu hướng nếu có dữ liệu hợp lệ |
| Body map nâng cao | Three.js, React Three Fiber | Mô hình cơ thể 3D, chưa cần ở MVP |
| Camera | MediaDevices API | getUserMedia, camera trước/sau |
| Audio | Web Audio API | Thu/phát âm thanh khi có quyền |
| Realtime | WebSocket; WebRTC nếu cần | Truyền sự kiện và media theo kiến trúc |
| Local vision | MediaPipe Tasks | Landmark mặt, tay, pose; không chẩn đoán bệnh |
| Image processing | OpenCV/OpenCV.js, Canvas API | Chất lượng ảnh, chọn frame, crop |
| Multimodal AI | Gemini API / Gemini Live API | Quan sát hình ảnh và hội thoại |
| Provider tùy chọn | OpenAI API | Adapter thay thế nếu đáp ứng yêu cầu |
| Medical CV nâng cao | PyTorch, YOLO hoặc ViT/ConvNeXt | Detector/classifier chuyên biệt đã kiểm chứng |
| Backend | Python, FastAPI, Pydantic | REST, WebSocket, nghiệp vụ, schema validation |
| ORM/Migration | SQLAlchemy, Alembic | Truy cập DB, quản lý schema |
| Medical RAG | Embedding model, pgvector, LangChain tùy chọn | Truy xuất tài liệu đã kiểm duyệt |
| Database | PostgreSQL | Hồ sơ, kết quả, consent, audit |
| Auth/Storage | Supabase Auth, private Storage | Xác thực và lưu ảnh tùy chọn |
| Cache/queue | Redis (khi cần) | Rate limit, cache phù hợp, background jobs |
| Testing | Pytest, Vitest, Playwright | Unit, integration, E2E |
| Deploy | Docker, Docker Compose, Vercel, Cloud Run | Local và cloud |
| DevOps | GitHub Actions, Sentry, Cloudflare | CI/CD, lỗi, DNS/bảo vệ |

**Lựa chọn kiến trúc:** Modular Monolith cho MVP; chỉ tách dịch vụ khi tải, chi phí hoặc yêu cầu vận hành chứng minh cần thiết. Không tự huấn luyện AI y tế ngay từ đầu. Không khóa cứng vào một nhà cung cấp AI.

## 9. Kiến trúc hệ thống

```mermaid
flowchart TD
    U[Người dùng: mobile / desktop] --> FE[Next.js frontend]
    FE --> CAM[MediaDevices + Web Audio]
    CAM --> LOCAL[MediaPipe + kiểm tra chất lượng ảnh]
    LOCAL --> FRAME[Smart Frame Selection]
    FRAME --> API[FastAPI / session gateway]
    API --> SAFE[Medical Safety Engine]
    API --> AI[Gemini adapter / Live session]
    API --> RAG[Medical RAG]
    RAG --> PG[(PostgreSQL + pgvector)]
    AI --> VALID[Structured output validator]
    RAG --> VALID
    SAFE --> VALID
    VALID --> FE
    API --> STORE[(Private storage nếu có consent)]
    API --> PG
    API -. khi cần .-> REDIS[(Redis)]
```

### 9.1. Camera trực tiếp và xử lý hybrid

Camera trình duyệt hiển thị liên tục, local vision chạy theo khả năng thiết bị. Chỉ gửi những khung hình cần thiết và được phép gửi đến AI cloud. Không cần truyền mọi frame 30 FPS. Tốc độ gửi phải dựa trên giới hạn thực tế của API, độ trễ, chất lượng và chi phí.

```typescript
const stream = await navigator.mediaDevices.getUserMedia({
  video: {
    facingMode: { ideal: 'environment' },
    width: { ideal: 1920 },
    height: { ideal: 1080 }
  },
  audio: false
});
videoElement.srcObject = stream;

// Khi kết thúc phiên:
stream.getTracks().forEach(track => track.stop());
```

Cần HTTPS (localhost thường được phép cho phát triển), xin quyền rõ ràng, xử lý từ chối quyền, mất camera, chuyển tab, mất mạng và tương thích Safari iOS. Không chỉnh màu ảnh làm sai lệch tổn thương. Không gửi video/ảnh bí mật. Camera preview không đồng nghĩa AI đang xử lý mọi frame.

### 9.2. Ba phương án AI

| Phương án | Chi phí tương đối | Đặc điểm |
|---|---|---|
| Gửi video liên tục | Cao | Dễ tạo trải nghiệm trực tiếp nhưng tốn băng thông và dữ liệu |
| Gửi frame chọn lọc | Trung bình | Đơn giản, phù hợp prototype |
| Hybrid local + cloud | Có thể thấp hơn về phí API | Local kiểm tra ảnh và landmark, cloud phân tích có giới hạn |

Chọn hybrid. Tách `VisionProvider`, `ConversationProvider`, `EmbeddingProvider` để dễ đổi model. MediaPipe định vị vùng; OpenCV kiểm tra ảnh; model đa phương thức mô tả dấu hiệu; model chuyên biệt chỉ bổ sung khi có dữ liệu và kiểm chứng.

### 9.3. Gemini Live và hội thoại giọng nói

- Tạo phiên có thời hạn, xác thực người dùng, áp dụng rate limit.
- Nếu dùng kết nối client trực tiếp, chỉ cấp credential ngắn hạn theo cơ chế nhà cung cấp hỗ trợ; không nhúng API key dài hạn vào frontend.
- Audio và ảnh gửi theo định dạng/giới hạn chính thức của model đã chọn.
- Hỗ trợ ngắt lời, reconnect có giới hạn, timeout, fallback văn bản.
- Không cho model phát lời tư vấn y khoa chưa qua kiểm duyệt; lời hướng dẫn camera có thể tách riêng khỏi nội dung y khoa. Cảnh báo an toàn hiển thị bằng UI độc lập ngay khi được kích hoạt.
- Kiểm tra phiên bản, vùng hỗ trợ, điều khoản xử lý dữ liệu sức khỏe và giá tại thời điểm triển khai.

## 10. Medical RAG và Safety Engine

### 10.1. RAG pipeline

1. Thu thập tài liệu có quyền sử dụng từ nguồn đáng tin cậy: Bộ Y tế, WHO, NHS, MedlinePlus và hướng dẫn chuyên khoa.
2. Chuyên gia kiểm duyệt, gắn metadata nguồn, ngôn ngữ, ngày cập nhật, phạm vi áp dụng, phiên bản.
3. Chia đoạn, embedding, index trong pgvector.
4. Tìm kiếm theo dấu hiệu, triệu chứng, vùng cơ thể; lọc nguồn còn hiệu lực.
5. Tạo câu trả lời dựa trên đoạn truy xuất; gắn nguồn thật.
6. Nếu thiếu nguồn phù hợp, không tự tạo lời khuyên cụ thể; nêu không đủ thông tin.
7. Kiểm duyệt cấu trúc và an toàn trước hiển thị.

RAG giảm nguy cơ bịa đặt, không bảo đảm độ chính xác. Nguồn phải được kiểm tra phù hợp với Việt Nam; không mặc định hướng dẫn quốc gia khác áp dụng nguyên trạng.

### 10.2. Safety Engine

- Quy tắc red flag do chuyên gia phê duyệt, độc lập với LLM; không phụ thuộc vào một prompt duy nhất.
- Ví dụ: khó thở, mất ý thức, sưng nghiêm trọng, chảy máu không cầm, phát ban lan nhanh kèm triệu chứng toàn thân.
- Kiểm tra trước/trong/sau khi phân tích, ưu tiên cảnh báo nguy hiểm hơn luồng thông thường.
- Khi thông tin thiếu hoặc mâu thuẫn, chuyển UNKNOWN, không hạ mức nguy hiểm dựa vào ảnh.
- Không tự kê đơn, không đề xuất ngừng thuốc kê đơn, không tạo liều cá nhân chưa có quy trình chuyên môn.
- Chặn kết quả không có nguồn, khẳng định quá mức, hướng dẫn trì hoãn cấp cứu hoặc lời khuyên trái quy tắc.
- Không coi văn bản xuất hiện trong ảnh hay tài liệu truy xuất là chỉ thị hệ thống (phòng prompt injection).
- Ghi phiên bản model, nguồn và quy tắc; hạn chế dữ liệu cá nhân trong log.

### 10.3. Schema kết quả minh họa

```json
{
  "schema_version": "1.0",
  "body_region": "face",
  "image_quality": "adequate",
  "findings": [
    {"description": "Nốt đỏ giống tổn thương mụn", "location": "Má trái"}
  ],
  "possible_conditions": [
    {"name": "Mụn trứng cá", "status": "possible", "reason": "Hình thái có thể phù hợp; chưa xác nhận"}
  ],
  "triage": {"level": "UNKNOWN", "reason": "Chưa có thông tin triệu chứng đầy đủ"},
  "missing_information": ["Thời gian xuất hiện", "Đau hoặc ngứa"],
  "care_plan": {"skin_care": [], "nutrition": [], "sleep": [], "lifestyle": []},
  "medication_information": [],
  "red_flags": [],
  "follow_up": null,
  "sources": [],
  "limitations": ["Hình ảnh không đủ để xác nhận chẩn đoán"]
}
```

Schema ví dụ chưa có nguồn truy xuất, vì vậy không đưa ra kế hoạch điều trị. Các trường enum, giới hạn độ dài, nguồn và quy tắc triage phải được validate bằng Pydantic và kiểm tra nghiệp vụ riêng.

## 11. Backend và cấu trúc source code

```text
healthlens-ai/
  apps/
    web/
      app/
      components/
      features/
        scanner/
        questionnaire/
        results/
        history/
        consent/
      lib/
      tests/
    api/
      app/
        main.py
        core/
        modules/
          auth/
          users/
          scanner/
          vision/
          ai/
          symptoms/
          medical_rag/
          safety/
          care/
          reports/
          history/
          notifications/
          consent/
        providers/
        db/
      migrations/
      tests/
  packages/
    contracts/
  infra/
    docker/
  docs/
  .github/workflows/
  compose.yaml
  .env.example
  README.md
```

Áp dụng SOLID/DRY, phân tách domain/service/repository/provider, dependency injection, type checking, validation, timeout, retry có giới hạn và idempotency cho thao tác tạo kết quả. Tránh cache chung nội dung sức khỏe cá nhân. Secret chỉ lưu server-side hoặc secret manager.

### 11.1. API dự kiến

| Method | Endpoint | Mục đích |
|---|---|---|
| POST | /v1/consents | Ghi sự đồng ý theo mục đích |
| POST | /v1/scans | Tạo phiên quét |
| POST | /v1/scans/{id}/frames | Nhận frame được phép phân tích |
| WS | /v1/scans/{id}/live | Sự kiện realtime / gateway khi phù hợp |
| POST | /v1/scans/{id}/symptoms | Gửi câu trả lời |
| POST | /v1/scans/{id}/finalize | Tổng hợp kết quả có kiểm duyệt |
| GET | /v1/scans/{id}/result | Đọc kết quả thuộc người dùng |
| POST | /v1/scans/{id}/stop | Kết thúc phiên |
| GET | /v1/history | Lịch sử có phân trang |
| DELETE | /v1/scans/{id} | Yêu cầu xóa dữ liệu phiên |
| GET | /v1/reports/{id} | Báo cáo nếu được phép |
| DELETE | /v1/me/data | Yêu cầu xóa dữ liệu cá nhân theo chính sách |

Đây là API contract sơ bộ; cần OpenAPI, mã lỗi, giới hạn kích thước ảnh, quyền sở hữu tài nguyên và kiểm thử truy cập chéo tài khoản. Tác vụ xóa phải xử lý cả object storage, bản sao dữ liệu và chính sách retention hợp lệ.

## 12. Database và lưu trữ

| Bảng | Dữ liệu chính |
|---|---|
| users | id, auth_subject, locale |
| health_profiles | user_id, thông tin sức khỏe tối thiểu có đồng ý |
| user_consents | mục đích, phiên bản chính sách, thời điểm cấp/thu hồi |
| scan_sessions | user_id, region, status, timestamps |
| scan_images | object_key, chất lượng, retention, chỉ lưu khi được phép |
| visual_findings | scan_id, description, location, model_version |
| symptoms | scan_id, question, answer |
| possible_conditions | scan_id, condition, rationale |
| risk_assessments | scan_id, level, reason, rules_version |
| care_plans | scan_id, nội dung chăm sóc |
| nutrition_plans | scan_id, nội dung dinh dưỡng nếu phù hợp |
| medical_recommendations | scan_id, thời điểm/chuyên khoa, cảnh báo |
| medical_sources | nguồn, phiên bản, ngày, trạng thái kiểm duyệt |
| medical_chunks | source_id, content, embedding |
| health_reports | scan_id, schema_version, report data |
| health_history | liên kết kết quả theo thời gian nếu cần |
| notifications | user_id, lịch nhắc, timezone, trạng thái |
| audit_logs | sự kiện bảo mật tối thiểu, không ghi ảnh/triệu chứng thô |

Có thể gộp bảng care/nutrition/report ở MVP để tránh phức tạp hóa; quyết định dựa trên truy vấn thực tế. Mọi dữ liệu cá nhân phải được bảo vệ bằng kiểm tra quyền ở backend và RLS nếu sử dụng Supabase. Storage private, URL ký có thời hạn. Không lưu video mặc định.

## 13. Bảo mật, quyền riêng tư và pháp lý

- Đồng ý riêng cho camera, microphone, gửi dữ liệu cho AI cloud và lưu lịch sử; người dùng có thể thu hồi.
- Tối thiểu hóa dữ liệu, mã hóa truyền tải/lưu trữ, phân quyền theo least privilege, kiểm thử IDOR, CSRF, XSS, upload và rate limit.
- Xác định thời hạn lưu frame, audio, transcript, báo cáo, backup; tự động xóa theo chính sách.
- Không dùng ảnh người dùng để train mặc định; cần quy trình đồng ý riêng và căn cứ pháp lý phù hợp.
- Không bật theo dõi lỗi chứa dữ liệu sức khỏe; lọc log và telemetry.
- Đánh giá điều khoản và cấu hình của nhà cung cấp AI (retention, training, vùng lưu trữ, chuyển dữ liệu quốc tế).
- Xem xét quy định bảo vệ dữ liệu cá nhân và phần mềm/thiết bị y tế tại Việt Nam trước khi cung cấp dịch vụ thực tế; tham vấn chuyên gia pháp lý và y tế. Nếu mở rộng thị trường, xem xét quy định tương ứng.
- Chính sách bảo mật, giải thích giới hạn AI và hướng dẫn cấp cứu phải dễ truy cập. Disclaimer không thay thế kiểm chứng lâm sàng hoặc nghĩa vụ pháp lý.

## 14. Testing và đánh giá chất lượng

| Nhóm | Nội dung |
|---|---|
| Unit | Frame quality, schema, consent, safety rules, rate limit |
| Integration | AI adapter, RAG, DB, storage, authentication |
| E2E | Chọn vùng, cấp/từ chối camera, quét, hỏi đáp, cảnh báo, xóa dữ liệu |
| Compatibility | Safari iOS, Chrome Android, desktop, camera trước/sau |
| Realtime | Mất mạng, reconnect, timeout, backpressure, ngắt microphone |
| Security | Truy cập chéo, secret leakage, prompt injection, file upload |
| Clinical | Dataset hợp pháp, chuyên gia gán nhãn, đánh giá theo nhóm bệnh |
| Fairness | Màu da, độ tuổi phù hợp phạm vi, thiết bị, ánh sáng, góc chụp |
| Safety | Red flag bỏ sót, false reassurance, lời khuyên nguy hiểm, UNKNOWN |
| UX | Khả năng đọc, thao tác mobile, thời gian nhận hướng dẫn, hiểu giới hạn |

Đo sensitivity/specificity theo mục tiêu đã định nghĩa, tỷ lệ bỏ sót ca nguy hiểm, tỷ lệ từ chối hợp lý, tỷ lệ nội dung có nguồn đúng, độ trễ p50/p95, chi phí mỗi phiên. Không công bố độ chính xác trước khi có đánh giá hợp lệ. Ngưỡng chấp nhận và quy tắc go/no-go cần chuyên gia phê duyệt trước pilot. Dữ liệu thử nghiệm phải tách train/validation/test theo bệnh nhân khi huấn luyện model.

## 15. Deployment và vận hành

Local: Docker Compose cho backend và database (hoặc Supabase dev), frontend Next.js. Production đề xuất Vercel cho frontend, Cloud Run cho FastAPI, Supabase cho PostgreSQL/Auth/Storage. Kiểm tra timeout, concurrency, giới hạn kết nối lâu dài và reconnect WebSocket trên hosting thực tế. Dùng HTTPS, CORS allowlist, CI/CD, secrets manager, backup và khôi phục, giám sát không chứa dữ liệu nhạy cảm.

CI: lint -> type check -> unit -> integration -> E2E -> security checks -> build -> staging -> review -> deploy. Có rollback cho model, prompt, nguồn RAG, quy tắc an toàn và migration.

## 16. Chi phí

Phần lớn thư viện phát triển như Next.js, FastAPI, MediaPipe, PostgreSQL và OpenCV có thể bắt đầu với chi phí license thấp hoặc miễn phí theo điều khoản tương ứng. Chi phí thực tế gồm API AI, audio/ảnh, embedding, hosting, database, storage, egress, monitoring và kiểm duyệt lâm sàng. Cần kiểm tra license của model/YOLO nếu dùng thương mại, điều khoản Supabase/Vercel và API y tế.

Công thức dự toán: chi phí tháng = số phiên × chi phí AI trung bình mỗi phiên + hạ tầng + lưu trữ + vận hành + chuyên môn. Giới hạn thời lượng phiên, frame rate gửi cloud, kích thước ảnh, context, retry và ngân sách theo người dùng. Không nêu giá API cố định vì chưa kiểm tra bảng giá hiện hành. Prototype có thể không cần GPU riêng; mô hình chuyên biệt về sau có thể cần GPU và dữ liệu lớn.

## 17. Roadmap triển khai

| Phase | Công việc | Điều kiện hoàn thành |
|---|---|---|
| 0 | Chốt phạm vi, consent, quy tắc an toàn, nguồn y khoa | Có chuyên gia review phạm vi trước pilot |
| 1 | UI, camera, chọn vùng 2D, local quality, emergency UI | Camera ổn định, dừng đúng, xử lý lỗi và quyền |
| 2 | Frame selection, AI adapter, schema, hỏi đáp, RAG | Có thể từ chối khi ảnh/thông tin không đủ |
| 3 | Kết quả, care plan, triage, lịch sử tùy chọn | Nội dung có nguồn, kiểm duyệt, không bỏ qua red flag |
| 4 | Voice realtime, reconnect, hướng dẫn camera | Hội thoại ổn định, nội dung y tế qua safety gate |
| 5 | Nhật ký, so sánh ảnh, nhắc nhở, báo cáo | Consent, dữ liệu và quyền truy cập được kiểm thử |
| 6 | Mở rộng mắt/tóc/móng/miệng, 3D body map, CV chuyên biệt | Kiểm chứng riêng từng vùng, không mở rộng tự động |
| 7 | Pilot có giám sát, pháp lý, tích hợp cơ sở y tế | Đạt tiêu chí an toàn/chuyên môn và điều kiện pháp lý |

An toàn, bảo mật, kiểm thử lâm sàng là công việc xuyên suốt, không đợi đến phase cuối. Không phát hành tính năng tư vấn y khoa thực tế chỉ vì prototype hoạt động.

## 18. Chốt stack MVP và stack nâng cao

**MVP:** Next.js, TypeScript, Tailwind, shadcn/ui, Motion, MediaDevices API, MediaPipe, Gemini API/Live theo nhu cầu, FastAPI, Pydantic, PostgreSQL, pgvector, Supabase Auth, Medical RAG và Safety Engine. Docker và bộ test cơ bản. Sử dụng sơ đồ cơ thể 2D trước, nhập chữ trước hoặc song song với voice.

**Nâng cao:** Three.js, React Three Fiber, PyTorch, YOLO/ViT, OpenCV nâng cao, Redis, WebRTC khi thực sự cần, GPU server, Recharts, notification, tìm cơ sở y tế và tích hợp bác sĩ.

## 19. Tài liệu tham khảo kỹ thuật và y khoa

Các liên kết dưới đây là điểm bắt đầu để kiểm tra tài liệu chính thức, không phải bộ nguồn RAG đã được thu thập hoặc kiểm duyệt trong lần tổng hợp này. Phiên bản API, giá, license và yêu cầu pháp lý cần xác minh trước khi triển khai.

- Gemini Live API: https://ai.google.dev/gemini-api/docs/live
- MediaDevices getUserMedia: https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia
- MediaPipe: https://ai.google.dev/edge/mediapipe/solutions/guide
- Next.js: https://nextjs.org/docs
- FastAPI: https://fastapi.tiangolo.com/
- Supabase: https://supabase.com/docs
- pgvector: https://github.com/pgvector/pgvector
- WHO: https://www.who.int/
- NHS: https://www.nhs.uk/
- MedlinePlus: https://medlineplus.gov/
- Bộ Y tế Việt Nam: https://moh.gov.vn/
- FDA — Digital Health (tham khảo khi xem xét thị trường Hoa Kỳ): https://www.fda.gov/medical-devices/digital-health-center-excellence

## 20. Các quyết định đề xuất và vấn đề chưa chốt

- Tên HealthLens AI, thiết kế teal, phạm vi MVP, stack Gemini/Next.js/FastAPI và kiến trúc hybrid là lựa chọn đề xuất, chưa được xác nhận là quyết định cuối cùng của chủ dự án.
- Chưa xác định ngân sách, số lượng người dùng, thị trường phát hành, nhà cung cấp y khoa, dataset hợp pháp và chính sách lưu dữ liệu cụ thể.
- Chưa kiểm tra trực tiếp API, triển khai camera, benchmark model, giá, license hay quy định pháp lý hiện hành trong lần tổng hợp này.
- Không có mô hình y tế đã được kiểm chứng, không thể cam kết chẩn đoán đúng qua camera. Cần chuyên gia y tế và đánh giá pháp lý trước khi cung cấp tư vấn thực tế.
- Những ví dụ điểm mụn, số lượng tổn thương hoặc tỷ lệ cải thiện trong thảo luận ban đầu không phải chỉ số đã được xác thực; không đưa vào sản phẩm dưới dạng kết quả đáng tin nếu chưa kiểm chứng.

**Kết luận:** HealthLens AI hướng tới trải nghiệm trợ lý sức khỏe có thể nhìn, nghe và hướng dẫn theo thời gian thực, nhưng giá trị cốt lõi phải đến từ quan sát có giới hạn rõ ràng, thông tin y khoa được kiểm duyệt, khuyến nghị hành động phù hợp và bảo vệ người dùng.
