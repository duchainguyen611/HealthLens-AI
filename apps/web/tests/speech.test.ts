import { describe, expect, it } from "vitest";
import { clip, emergencySpeech, frameSpeech, mismatchSpeech, resultSpeech } from "@/lib/speech";
import { consumeSpeakResult, speakable, voiceEnabled } from "@/lib/voice";
import type { FrameResponse, ScanResult } from "@/lib/types";

const frame: FrameResponse["frame"] = {
  quality: "adequate", brightness: 120, sharpness: 300, issues: [], provider: "gemini",
  camera_guidance: null, limitations: [], region_match: true, detected_subject: null,
  findings: [{ description: "Nhiều đốm đỏ rải rác trên da." }],
  possible_conditions: [{ name: "Phát ban da", status: "possible", reason: "x" }],
  visual_concern: "see_doctor", visual_concern_reason: "Đốm đỏ lan rộng", no_abnormality_seen: false, acne: null,
};

describe("câu đọc tiếng Việt", () => {
  it("đọc kết quả nhận diện kèm lưu ý tham khảo", () => {
    const s = frameSpeech(frame);
    expect(s).toContain("Ứng dụng nhìn thấy: Nhiều đốm đỏ rải rác trên da");
    expect(s).toContain("Có thể là Phát ban da, chỉ để tham khảo");
    expect(s).toContain("Nên cho bác sĩ xem: Đốm đỏ lan rộng");
    expect(s).not.toMatch(/\.\./);
  });

  it("ảnh không dùng được thì nhắc quét lại", () => {
    expect(frameSpeech({ ...frame, quality: "unusable", issues: ["Ảnh quá tối."] })).toBe("Ảnh chưa dùng được. Ảnh quá tối. Hãy quét lại.");
  });

  it("kết quả cấp cứu: đọc 115 theo cách nói tiếng Việt", () => {
    const r = {
      triage: { level: "5", label: "Cấp cứu", action: "Tìm trợ giúp ngay. Tại Việt Nam gọi 115.", reason: "x", rules_version: "" },
      follow_up: { timeframe: "Ngay", specialty: "Cấp cứu", note: null },
      findings: [], care_plan: { first_aid: [{ text: "Ép chặt trực tiếp lên vết thương.", source_ids: ["a"] }], skin_care: [], nutrition: [], sleep: [], lifestyle: [] },
    } as unknown as ScanResult;
    const s = speakable(resultSpeech(r));
    expect(s).toContain("gọi một một năm");
    expect(s).toContain("Ép chặt");
    expect(speakable(emergencySpeech(["Khó thở."]))).toContain("gọi một một năm ngay");
  });

  it("cắt theo câu khi quá dài", () => {
    const long = Array.from({ length: 40 }, (_, i) => `Câu số ${i} khá dài để kiểm tra`).join(". ");
    const c = clip(long);
    expect(c.length).toBeLessThanOrEqual(600);
    expect(c.endsWith(".")).toBe(true);
  });
});

describe("tự đọc kết quả", () => {
  it("mặc định bật giọng đọc khi chưa có lựa chọn", () => {
    expect(voiceEnabled()).toBe(true);
  });
  it("không tự đọc khi mở kết quả không phải vừa quét", () => {
    expect(consumeSpeakResult("abc")).toBe(false);
  });
});

describe("kết quả bình thường", () => {
  it("nói rõ 'Bình thường' khi ảnh không thấy bất thường", () => {
    expect(frameSpeech({ ...frame, findings: [], possible_conditions: [], visual_concern: "none", visual_concern_reason: null, no_abnormality_seen: true }))
      .toMatch(/^Bình thường\. Ứng dụng không thấy dấu hiệu bất thường/);
  });
  it("đọc kết quả cuối không kèm 'mức 1'", () => {
    const r = {
      triage: { level: "1", normal: true, label: "Bình thường", action: "Không thấy dấu hiệu bất thường ở vùng da cơ thể đã quét.", reason: "", rules_version: "" },
      follow_up: null, findings: [], care_plan: { first_aid: [], skin_care: [], self_care: [], nutrition: [], sleep: [], lifestyle: [] },
    } as unknown as ScanResult;
    const s = resultSpeech(r);
    expect(s).toMatch(/^Kết quả: Bình thường\. Không thấy dấu hiệu bất thường/);
    expect(s).not.toContain("mức 1");
  });
});

describe("đọc kết quả mụn", () => {
  it("đọc loại mụn, vị trí và mức độ ước lượng", () => {
    const s = frameSpeech({ ...frame, acne: { types: ["Nhân mụn (đầu đen/đầu trắng)", "Sẩn đỏ (mụn viêm nhỏ)"], locations: ["trán", "má trái"], severity: "Nhẹ", note: "" } });
    expect(s).toContain("Mụn: nhân mụn, sẩn đỏ ở trán, má trái. Mức độ ước lượng: nhẹ, chỉ để tham khảo");
  });
});

describe("quét sai vùng", () => {
  it("đọc thông báo không hợp lệ và hướng dẫn quét lại", () => {
    expect(mismatchSpeech("Khuôn mặt", "bàn tay")).toBe(
      "Ảnh không hợp lệ. Đây không phải khuôn mặt, ảnh có vẻ là bàn tay. Hãy đưa khuôn mặt vào khung để quét lại.",
    );
    expect(mismatchSpeech("Khuôn mặt", null)).toBe(
      "Ảnh không hợp lệ. Đây không phải khuôn mặt. Hãy đưa khuôn mặt vào khung để quét lại.",
    );
  });
});
