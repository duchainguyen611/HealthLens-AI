import { expect, test, type Page } from "@playwright/test";

async function chooseRegion(page: Page, label: RegExp) {
  await page.goto("/scan");
  await page.getByRole("radio", { name: label }).click();
}

async function answer(page: Page, question: RegExp, option: string) {
  await page.getByRole("group", { name: question }).getByRole("button", { name: option, exact: true }).click();
}

test("trang khẩn cấp luôn có nút gọi 115", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Khẩn cấp", exact: true }).click();
  await expect(page.getByRole("link", { name: /Gọi cấp cứu 115/ })).toHaveAttribute("href", "tel:115");
});

test("dấu hiệu chảy máu không cầm -> cảnh báo cấp cứu ngay và hướng dẫn sơ cứu", async ({ page }) => {
  await chooseRegion(page, /Vết thương ngoài da/);
  await page.getByRole("button", { name: /Chỉ trả lời câu hỏi/ }).click();
  await answer(page, /chảy máu nhiều/, "Có");

  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("link", { name: /Gọi 115/ })).toHaveAttribute("href", "tel:115");
  await dialog.getByRole("button", { name: /hướng dẫn sơ cứu/ }).click();

  await expect(page).toHaveURL(/\/results\//);
  await expect(page.getByText(/Mức 5: Cấp cứu/)).toBeVisible();
  await expect(page.getByText(/Ép chặt trực tiếp/)).toBeVisible();
  // Không hiển thị thông tin thuốc hay lời khuyên ăn uống khi cấp cứu.
  await expect(page.getByText("Thông tin sản phẩm không kê đơn")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Ăn uống" })).toHaveCount(0);
});

test("văn bản tự do nhắc 'khó thở' kích hoạt cảnh báo", async ({ page }) => {
  await chooseRegion(page, /Da cơ thể/);
  await page.getByRole("button", { name: /Chỉ trả lời câu hỏi/ }).click();
  await page.getByRole("textbox").fill("từ sáng tôi thấy khó thở");
  await expect(page.getByRole("alertdialog")).toBeVisible();
});

test("thiếu câu trả lời thiết yếu -> UNKNOWN, không kết luận an toàn", async ({ page }) => {
  await chooseRegion(page, /Khuôn mặt/);
  await page.getByRole("button", { name: /Chỉ trả lời câu hỏi/ }).click();
  await page.getByRole("button", { name: "Xem kết quả" }).click();
  await expect(page.getByText(/Không đủ thông tin/).first()).toBeVisible();
  await expect(page.getByText(/Thông tin còn thiếu/)).toBeVisible();
});

test("quét bằng camera, không lưu dữ liệu: không có lịch sử, bấm Xóa ngay là mất kết quả", async ({ page }) => {
  await chooseRegion(page, /Da cơ thể/);
  await expect(page.getByText(/Lưu trữ|Lưu ảnh|lịch sử/i)).toHaveCount(0);
  await expect(page.getByText(/Ứng dụng không lưu dữ liệu/)).toBeVisible();
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();

  await expect(page.getByText("● Camera đang bật")).toBeVisible();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await expect(page.getByRole("heading", { name: "Ứng dụng nhìn thấy gì" })).toBeVisible();
  // Luồng nhanh: một chạm, không cần trả lời từng câu.
  await page.getByRole("button", { name: /Không có dấu hiệu nào — xem kết quả/ }).click();
  await expect(page).toHaveURL(/\/results\//);
  await expect(page.getByText(/Mức 2: Cần theo dõi/)).toBeVisible();
  await expect(page.getByText(/Bản nháp — chưa được chuyên gia y tế kiểm duyệt/)).toBeVisible();
  await expect(page.getByRole("link", { name: /Lịch sử|Cài đặt|Đăng nhập/ })).toHaveCount(0);
  const url = page.url();

  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Xóa ngay" }).click();
  await expect(page).toHaveURL(/\/$/);
  await page.goto(url);
  await expect(page.getByText(/Không tìm thấy phiên quét/)).toBeVisible();

  for (const path of ["/history", "/settings", "/admin", "/login"]) {
    expect((await page.request.get(path)).status(), path).toBe(404);
  }
});

test("quét nhanh: đánh dấu 'khó thở' -> cảnh báo cấp cứu ngay", async ({ page }) => {
  await chooseRegion(page, /Da cơ thể/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await page.getByRole("checkbox", { name: /Khó thở/ }).check();
  await expect(page.getByRole("alertdialog")).toBeVisible();
  await page.getByRole("alertdialog").getByRole("button", { name: /hướng dẫn sơ cứu/ }).click();
  await expect(page.getByText(/Mức 5: Cấp cứu/)).toBeVisible();
});

test("quét nhanh: chỉ đánh dấu dấu hiệu, có thể bổ sung chi tiết", async ({ page }) => {
  await chooseRegion(page, /Vết thương ngoài da/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await page.getByRole("checkbox", { name: /động vật|cắn/ }).check();
  await page.getByRole("button", { name: "Xem kết quả (1 dấu hiệu)" }).click();
  await expect(page.getByText(/Mức 4: Cần khám khẩn/)).toBeVisible();
  await page.getByText("Giới hạn của kết quả").click();
  await expect(page.getByText(/Chưa biết nhóm tuổi/)).toBeVisible();
});

test("vùng khuôn mặt: bộ định vị MediaPipe chạy cục bộ và chặn tự chụp khi không thấy mặt", async ({ page }) => {
  const outbound: string[] = [];
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (/^https?:$/.test(u.protocol) && u.hostname !== "localhost") outbound.push(r.url());
  });
  await chooseRegion(page, /Khuôn mặt/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await expect(page.getByText("● Camera đang bật")).toBeVisible();
  // Camera giả của Chromium không có khuôn mặt.
  await expect(page.getByText(/Khuôn mặt: Chưa thấy/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Chưa gửi khung hình nào")).toBeVisible();
  // WASM và model được tự host — không tải từ bên ngoài.
  expect(outbound).toEqual([]);
});

test("quét xong AI tự đọc tiếng Việt: kết quả nhận diện rồi kết quả cuối; mở lại không tự đọc", async ({ page }) => {
  // Giả lập trình duyệt có giọng tiếng Việt và ghi lại những gì được đọc.
  await page.addInitScript(() => {
    const spoken: string[] = [];
    (window as unknown as { __spoken: string[] }).__spoken = spoken;
    const voice = { lang: "vi-VN", name: "Test Vietnamese Natural", default: false, localService: true, voiceURI: "vi" };
    class FakeUtterance { text: string; lang = ""; voice: unknown = null; rate = 1; constructor(t: string) { this.text = t; } }
    Object.defineProperty(window, "SpeechSynthesisUtterance", { value: FakeUtterance });
    Object.defineProperty(window, "speechSynthesis", {
      value: {
        getVoices: () => [voice],
        speak: (u: FakeUtterance) => spoken.push(u.text),
        cancel: () => {},
        addEventListener: () => {},
      },
    });
  });
  const spoken = () => page.evaluate(() => (window as unknown as { __spoken: string[] }).__spoken);

  await chooseRegion(page, /Da cơ thể/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await expect(page.getByRole("heading", { name: "Ứng dụng nhìn thấy gì" })).toBeVisible();
  await expect.poll(async () => (await spoken()).join(" | ")).toContain("Bạn có dấu hiệu nguy hiểm nào");

  await page.getByRole("button", { name: /Không có dấu hiệu nào — xem kết quả/ }).click();
  await expect(page.getByText(/Mức 2: Cần theo dõi/)).toBeVisible();
  await expect.poll(async () => (await spoken()).join(" | ")).toContain("Kết quả: mức 2, Cần theo dõi");
  const url = page.url();

  // Mở lại trang kết quả (tải lại trang): không tự đọc lại.
  await page.goto("/");
  await page.goto(url);
  await expect(page.getByText(/Mức 2: Cần theo dõi/)).toBeVisible();
  await page.waitForTimeout(1500);
  expect(await spoken()).toEqual([]);
  await expect(page.getByRole("button", { name: "🔊 Đọc kết quả" })).toBeVisible();
});

test("không có giọng tiếng Việt trong trình duyệt: vẫn đọc bằng giọng máy chủ (Piper), không cần gửi ra ngoài", async ({ page }) => {
  const health = await (await page.request.get("/api/v1/health")).json();
  test.skip(!health.tts?.local, "Máy chủ chưa có giọng Piper tiếng Việt");

  // Trình duyệt chỉ có giọng tiếng Anh.
  await page.addInitScript(() => {
    Object.defineProperty(window, "speechSynthesis", {
      value: { getVoices: () => [{ lang: "en-US", name: "English" }], speak: () => {}, cancel: () => {}, addEventListener: () => {} },
    });
  });
  const ttsCalls: { status: number; engine: string | null; text: string }[] = [];
  page.on("response", async (res) => {
    if (res.url().endsWith("/api/v1/tts")) {
      ttsCalls.push({ status: res.status(), engine: res.headers()["x-tts-engine"] ?? null, text: res.request().postDataJSON().text });
    }
  });

  await chooseRegion(page, /Vết thương ngoài da/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await expect.poll(() => ttsCalls.find((c) => c.text.includes("Bạn có dấu hiệu nguy hiểm"))?.engine).toBe("piper");

  await page.getByRole("button", { name: /Không có dấu hiệu nào — xem kết quả/ }).click();
  await expect(page.getByText(/Mức 2: Cần theo dõi/)).toBeVisible();
  await expect.poll(() => ttsCalls.find((c) => c.text.startsWith("Kết quả:"))?.status).toBe(200);
  expect(ttsCalls.every((c) => c.status === 200 && c.engine === "piper")).toBe(true);
});

test("vùng thử nghiệm Mắt: hóa chất bắn vào mắt -> cấp cứu + hướng dẫn rửa mắt", async ({ page }) => {
  await chooseRegion(page, /Mắt/);
  await expect(page.getByText(/đang\s*thử nghiệm/)).toBeVisible();
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  // Câu đặc thù của vùng đứng đầu danh sách.
  await expect(page.getByRole("checkbox").first()).toHaveAccessibleName(/thị lực/);
  await page.getByRole("checkbox", { name: /Hóa chất bắn vào mắt/ }).check();
  await expect(page.getByRole("alertdialog")).toContainText("15–20 phút");
  await page.getByRole("alertdialog").getByRole("button", { name: /hướng dẫn sơ cứu/ }).click();
  await expect(page.getByText(/Mức 5: Cấp cứu/)).toBeVisible();
  await expect(page.getByText(/banh mí mắt/)).toBeVisible();
});

test("soi mụn: chế độ Cận cảnh bỏ yêu cầu thấy cả khuôn mặt và tự chọn khung", async ({ page }) => {
  await chooseRegion(page, /Khuôn mặt/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await expect(page.getByText(/Khuôn mặt: Chưa thấy/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Chưa gửi khung hình nào")).toBeVisible();

  await page.getByRole("button", { name: /Cận cảnh để soi mụn/ }).click();
  await expect(page.getByText(/Khuôn mặt: Chưa thấy/)).toHaveCount(0);
  // Không cần bấm: tự chọn khung nét nhất và phân tích.
  await expect(page.getByRole("heading", { name: "Ứng dụng nhìn thấy gì" })).toBeVisible({ timeout: 30_000 });
});

test("chọn Khuôn mặt nhưng không có mặt trong khung: báo không hợp lệ, không gửi ảnh đi", async ({ page }) => {
  let uploads = 0;
  page.on("request", (r) => {
    if (/\/api\/v1\/scans\/[^/]+\/frames$/.test(r.url())) uploads++;
  });
  await chooseRegion(page, /Khuôn mặt/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await expect(page.getByText(/Khuôn mặt: Chưa thấy/)).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Phân tích khung này" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Ảnh không hợp lệ" })).toContainText("không phải khuôn mặt");
  expect(uploads).toBe(0);
});

test("AI phát hiện quét sai vùng: báo không hợp lệ rồi tự quét lại", async ({ page }) => {
  let calls = 0;
  await page.route(/\/api\/v1\/scans\/[^/]+\/frames$/, async (route) => {
    calls++;
    if (calls > 1) return route.continue();
    const scanId = route.request().url().split("/scans/")[1].split("/")[0];
    await route.fulfill({
      json: {
        scan: { id: scanId, region: "skin", status: "created", image_quality: null, frames_analyzed: 0, created_at: new Date().toISOString() },
        frame: {
          quality: "adequate", brightness: 120, sharpness: 300, issues: [], provider: "gemini", findings: [],
          possible_conditions: [], visual_concern: "none", visual_concern_reason: null, no_abnormality_seen: false,
          acne: null, limitations: [], region_match: false, detected_subject: "bàn phím máy tính",
          camera_guidance: "Ảnh không phải da cơ thể.",
        },
      },
    });
  });
  await chooseRegion(page, /Da cơ thể/);
  await page.getByRole("button", { name: /Bật camera và quét/ }).click();
  await page.getByRole("button", { name: "Phân tích khung này" }).click();

  const alert = page.getByRole("alert").filter({ hasText: "Ảnh không hợp lệ" });
  await expect(alert).toContainText("ảnh có vẻ là: bàn phím máy tính");
  await expect(alert).toContainText("tự quét lại");
  // Không đi tiếp sang danh sách dấu hiệu với ảnh sai.
  await expect(page.getByRole("heading", { name: "Ứng dụng nhìn thấy gì" })).toHaveCount(0);
  // Sau thời gian chờ ngắn, ứng dụng tự chụp lại và lần này hợp lệ.
  await expect(page.getByRole("heading", { name: "Ứng dụng nhìn thấy gì" })).toBeVisible({ timeout: 30_000 });
  await expect(alert).toHaveCount(0);
  expect(calls).toBeGreaterThanOrEqual(2);
});
